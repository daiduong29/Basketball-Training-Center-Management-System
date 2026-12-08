from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..domain.classes import GROUP_NAMES
from ..web import admin_required, db, login_required, valid_month, visible_classes

bp = Blueprint("classes", __name__)


@bp.route("/classes")
@login_required
def class_list():
    query = request.args.get("q", "").strip()
    level = request.args.get("level", "").strip()
    status = request.args.get("status", "").strip()

    classes = visible_classes(level=level or None, status=status or None, query=query or None)
    return render_template("classes/index.html", classes=classes, query=query,
                           selected_level=level, selected_status=status, active_page="classes")


@bp.route("/classes/new", methods=["GET", "POST"])
@admin_required
def class_new():
    coaches = db.get_all_coaches()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        level = request.form.get("level", "Beginner")
        coach_id = request.form.get("coach_id", "").strip()
        max_students = request.form.get("max_students", type=int)
        tuition_fee = request.form.get("tuition_fee", type=int)
        status = request.form.get("status", "Đang học")
        schedule = request.form.get("schedule", "").strip()
        location = request.form.get("location", "Zone Arena Court 1").strip()
        description = request.form.get("description", "").strip()
        program = request.form.get("program_type") or None

        if not name or (not schedule and not program):
            flash("Nhập tên và lịch học hoặc chọn chương trình cho lớp chưa chốt lịch.", "danger")
        elif program not in (None, "Phong trào", "Năng khiếu") or (program == "Năng khiếu" and not coach_id):
            flash("Chọn chương trình hợp lệ. Lớp năng khiếu phải có HLV phụ trách.", "danger")
        elif max_students is None or not 1 <= max_students <= 50 or tuition_fee is None or tuition_fee < 0:
            flash("Sĩ số tối đa phải từ 1 đến 50. Học phí không được âm.", "danger")
        elif coach_id and not db.get_coach_by_id(coach_id):
            flash("Chọn HLV có trong danh sách.", "danger")
        else:
            new_cl = db.add_class(name, level, coach_id, max_students, tuition_fee, status, schedule, location, description, program)
            flash(f"Đã tạo lớp {new_cl['name']} ({new_cl['id']}).", "success")
            return redirect(url_for("classes.class_detail", class_id=new_cl["id"]))

    return render_template("classes/form.html", is_edit=False, cl=None, coaches=coaches, active_page="classes")


@bp.route("/classes/<class_id>")
@login_required
def class_detail(class_id):
    month = request.args.get("month", date.today().isoformat()[:7])
    if not valid_month(month):
        abort(400, "Tháng học phí không hợp lệ.")
    is_coach = g.user["role"] == "coach"
    coach_id = g.user.get("coach_id") if is_coach else None
    cl = db.get_class_by_id(class_id, billing_month=month + "-01", coach_id=coach_id)
    if not cl:
        flash("Không tìm thấy lớp.", "danger")
        return redirect(url_for("classes.class_list"))
    if is_coach and not db.can_view_class(cl, coach_id):
        abort(403)
    if is_coach:
        cl["groups"] = {code: row for code, row in cl["groups"].items() if coach_id in row["coach_ids"]}
        for student in cl["students"]:
            student["can_edit_profile"] = db.coach_can_edit_student(coach_id, student["id"])
    return render_template("classes/detail.html", cl=cl, billing_month=month, active_page="classes")


@bp.route("/classes/<class_id>/edit", methods=["GET", "POST"])
@admin_required
def class_edit(class_id):
    cl = db.get_class_by_id(class_id)
    if not cl:
        flash("Lớp học không tồn tại.", "danger")
        return redirect(url_for("classes.class_list"))

    coaches = db.get_all_coaches()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        level = request.form.get("level", "Beginner")
        coach_id = request.form.get("coach_id", "").strip()
        max_students = request.form.get("max_students", type=int)
        tuition_fee = request.form.get("tuition_fee", type=int)
        status = request.form.get("status", "Đang học")
        schedule = request.form.get("schedule", "").strip()
        location = request.form.get("location", "").strip()
        description = request.form.get("description", "").strip()
        program = cl.get("program_type") or request.form.get("program_type") or None

        if not name or (not schedule and not program):
            flash("Nhập tên và lịch học hoặc chọn chương trình cho lớp chưa chốt lịch.", "danger")
        elif program not in (None, "Phong trào", "Năng khiếu") or (program == "Năng khiếu" and not coach_id):
            flash("Chọn chương trình hợp lệ. Lớp năng khiếu phải có HLV phụ trách.", "danger")
        elif max_students is None or not max(1, cl["current_students"]) <= max_students <= 50 or tuition_fee is None or tuition_fee < 0:
            flash("Sĩ số tối đa không được ít hơn số học viên hiện tại và không quá 50. Học phí không được âm.", "danger")
        elif coach_id and not db.get_coach_by_id(coach_id):
            flash("Chọn HLV có trong danh sách.", "danger")
        else:
            db.update_class(class_id, name, level, coach_id, max_students, tuition_fee, status, schedule, location, description, program)
            flash("Đã cập nhật thông tin lớp.", "success")
            return redirect(url_for("classes.class_detail", class_id=class_id))

    return render_template("classes/form.html", is_edit=True, cl=cl, coaches=coaches, active_page="classes")


@bp.route("/classes/<class_id>/groups", methods=["GET", "POST"])
@admin_required
def class_groups(class_id):
    cl = db.get_class_by_id(class_id)
    if not cl or cl.get("program_type") != "Phong trào":
        abort(404)
    if request.method == "POST":
        try:
            db.save_group(class_id, request.form.get("group_code"), request.form.getlist("coach_ids"))
        except ValueError as error:
            flash(str(error), "danger")
        else:
            flash("Đã lưu phân công HLV.", "success")
        return redirect(url_for("classes.class_groups", class_id=class_id))
    return render_template("classes/groups.html", cl=cl, codes=GROUP_NAMES,
                           coaches=db.get_all_coaches(), active_page="classes")


@bp.route("/classes/<class_id>/delete", methods=["POST"])
@admin_required
def class_delete(class_id):
    db.delete_class(class_id)
    flash(f"Đã xóa lớp {class_id}.", "success")
    return redirect(url_for("classes.class_list"))
