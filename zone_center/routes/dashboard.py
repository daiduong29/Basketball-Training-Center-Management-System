from datetime import date

from flask import Blueprint, abort, g, render_template, request

from ..web import admin_required, db, login_required

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@bp.route("/dashboard")
@login_required
def dashboard():
    if g.user["role"] == "coach":
        today = date.today()
        scheduled, assigned = db.get_coach_overview(g.user.get("coach_id"), today)
        return render_template("coach_today.html", today=today.isoformat(), scheduled=scheduled, assigned=assigned,
                               billing_month=today.isoformat()[:7], active_page="dashboard")
    include_samples = db.is_demo or request.args.get("samples") == "1"
    return render_template("dashboard.html", stats=db.get_dashboard_summary(include_samples),
                           include_samples=include_samples, active_page="dashboard")


@bp.route("/reports")
@admin_required
def reports_view():
    report_year = request.args.get("year", default=date.today().year, type=int)
    if not 1900 <= report_year <= 9999:
        abort(400, "Nhập năm báo cáo từ 1900 đến 9999.")
    include_samples = db.is_demo or request.args.get("samples") == "1"
    summary = db.get_dashboard_summary(include_samples)
    monthly_data = db.get_monthly_reports(report_year, include_samples)
    year_totals = {key: sum(month[key] for month in monthly_data) for key in ("receivable", "received")}
    return render_template("reports/index.html", summary=summary, monthly_data=monthly_data,
                           year_totals=year_totals, include_samples=include_samples,
                           report_year=report_year, active_page="reports")
