from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..web import admin_required, db, login_required, valid_date, valid_month

bp = Blueprint("payments", __name__)


@bp.post("/payments/enrollments/<enrollment_id>/paid")
@login_required
def roster_payment_paid(enrollment_id):
    enrollment = db.active_enrollment(enrollment_id)
    if enrollment is None:
        abort(404)
    class_id = enrollment["class_id"]
    if g.user["role"] != "admin" and not db.coach_can_manage_placement(
        g.user.get("coach_id"), db.get_class_by_id(class_id), enrollment.get("group_code")
    ):
        abort(403)

    month = request.form.get("billing_month", "")
    receipt_date = request.form.get("payment_date", "")
    if not valid_month(month):
        abort(400, "Tháng học phí không hợp lệ.")
    if not valid_date(receipt_date) or receipt_date > date.today().isoformat():
        flash("Nhập ngày thực nhận hợp lệ, không sau ngày hôm nay.", "danger")
    else:
        try:
            db.mark_tuition_paid(enrollment, month + "-01", receipt_date)
        except ValueError as error:
            flash(str(error), "danger")
        else:
            flash("Đã lưu trạng thái đóng học phí và ngày thực nhận.", "success")
    return redirect(url_for("classes.class_detail", class_id=class_id, month=month))


@bp.route("/payments")
@admin_required
def payment_list():
    status = request.args.get("status", "").strip()
    query = request.args.get("q", "").strip()
    month = request.args.get("month", date.today().isoformat()[:7])
    if not valid_month(month):
        abort(400, "Tháng học phí không hợp lệ.")
    class_id = request.args.get("class_id", "")
    include_samples = db.is_demo or request.args.get("samples") == "1"
    student_ids = {student["id"] for student in db.reporting_students(include_samples)}

    all_payments = [payment for payment in db.get_all_payments(billing_month=month + "-01")
                    if payment["student_id"] in student_ids]
    if class_id:
        all_payments = [p for p in all_payments if p["class_id"] == class_id]
    payments = [
        p for p in all_payments
        if (not status or p["status"] == status)
        and (not query or any(query.casefold() in p[key].casefold()
                              for key in ("id", "student_name", "student_phone", "class_name")))
    ]

    total_collected = sum(p.get("paid_amount", 0) for p in all_payments)
    total_receivable = sum(p.get("amount", 0) for p in all_payments)
    total_debt = max(0, total_receivable - total_collected)
    paid_count = sum(1 for p in all_payments if p.get("status") in ["Đã thanh toán", "Paid"])
    unpaid_count = sum(1 for p in all_payments if p.get("status") not in ["Đã thanh toán", "Paid"])
    collection_rate = round((total_collected / total_receivable * 100), 1) if total_receivable > 0 else 0

    return render_template("payments/index.html", payments=payments, query=query, selected_status=status,
                           total_collected=total_collected, total_debt=total_debt, total_receivable=total_receivable,
                           paid_count=paid_count, unpaid_count=unpaid_count, collection_rate=collection_rate,
                           billing_month=month, selected_class_id=class_id, classes=db.get_all_classes(),
                           include_samples=include_samples, active_page="payments")


@bp.route("/payments/record", methods=["GET", "POST"])
@admin_required
def payment_record():
    today = date.today().isoformat()
    selected_month = request.args.get("month", today[:7])
    if not valid_month(selected_month):
        abort(400, "Tháng học phí không hợp lệ.")
    classes = db.get_all_classes()
    student_id = request.args.get("student_id", "")
    class_id = ""
    paid_amount = "0"
    payment_date = today
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        class_id = request.form.get("class_id", "").strip()
        cl = next((cl for cl in classes if cl["id"] == class_id), None)
        paid_amount = request.form.get("paid_amount", "0")
        payment_date = request.form.get("payment_date", "").strip()
        selected_month = request.form.get("billing_month") or (payment_date or today)[:7]

        if not student_id or cl is None:
            flash("Vui lòng chọn học viên và lớp.", "danger")
        elif not valid_month(selected_month) or (payment_date and not valid_date(payment_date)):
            flash("Nhập tháng học phí và ngày đóng hợp lệ.", "danger")
        else:
            try:
                db.record_payment(student_id, class_id, cl["tuition_fee"], paid_amount, None, payment_date or None,
                                  request.form.get("payment_method") or None, request.form.get("note", "").strip(),
                                  billing_month=selected_month + "-01")
            except ValueError as error:
                flash(str(error), "danger")
            else:
                flash("Đã lưu khoản học phí.", "success")
                return redirect(url_for("payments.payment_list", month=selected_month))

    return render_template("payments/record.html", students=db.get_all_students(), classes=classes,
                           selected_student_id=student_id, selected_class_id=class_id, billing_month=selected_month,
                           return_month=selected_month if valid_month(selected_month) else today[:7],
                           paid_amount=paid_amount, payment_date=payment_date, active_page="payments")


@bp.route("/payments/<payment_id>/update", methods=["POST"])
@admin_required
def payment_update(payment_id):
    paid_amount = request.form.get("paid_amount", 0)
    status = request.form.get("status", "Đã thanh toán")
    payment_method = request.form.get("payment_method", "Chuyển khoản QR")
    note = request.form.get("note", "").strip()
    month = request.args.get("month")
    receipt_date = request.form.get("payment_date", "")
    if receipt_date and not valid_date(receipt_date):
        abort(400, "Ngày đóng không hợp lệ.")

    try:
        updated = db.update_payment(payment_id, paid_amount, status, payment_method, payment_date=receipt_date or None, note=note)
    except ValueError as error:
        flash(str(error), "danger")
    else:
        if updated:
            flash(f"Đã cập nhật khoản học phí {payment_id}.", "success")
        else:
            flash("Không tìm thấy khoản học phí.", "danger")
    return redirect(url_for("payments.payment_list", month=month, samples=request.args.get("samples")))
