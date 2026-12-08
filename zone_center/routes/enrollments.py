from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..web import admin_required, db, login_required, valid_date

bp = Blueprint("enrollments", __name__)


def coach_groups(cl, coach_id):
    return {code: group for code, group in db.get_groups(cl["id"]).items() if coach_id in group["coach_ids"]}


def check_coach_placement(cl, group_code):
    if not db.coach_can_manage_placement(g.user.get("coach_id"), cl, group_code):
        abort(403)


@bp.route("/classes/<class_id>/register-student", methods=["GET", "POST"])
@login_required
def coach_register_student(class_id):
    cl = db.get_class_by_id(class_id)
    coach_id = g.user.get("coach_id")
    if g.user["role"] != "coach" or not cl or not db.can_view_class(cl, coach_id):
        abort(403)
    groups = coach_groups(cl, coach_id)
    selected_group = request.form.get("group_code", "")
    if request.method == "POST":
        group_code = selected_group or None
        check_coach_placement(cl, group_code)
        mode = request.form.get("mode")
        if mode == "existing":
            student_id = request.form.get("student_id", "").strip().upper()
            if not db.coach_has_student_history(coach_id, student_id):
                abort(403)
            success, message = db.enroll_student(student_id, class_id, auto_create_payment=False,
                                                 group_code=group_code)
        elif mode == "new":
            name = request.form.get("name", "").strip()
            phone = request.form.get("phone", "").strip()
            gender = request.form.get("gender", "")
            if not name or not phone or gender not in ("Male", "Female", "Other"):
                success, message = False, "Vui lòng nhập họ tên, SĐT và giới tính."
            else:
                try:
                    db.register_new_student(class_id, group_code, name, gender, phone, request.form.get("note", ""))
                except ValueError as error:
                    success, message = False, str(error)
                else:
                    success, message = True, "Đã tạo hồ sơ và ghi danh học viên."
        else:
            abort(400)
        flash(message, "success" if success else "danger")
        if success:
            return redirect(url_for("classes.class_detail", class_id=class_id))
    return render_template("enrollments/coach_register.html", cl=cl, groups=groups,
                           selected_group=selected_group, active_page="classes")


@bp.route("/enrollments")
@admin_required
def enrollment_list():
    class_id = request.args.get("class_id", "").strip()
    status = request.args.get("status", "").strip()
    enrollments = db.get_all_enrollments(class_id=class_id or None, status=status or None)
    classes = db.get_all_classes()
    return render_template("enrollments/index.html", enrollments=enrollments, classes=classes,
                           selected_class_id=class_id, selected_status=status, active_page="enrollments")


@bp.route("/enrollments/register", methods=["GET", "POST"])
@admin_required
def enrollment_register():
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        class_id = request.form.get("class_id", "").strip()
        enroll_date = request.form.get("enroll_date", "").strip()
        auto_payment = request.form.get("auto_payment") == "yes"

        if not student_id or not class_id:
            flash("Vui lòng chọn học viên và lớp bóng rổ.", "danger")
        elif enroll_date and not valid_date(enroll_date):
            flash("Nhập ngày ghi danh hợp lệ.", "danger")
        else:
            success, msg = db.enroll_student(student_id, class_id, enroll_date=enroll_date or None,
                                             auto_create_payment=auto_payment, group_code=request.form.get("group_code") or None)
            if success:
                flash(msg, "success")
                return redirect(url_for("classes.class_detail", class_id=class_id))
            else:
                flash(msg, "danger")

    students = db.get_all_students()
    classes = db.get_all_classes()
    selected_student_id = request.values.get("student_id", "")
    selected_class_id = request.values.get("class_id", "")

    return render_template("enrollments/register.html", students=students, classes=classes,
                           selected_student_id=selected_student_id, selected_class_id=selected_class_id,
                           groups={cl["id"]: db.get_groups(cl["id"]) for cl in classes},
                           active_page="enrollments")


@bp.route("/enrollments/<enrollment_id>/transfer", methods=["GET", "POST"])
@login_required
def enrollment_transfer(enrollment_id):
    row = db.active_enrollment(enrollment_id)
    if not row:
        abort(404)
    cl = db.get_class_by_id(row["class_id"])
    is_coach = g.user["role"] == "coach"
    if is_coach:
        check_coach_placement(cl, row.get("group_code"))
        groups = coach_groups(cl, g.user.get("coach_id"))
    else:
        groups = db.get_groups(row["class_id"])
    if not groups:
        abort(404)
    enrollment = {**row, "class_name": cl["name"], "student_name": db.get_student_by_id(row["student_id"])["name"]}
    if request.method == "POST":
        group_code = request.form.get("group_code")
        if is_coach and group_code not in groups:
            abort(403)
        try:
            db.transfer_group(enrollment_id, group_code)
        except ValueError as error:
            flash(str(error), "danger")
        else:
            flash("Đã chuyển nhóm tập.", "success")
            return redirect(url_for("classes.class_detail", class_id=enrollment["class_id"]))
    return render_template("enrollments/transfer.html", enrollment=enrollment, groups=groups,
                           active_page="classes" if is_coach else "enrollments")


@bp.route("/enrollments/<enrollment_id>/cancel", methods=["POST"])
@login_required
def enrollment_cancel(enrollment_id):
    enrollment = db.active_enrollment(enrollment_id)
    if g.user["role"] == "coach":
        if not enrollment:
            abort(404)
        cl = db.get_class_by_id(enrollment["class_id"])
        check_coach_placement(cl, enrollment.get("group_code"))
    success, msg = db.cancel_enrollment(enrollment_id)
    if success:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    if enrollment and (g.user["role"] == "coach" or request.args.get("redirect_back") == "class"):
        return redirect(url_for("classes.class_detail", class_id=enrollment["class_id"]))
    return redirect(url_for("enrollments.enrollment_list"))
