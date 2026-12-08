from datetime import date, datetime
from functools import wraps
from secrets import compare_digest, token_hex

from flask import abort, current_app, flash, g, redirect, request, session, url_for
from werkzeug.local import LocalProxy


db = LocalProxy(lambda: g.zone_store)


def csrf_token():
    if "_csrf_token" not in session:
        session["_csrf_token"] = token_hex(32)
    return session["_csrf_token"]


def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def valid_month(value):
    return isinstance(value, str) and len(value) == 7 and valid_date(value + "-01")


def register_request_hooks(app):
    @app.context_processor
    def inject_globals():
        now = datetime.now()
        return {
            "current_user": g.get("user"),
            "csrf_token": csrf_token,
            "now": now,
            "today_str": now.date().isoformat(),
            "demo_mode": g.zone_store.is_demo if "zone_store" in g else False,
        }

    @app.before_request
    def open_store():
        if request.endpoint in (None, "static"):
            return
        writable = request.method == "POST"
        if writable:
            expected = session.get("_csrf_token", "")
            received = request.form.get("_csrf_token", "")
            if not expected or not compare_digest(expected.encode(), received.encode()):
                abort(400, "Biểu mẫu không hợp lệ hoặc đã hết hạn. Tải lại trang rồi thử lại.")

        g.zone_store = current_app.extensions["zone_store_factory"]()
        g.zone_store.begin(writable=writable)
        user_id = session.get("user_id")
        g.user = db.get_user_by_id(user_id) if user_id is not None else None
        if user_id is not None and (
            not g.user or not g.user.get("session_id") or session.get("login_session_id") != g.user["session_id"]
        ):
            session.clear()
            g.user = None

    @app.after_request
    def finish_store(response):
        if "zone_store" in g:
            g.zone_store.finish(success=response.status_code < 400)
        return response

    @app.teardown_request
    def close_store(error):
        store = g.pop("zone_store", None)
        if store is not None:
            store.close()


def visible_classes(**filters):
    if g.user["role"] == "coach":
        coach_id = g.user.get("coach_id")
        if not coach_id:
            return []
        filters["coach_id"] = coach_id
    return db.get_all_classes(**filters)


def login_required(view):
    @wraps(view)
    def protected(*args, **kwargs):
        if g.user is None:
            flash("Vui lòng đăng nhập để dùng chức năng này.", "warning")
            return redirect(url_for("accounts.login"))
        return view(*args, **kwargs)

    return protected


def admin_required(view):
    @wraps(view)
    def protected(*args, **kwargs):
        if g.user is None:
            flash("Vui lòng đăng nhập để tiếp tục.", "warning")
            return redirect(url_for("accounts.login"))
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return protected
