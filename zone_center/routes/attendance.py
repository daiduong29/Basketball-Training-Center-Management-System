from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..domain.attendance import ATTENDANCE_STATUSES
from ..web import db, login_required, valid_date, visible_classes


bp = Blueprint("attendance", __name__)


@bp.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance_view():
    can_mark = g.user["role"] == "coach"
    if request.method == "POST" and not can_mark:
        abort(403)

    today = date.today().isoformat()
    classes = visible_classes()
    selected_id = request.args.get("class_id")
    cl = next((row for row in classes if row["id"] == selected_id), classes[0] if not selected_id and classes else None)
    if selected_id and not cl:
        abort(403 if can_mark else 404)
    if request.method == "POST" and not selected_id:
        abort(400)

    coach_id = g.user.get("coach_id") if can_mark else None
    dates = db.attendance_dates(cl, coach_id) if cl else []
    day = request.args.get("date", dates[0] if dates and not can_mark else today)
    if not valid_date(day) or day > today:
        abort(400, "Chọn ngày điểm danh hợp lệ, không muộn hơn hôm nay.")

    if request.method == "POST":
        selections = {}
        for key, status in request.form.items():
            if key.startswith("status-"):
                student_id = key.removeprefix("status-")
                selections[student_id] = (status, request.form.get(f"previous-{student_id}", ""))
        try:
            saved_count = db.save_attendance(cl, day, coach_id, selections)
        except PermissionError as error:
            abort(403, str(error))
        except ValueError as error:
            flash(str(error), "danger")
        else:
            flash(f"Đã lưu điểm danh cho {saved_count} học viên." if saved_count else "Chưa có thay đổi để lưu.",
                  "success" if saved_count else "warning")
        return redirect(url_for("attendance.attendance_view", class_id=cl["id"], date=day))

    roster = db.attendance_roster(cl, day, coach_id) if cl else []
    counts = {status: sum(row["status"] == status for row in roster) for status in ATTENDANCE_STATUSES}
    return render_template("attendance/index.html", classes=classes, cl=cl, day=day, dates=dates,
                           roster=roster, counts=counts, can_mark=can_mark, statuses=ATTENDANCE_STATUSES,
                           active_page="attendance")
