from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..web import admin_required, db, login_required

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
        gender = request.form.get("gender", "Male")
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
    return_url = None
    if is_coach:
        placements = [e for e in db.data["enrollments"] if e["student_id"] == student_id and e["status"] != "Đã hủy"]
        requested_class = request.args.get("class_id")
        class_id = next((e["class_id"] for e in placements if e["class_id"] == requested_class), placements[0]["class_id"])
        return_url = url_for("classes.class_detail", class_id=class_id)

    student = db.get_student_by_id(student_id)
    if not student:
        flash("Học viên không tồn tại.", "danger")
        return redirect(url_for("students.student_list"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        gender = request.form.get("gender", "Male")
        phone = request.form.get("phone", "").strip()
        status = student["status"] if is_coach else request.form.get("status", "Active")
        note = request.form.get("note", "").strip()

        if not name or not phone:
            flash("Vui lòng nhập họ tên và SĐT liên lạc.", "danger")
        else:
            db.update_student(student_id, name, gender, phone, status, note)
            flash("Đã cập nhật hồ sơ học viên.", "success")
            return redirect(return_url or url_for("students.student_detail", student_id=student_id))

    return render_template("students/form.html", is_edit=True, student=student, return_url=return_url,
                           active_page="classes" if is_coach else "students")


@bp.route("/students/<student_id>/delete", methods=["POST"])
@admin_required
def student_delete(student_id):
    db.delete_student(student_id)
    flash(f"Đã xóa học viên {student_id}.", "success")
    return redirect(url_for("students.student_list"))
