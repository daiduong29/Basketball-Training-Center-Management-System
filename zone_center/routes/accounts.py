from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from ..web import admin_required, db, login_required

bp = Blueprint("accounts", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        user = db.authenticate(username, password)
        if user:
            session.clear()
            session["user_id"] = user["id"]
            session["login_session_id"] = user["session_id"]
            flash(f"Chào {user['full_name']}! Bạn đã đăng nhập thành công.", "success")
            return redirect(url_for("dashboard.dashboard"))
        else:
            flash("Tên đăng nhập hoặc mật khẩu không đúng.", "danger")

    return render_template("login.html")


@bp.post("/logout")
@login_required
def logout():
    session.clear()
    flash("Bạn đã đăng xuất.", "success")
    return redirect(url_for("accounts.login"))


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def user_profile():
    is_edit = request.args.get("edit") == "1"
    profile = g.user
    if request.method == "POST":
        profile = {field: request.form.get(field, "").strip() for field in ("full_name", "email", "phone", "bio")}

        if not all(profile[field] for field in ("full_name", "email", "phone")):
            is_edit = True
            flash("Vui lòng điền các mục bắt buộc.", "danger")
        else:
            db.update_user_profile(g.user["id"], **profile)
            flash("Đã cập nhật hồ sơ.", "success")
            return redirect(url_for("accounts.user_profile"))

    return render_template("profile.html", is_edit=is_edit, profile=profile, active_page="profile")


@bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        old_pwd = request.form.get("old_password", "").strip()
        new_pwd = request.form.get("new_password", "").strip()
        confirm_pwd = request.form.get("confirm_password", "").strip()

        if not old_pwd or not new_pwd:
            flash("Vui lòng nhập đủ các mục mật khẩu.", "danger")
        elif new_pwd != confirm_pwd:
            flash("Mật khẩu mới và mật khẩu xác nhận không khớp.", "danger")
        elif len(new_pwd) < (6 if db.is_demo else 12):
            flash(f"Mật khẩu mới phải có ít nhất {6 if db.is_demo else 12} ký tự.", "warning")
        else:
            success, msg = db.change_user_password(g.user["id"], old_pwd, new_pwd)
            if success:
                session["login_session_id"] = g.user["session_id"]
                flash(msg, "success")
                return redirect(url_for("accounts.user_profile"))
            else:
                flash(msg, "danger")

    return render_template("change_password.html", active_page="change_password")


@bp.route("/reset-demo-data", methods=["POST"])
@admin_required
def reset_demo_data():
    if not db.is_demo:
        abort(404)
    db.reset_to_seed()
    session.clear()
    flash("Đã đặt lại dữ liệu mẫu.", "success")
    return redirect(url_for("dashboard.dashboard"))
