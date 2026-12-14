from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..web import admin_required, db, login_required, valid_month

bp = Blueprint("students", __name__)


@bp.route("/students")
@admin_required
def student_list():
    query = request.args.get("q", "").strip()
    students = db.get_all_students(query=query)
    return render_template("students/index.html", students=students, query=query, active_page="students")


@bp.route("/students/new", methods=["GET", "POST"])
@admin_required
def student_new():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        gender = request.form.get("gender", "")
        phone = request.form.get("phone", "").strip()
        note = request.form.get("note", "").strip()

        if not name or not phone:
            flash("Vui lòng nhập họ tên và SĐT liên lạc.", "danger")
        else:
            new_st = db.add_student(name, gender, phone, note)
            flash(f"Đã thêm học viên {new_st['name']} ({new_st['id']}).", "success")
            return redirect(url_for("students.student_detail", student_id=new_st["id"]))

    return render_template("students/form.html", is_edit=False, student=None, active_page="students")


@bp.route("/students/<student_id>")
@admin_required
def student_detail(student_id):
    student = db.get_student_by_id(student_id)
    if not student:
        flash("Không tìm thấy học viên.", "danger")
        return redirect(url_for("students.student_list"))
    return render_template("students/detail.html", student=student, active_page="students")


@bp.route("/students/<student_id>/edit", methods=["GET", "POST"])
@login_required
def student_edit(student_id):
    is_coach = g.user["role"] == "coach"
    if is_coach and not db.coach_can_edit_student(g.user.get("coach_id"), student_id):
        abort(403)
    dialog = request.args.get("dialog") == "1"
    return_url = None
    requested_class = request.args.get("class_id")
    if is_coach or requested_class:
        placements = [e for e in db.data["enrollments"] if e["student_id"] == student_id and e["status"] != "Đã hủy"]
        class_id = next((e["class_id"] for e in placements if e["class_id"] == requested_class), None)
        if not class_id and is_coach:
            class_id = placements[0]["class_id"]
        if class_id:
            month = request.args.get("month")
            return_url = url_for("classes.class_detail", class_id=class_id, month=month if valid_month(month) else None)

    student = db.get_student_by_id(student_id)
    if not student:
        if dialog:
            abort(404)
        flash("Học viên không tồn tại.", "danger")
        return redirect(url_for("students.student_list"))

    error = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        gender = request.form.get("gender", student["gender"])
        phone = request.form.get("phone", "").strip()
        status = student["status"] if is_coach else request.form.get("status", "Active")
        note = request.form.get("note", "").strip()

        if not name or (student["phone"] and not phone):
            error = "Vui lòng nhập họ tên và SĐT liên lạc."
            student = dict(student, name=name, gender=gender, phone=phone, status=status, note=note)
            if not dialog:
                flash(error, "danger")
        else:
            db.update_student(student_id, name, gender, phone, status, note)
            flash("Đã cập nhật hồ sơ học viên.", "success")
            if dialog:
                return "", 204
            return redirect(return_url or url_for("students.student_detail", student_id=student_id))

    if dialog:
        action = url_for("students.student_edit", student_id=student_id, class_id=requested_class,
                         month=request.args.get("month"), dialog=1)
        return render_template("students/_edit_dialog.html", action=action, student=student, is_edit=True,
                               error=error), 422 if error else 200

    return render_template("students/form.html", is_edit=True, student=student, return_url=return_url,
                           active_page="classes" if is_coach else "students")


@bp.route("/students/<student_id>/delete", methods=["POST"])
@admin_required
def student_delete(student_id):
    db.delete_student(student_id)
    flash(f"Đã xóa học viên {student_id}.", "success")
    return redirect(url_for("students.student_list"))
