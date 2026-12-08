from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from ..web import admin_required, db

bp = Blueprint("coaches", __name__)


@bp.route("/coaches")
@admin_required
def coach_list():
    query = request.args.get("q", "").strip()
    coaches = db.get_all_coaches(query=query)
    return render_template("coaches/index.html", coaches=coaches, query=query, active_page="coaches")


@bp.route("/coaches/new", methods=["GET", "POST"])
@admin_required
def coach_new():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        experience = request.form.get("experience", "").strip()
        specialty = request.form.get("specialty", "").strip()
        bio = request.form.get("bio", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not name or not phone or not email:
            flash("Vui lòng nhập họ tên, SĐT và email.", "danger")
        elif not db.is_demo and len(password) < 12:
            flash("Mật khẩu của HLV phải có ít nhất 12 ký tự.", "danger")
        else:
            try:
                new_coach = db.add_coach(name, phone, email, experience, specialty, bio,
                                         create_user_account=True, username=username, password=password)
            except ValueError as error:
                flash(str(error), "danger")
            else:
                flash(f"Đã thêm HLV {new_coach['name']} ({new_coach['id']}) và tạo tài khoản đăng nhập.", "success")
                return redirect(url_for("coaches.coach_detail", coach_id=new_coach["id"]))

    return render_template("coaches/form.html", is_edit=False, coach=None, active_page="coaches")


@bp.route("/coaches/<coach_id>")
@admin_required
def coach_detail(coach_id):
    coach = db.get_coach_by_id(coach_id)
    if not coach:
        flash("Không tìm thấy HLV.", "danger")
        return redirect(url_for("coaches.coach_list"))
    has_account = any(user.get("coach_id") == coach_id for user in db.data["users"])
    return render_template("coaches/detail.html", coach=coach, has_account=has_account, active_page="coaches")


@bp.post("/coaches/<coach_id>/account")
@admin_required
def coach_account(coach_id):
    coach = db.get_coach_by_id(coach_id)
    if not coach:
        abort(404)
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    if any(user.get("coach_id") == coach_id for user in db.data["users"]):
        flash("HLV này đã có tài khoản.", "danger")
    elif not username or len(password) < 12:
        flash("Nhập tên đăng nhập và mật khẩu có ít nhất 12 ký tự.", "danger")
    elif db.get_user_by_username(username):
        flash("Tên đăng nhập này đã được sử dụng.", "danger")
    else:
        db.create_account(username, coach["name"], generate_password_hash(password), coach_id=coach_id)
        flash("Đã tạo tài khoản HLV.", "success")
    return redirect(url_for("coaches.coach_detail", coach_id=coach_id))


@bp.route("/coaches/<coach_id>/edit", methods=["GET", "POST"])
@admin_required
def coach_edit(coach_id):
    coach = db.get_coach_by_id(coach_id)
    if not coach:
        flash("HLV không tồn tại.", "danger")
        return redirect(url_for("coaches.coach_list"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        experience = request.form.get("experience", "").strip()
        specialty = request.form.get("specialty", "").strip()
        bio = request.form.get("bio", "").strip()
        status = request.form.get("status", "Active")

        if not name or not phone or not email:
            flash("Vui lòng nhập họ tên, SĐT và email.", "danger")
        else:
            db.update_coach(coach_id, name, phone, email, experience, specialty, bio, status)
            flash("Đã cập nhật hồ sơ HLV.", "success")
            return redirect(url_for("coaches.coach_detail", coach_id=coach_id))

    return render_template("coaches/form.html", is_edit=True, coach=coach, active_page="coaches")


@bp.route("/coaches/<coach_id>/delete", methods=["POST"])
@admin_required
def coach_delete(coach_id):
    db.delete_coach(coach_id)
    flash(f"Đã xóa HLV {coach_id}.", "success")
    return redirect(url_for("coaches.coach_list"))
