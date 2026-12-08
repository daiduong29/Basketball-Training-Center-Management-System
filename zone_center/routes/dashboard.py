from datetime import date

from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from ..web import admin_required, db, login_required

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@bp.route("/dashboard")
@login_required
def dashboard():
    if g.user["role"] == "coach":
        return redirect(url_for("classes.class_list"))
    return render_template("dashboard.html", stats=db.get_dashboard_summary(), active_page="dashboard")


@bp.route("/reports")
@admin_required
def reports_view():
    summary = db.get_dashboard_summary()
    report_year = request.args.get("year", default=date.today().year, type=int)
    if not 1900 <= report_year <= 9999:
        abort(400, "Nhập năm báo cáo từ 1900 đến 9999.")
    monthly_data = db.get_monthly_reports(target_year=report_year)
    return render_template("reports/index.html", summary=summary, monthly_data=monthly_data,
                           report_year=report_year, active_page="reports")
