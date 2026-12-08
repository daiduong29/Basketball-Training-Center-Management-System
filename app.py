from flask import Flask, abort, render_template, request, redirect, url_for, flash, session, g
from functools import wraps
from datetime import datetime, date
import os
from secrets import compare_digest, token_hex
from data_manager import db

app = Flask(__name__)
app.secret_key = os.environ.get("ZONE_SECRET_KEY") or token_hex(32)

def csrf_token():
    if "_csrf_token" not in session:
        session["_csrf_token"] = token_hex(32)
    return session["_csrf_token"]

def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False

# Context processor for templates
@app.context_processor
def inject_globals():
    return {
        "current_user": g.user if hasattr(g, 'user') else None,
        "csrf_token": csrf_token,
        "now": datetime.now(),
        "today_str": datetime.now().strftime("%Y-%m-%d")
    }

@app.before_request
def load_logged_in_user():
    if request.endpoint == "static":
        return
    db.lock.acquire()
    g.data_lock = db.lock
    if request.method == "POST":
        expected = session.get("_csrf_token", "")
        received = request.form.get("_csrf_token", "")
        if not expected or not compare_digest(expected.encode(), received.encode()):
            abort(400, "Invalid or expired form token. Reload the page and try again.")
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
    else:
        g.user = db.get_user_by_id(user_id)
        if not g.user or not g.user.get("session_id") or session.get("login_session_id") != g.user["session_id"]:
            session.clear()
            g.user = None

@app.teardown_request
def release_data_lock(error):
    lock = g.pop("data_lock", None)
    if lock is not None:
        lock.release()

def visible_classes(**filters):
    if g.user["role"] == "coach":
        if not g.user.get("coach_id"):
            return []
        filters["coach_id"] = g.user["coach_id"]
    return db.get_all_classes(**filters)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if g.user is None:
            flash("Please sign in to access this feature!", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if g.user is None:
            flash("Please sign in to proceed!", "warning")
            return redirect(url_for("login"))
        if g.user.get("role") != "admin":
            flash("You do not have Administrator permissions to perform this action!", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated_function

# ========================================================
# 1. USER AUTHENTICATION & PROFILE MANAGEMENT
# ========================================================

@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        user = db.authenticate(username, password)
        if user:
            session.clear()
            session["user_id"] = user["id"]
            session["login_session_id"] = user["session_id"]
            flash(f"Welcome back, {user['full_name']}! Signed in successfully.", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username or password!", "danger")

    return render_template("login.html")

@app.post("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been signed out successfully.", "success")
    return redirect(url_for("login"))

@app.route("/profile", methods=["GET", "POST"])
@login_required
def user_profile():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        bio = request.form.get("bio", "").strip()

        if not full_name or not email or not phone:
            flash("Please fill in all required fields!", "danger")
        else:
            db.update_user_profile(g.user["id"], full_name, email, phone, bio)
            flash("Profile updated successfully!", "success")
            return redirect(url_for("user_profile"))

    return render_template("profile.html", active_page="profile")

@app.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        old_pwd = request.form.get("old_password", "").strip()
        new_pwd = request.form.get("new_password", "").strip()
        confirm_pwd = request.form.get("confirm_password", "").strip()

        if not old_pwd or not new_pwd:
            flash("Please enter all required password fields!", "danger")
        elif new_pwd != confirm_pwd:
            flash("New password and confirmation password do not match!", "danger")
        elif len(new_pwd) < 6:
            flash("New password must be at least 6 characters long!", "warning")
        else:
            success, msg = db.change_user_password(g.user["id"], old_pwd, new_pwd)
            if success:
                session["login_session_id"] = g.user["session_id"]
                flash(msg, "success")
                return redirect(url_for("user_profile"))
            else:
                flash(msg, "danger")

    return render_template("change_password.html", active_page="change_password")

@app.route("/reset-demo-data", methods=["POST"])
@admin_required
def reset_demo_data():
    db.reset_to_seed()
    session.clear()
    flash("All demo data for Zone Sport Center has been reset to defaults successfully!", "success")
    return redirect(url_for("dashboard"))

# ========================================================
# 2. DASHBOARD
# ========================================================

@app.route("/")
@app.route("/dashboard")
@login_required
def dashboard():
    stats = db.get_dashboard_summary()
    if g.user["role"] == "coach":
        class_ids = {cl["id"] for cl in visible_classes()}
        stats["class_stats"] = [cl for cl in stats["class_stats"] if cl["id"] in class_ids]
    return render_template("dashboard.html", stats=stats, active_page="dashboard")

# ========================================================
# 3. STUDENT MANAGEMENT
# ========================================================

@app.route("/students")
@login_required
def student_list():
    query = request.args.get("q", "").strip()
    students = db.get_all_students(query=query)
    return render_template("students/index.html", students=students, query=query, active_page="students")

@app.route("/students/new", methods=["GET", "POST"])
@admin_required
def student_new():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        dob = request.form.get("dob", "").strip()
        gender = request.form.get("gender", "Male")
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        note = request.form.get("note", "").strip()

        if not name or not phone or not dob:
            flash("Full Name, Date of Birth, and Phone Number are required!", "danger")
        elif not valid_date(dob) or date.fromisoformat(dob) > date.today():
            flash("Enter a valid date of birth that is no later than today.", "danger")
        else:
            new_st = db.add_student(name, dob, gender, phone, address, note)
            flash(f"Student '{new_st['name']}' (ID: {new_st['id']}) registered successfully!", "success")
            return redirect(url_for("student_detail", student_id=new_st["id"]))

    return render_template("students/form.html", is_edit=False, student=None, active_page="students")

@app.route("/students/<student_id>")
@login_required
def student_detail(student_id):
    student = db.get_student_by_id(student_id)
    if not student:
        flash("Student not found!", "danger")
        return redirect(url_for("student_list"))
    if g.user["role"] == "coach":
        class_ids = {cl["id"] for cl in visible_classes()}
        student["classes"] = [cl for cl in student["classes"] if cl["id"] in class_ids]
    return render_template("students/detail.html", student=student, active_page="students")

@app.route("/students/<student_id>/edit", methods=["GET", "POST"])
@admin_required
def student_edit(student_id):
    student = db.get_student_by_id(student_id)
    if not student:
        flash("Student does not exist!", "danger")
        return redirect(url_for("student_list"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        dob = request.form.get("dob", "").strip()
        gender = request.form.get("gender", "Male")
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        status = request.form.get("status", "Active")
        note = request.form.get("note", "").strip()

        if not name or not phone or not dob:
            flash("Full Name, Date of Birth, and Phone Number are required!", "danger")
        elif not valid_date(dob) or date.fromisoformat(dob) > date.today():
            flash("Enter a valid date of birth that is no later than today.", "danger")
        else:
            db.update_student(student_id, name, dob, gender, phone, address, status, note)
            flash("Student profile updated successfully!", "success")
            return redirect(url_for("student_detail", student_id=student_id))

    return render_template("students/form.html", is_edit=True, student=student, active_page="students")

@app.route("/students/<student_id>/delete", methods=["POST"])
@admin_required
def student_delete(student_id):
    db.delete_student(student_id)
    flash(f"Student {student_id} deleted successfully!", "success")
    return redirect(url_for("student_list"))

# ========================================================
# 4. COACH MANAGEMENT
# ========================================================

@app.route("/coaches")
@admin_required
def coach_list():
    query = request.args.get("q", "").strip()
    coaches = db.get_all_coaches(query=query)
    return render_template("coaches/index.html", coaches=coaches, query=query, active_page="coaches")

@app.route("/coaches/new", methods=["GET", "POST"])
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
            flash("Full Name, Phone Number, and Email Address are required!", "danger")
        else:
            try:
                new_coach = db.add_coach(name, phone, email, experience, specialty, bio,
                                         create_user_account=True, username=username, password=password)
            except ValueError as error:
                flash(str(error), "danger")
            else:
                flash(f"Coach '{new_coach['name']}' (ID: {new_coach['id']}) added successfully with system login credentials created!", "success")
                return redirect(url_for("coach_detail", coach_id=new_coach["id"]))

    return render_template("coaches/form.html", is_edit=False, coach=None, active_page="coaches")

@app.route("/coaches/<coach_id>")
@admin_required
def coach_detail(coach_id):
    coach = db.get_coach_by_id(coach_id)
    if not coach:
        flash("Coach not found!", "danger")
        return redirect(url_for("coach_list"))
    return render_template("coaches/detail.html", coach=coach, active_page="coaches")

@app.route("/coaches/<coach_id>/edit", methods=["GET", "POST"])
@admin_required
def coach_edit(coach_id):
    coach = db.get_coach_by_id(coach_id)
    if not coach:
        flash("Coach does not exist!", "danger")
        return redirect(url_for("coach_list"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        experience = request.form.get("experience", "").strip()
        specialty = request.form.get("specialty", "").strip()
        bio = request.form.get("bio", "").strip()
        status = request.form.get("status", "Active")

        if not name or not phone or not email:
            flash("Full Name, Phone Number, and Email Address are required!", "danger")
        else:
            db.update_coach(coach_id, name, phone, email, experience, specialty, bio, status)
            flash("Coach profile updated successfully!", "success")
            return redirect(url_for("coach_detail", coach_id=coach_id))

    return render_template("coaches/form.html", is_edit=True, coach=coach, active_page="coaches")

@app.route("/coaches/<coach_id>/delete", methods=["POST"])
@admin_required
def coach_delete(coach_id):
    db.delete_coach(coach_id)
    flash(f"Coach {coach_id} deleted successfully!", "success")
    return redirect(url_for("coach_list"))

# ========================================================
# 5. CLASS MANAGEMENT
# ========================================================

@app.route("/classes")
@login_required
def class_list():
    query = request.args.get("q", "").strip()
    level = request.args.get("level", "").strip()
    status = request.args.get("status", "").strip()

    classes = visible_classes(level=level or None, status=status or None, query=query or None)
    return render_template("classes/index.html", classes=classes, query=query,
                           selected_level=level, selected_status=status, active_page="classes")

@app.route("/classes/new", methods=["GET", "POST"])
@admin_required
def class_new():
    coaches = db.get_all_coaches()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        level = request.form.get("level", "Beginner")
        coach_id = request.form.get("coach_id", "").strip()
        max_students = request.form.get("max_students", type=int)
        tuition_fee = request.form.get("tuition_fee", type=int)
        status = request.form.get("status", "Đang học")
        schedule = request.form.get("schedule", "").strip()
        location = request.form.get("location", "Zone Arena Court 1").strip()
        description = request.form.get("description", "").strip()

        if not name or not schedule:
            flash("Class Name and Schedule are required!", "danger")
        elif max_students is None or not 1 <= max_students <= 50 or tuition_fee is None or tuition_fee < 0:
            flash("Capacity must be between 1 and 50, and tuition must be zero or more.", "danger")
        elif coach_id and not db.get_coach_by_id(coach_id):
            flash("Choose an existing coach.", "danger")
        else:
            new_cl = db.add_class(name, level, coach_id, max_students, tuition_fee, status, schedule, location, description)
            flash(f"Class '{new_cl['name']}' (ID: {new_cl['id']}) created successfully!", "success")
            return redirect(url_for("class_detail", class_id=new_cl["id"]))

    return render_template("classes/form.html", is_edit=False, cl=None, coaches=coaches, active_page="classes")

@app.route("/classes/<class_id>")
@login_required
def class_detail(class_id):
    cl = db.get_class_by_id(class_id)
    if not cl:
        flash("Class not found!", "danger")
        return redirect(url_for("class_list"))
    if g.user["role"] == "coach" and (not g.user.get("coach_id") or cl["coach_id"] != g.user["coach_id"]):
        abort(403)
    return render_template("classes/detail.html", cl=cl, active_page="classes")

@app.route("/classes/<class_id>/edit", methods=["GET", "POST"])
@admin_required
def class_edit(class_id):
    cl = db.get_class_by_id(class_id)
    if not cl:
        flash("Class does not exist!", "danger")
        return redirect(url_for("class_list"))

    coaches = db.get_all_coaches()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        level = request.form.get("level", "Beginner")
        coach_id = request.form.get("coach_id", "").strip()
        max_students = request.form.get("max_students", type=int)
        tuition_fee = request.form.get("tuition_fee", type=int)
        status = request.form.get("status", "Đang học")
        schedule = request.form.get("schedule", "").strip()
        location = request.form.get("location", "").strip()
        description = request.form.get("description", "").strip()

        if not name or not schedule:
            flash("Class Name and Schedule are required!", "danger")
        elif max_students is None or not max(1, cl["current_students"]) <= max_students <= 50 or tuition_fee is None or tuition_fee < 0:
            flash("Capacity must fit the current roster and be at most 50. Tuition must be zero or more.", "danger")
        elif coach_id and not db.get_coach_by_id(coach_id):
            flash("Choose an existing coach.", "danger")
        else:
            db.update_class(class_id, name, level, coach_id, max_students, tuition_fee, status, schedule, location, description)
            flash("Class information updated successfully!", "success")
            return redirect(url_for("class_detail", class_id=class_id))

    return render_template("classes/form.html", is_edit=True, cl=cl, coaches=coaches, active_page="classes")

@app.route("/classes/<class_id>/delete", methods=["POST"])
@admin_required
def class_delete(class_id):
    db.delete_class(class_id)
    flash(f"Class {class_id} deleted successfully!", "success")
    return redirect(url_for("class_list"))

# ========================================================
# 6. ENROLLMENT MANAGEMENT
# ========================================================

@app.route("/enrollments")
@admin_required
def enrollment_list():
    class_id = request.args.get("class_id", "").strip()
    status = request.args.get("status", "").strip()
    enrollments = db.get_all_enrollments(class_id=class_id or None, status=status or None)
    classes = db.get_all_classes()
    return render_template("enrollments/index.html", enrollments=enrollments, classes=classes,
                           selected_class_id=class_id, selected_status=status, active_page="enrollments")

@app.route("/enrollments/register", methods=["GET", "POST"])
@admin_required
def enrollment_register():
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        class_id = request.form.get("class_id", "").strip()
        enroll_date = request.form.get("enroll_date", "").strip()
        auto_payment = request.form.get("auto_payment") == "yes"

        if not student_id or not class_id:
            flash("Please select both a student and a basketball class!", "danger")
        elif enroll_date and not valid_date(enroll_date):
            flash("Enter a valid enrollment date.", "danger")
        else:
            success, msg = db.enroll_student(student_id, class_id, enroll_date=enroll_date or None, auto_create_payment=auto_payment)
            if success:
                flash(msg, "success")
                return redirect(url_for("class_detail", class_id=class_id))
            else:
                flash(msg, "danger")

    students = db.get_all_students()
    classes = db.get_all_classes()
    selected_student_id = request.args.get("student_id", "")
    selected_class_id = request.args.get("class_id", "")

    return render_template("enrollments/register.html", students=students, classes=classes,
                           selected_student_id=selected_student_id, selected_class_id=selected_class_id,
                           active_page="enrollments")

@app.route("/enrollments/<enrollment_id>/cancel", methods=["POST"])
@admin_required
def enrollment_cancel(enrollment_id):
    success, msg = db.cancel_enrollment(enrollment_id)
    if success:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    redirect_back = request.args.get("redirect_back")
    if redirect_back == "class" and request.args.get("class_id"):
        return redirect(url_for("class_detail", class_id=request.args.get("class_id")))
    return redirect(url_for("enrollment_list"))

# ========================================================
# 10. TUITION & PAYMENT MANAGEMENT
# ========================================================

@app.route("/payments")
@admin_required
def payment_list():
    status = request.args.get("status", "").strip()
    query = request.args.get("q", "").strip()

    payments = db.get_all_payments(status=status or None, query=query or None)
    all_payments = db.get_all_payments()

    total_collected = sum(p.get("paid_amount", 0) for p in all_payments)
    total_receivable = sum(p.get("amount", 0) for p in all_payments)
    total_debt = max(0, total_receivable - total_collected)
    paid_count = sum(1 for p in all_payments if p.get("status") in ["Đã thanh toán", "Paid"])
    unpaid_count = sum(1 for p in all_payments if p.get("status") not in ["Đã thanh toán", "Paid"])
    collection_rate = round((total_collected / total_receivable * 100), 1) if total_receivable > 0 else 0

    return render_template("payments/index.html", payments=payments, query=query, selected_status=status,
                           total_collected=total_collected, total_debt=total_debt, total_receivable=total_receivable,
                           paid_count=paid_count, unpaid_count=unpaid_count, collection_rate=collection_rate,
                           active_page="payments")

@app.route("/payments/record", methods=["GET", "POST"])
@admin_required
def payment_record():
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        class_id = request.form.get("class_id", "").strip()
        amount = request.form.get("amount", 0)
        paid_amount = request.form.get("paid_amount", 0)
        status = request.form.get("status", "Đã thanh toán")
        payment_date = request.form.get("payment_date", "").strip()
        payment_method = request.form.get("payment_method", "Tiền mặt")
        note = request.form.get("note", "").strip()

        if not student_id or not class_id:
            flash("Please select both a student and a class!", "danger")
        elif payment_date and not valid_date(payment_date):
            flash("Enter a valid payment date.", "danger")
        else:
            try:
                db.record_payment(student_id, class_id, amount, paid_amount, status, payment_date or None, payment_method, note)
            except ValueError as error:
                flash(str(error), "danger")
            else:
                flash("Tuition payment invoice recorded successfully!", "success")
                return redirect(url_for("payment_list"))

    students = db.get_all_students()
    classes = db.get_all_classes()
    selected_student_id = request.args.get("student_id", "")

    return render_template("payments/record.html", students=students, classes=classes,
                           selected_student_id=selected_student_id, active_page="payments")

@app.route("/payments/<payment_id>/update", methods=["POST"])
@admin_required
def payment_update(payment_id):
    paid_amount = request.form.get("paid_amount", 0)
    status = request.form.get("status", "Đã thanh toán")
    payment_method = request.form.get("payment_method", "Chuyển khoản QR")
    note = request.form.get("note", "").strip()

    try:
        updated = db.update_payment(payment_id, paid_amount, status, payment_method, note=note)
    except ValueError as error:
        flash(str(error), "danger")
    else:
        if updated:
            flash(f"Payment invoice {payment_id} updated successfully!", "success")
        else:
            flash("Payment invoice not found.", "danger")
    return redirect(url_for("payment_list"))

# ========================================================
# ATTENDANCE & PRACTICE TRACKING
# ========================================================

@app.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance_view():
    classes = visible_classes()
    allowed_class_ids = {cl["id"] for cl in classes}
    selected_class_id = request.args.get("class_id") or (classes[0]["id"] if classes else None)
    selected_date = request.args.get("date") or datetime.now().strftime("%Y-%m-%d")

    if request.method == "POST":
        target_class_id = request.form.get("class_id")
        target_date = request.form.get("date")
        if target_class_id not in allowed_class_ids:
            abort(403)
        if not valid_date(target_date):
            abort(400, "Enter a valid attendance date.")
        target_class = db.get_class_by_id(target_class_id)
        att_list = []
        for student in target_class["students"]:
            status = request.form.get(f"status_{student['id']}")
            if status not in {"Present", "Excused", "Absent"}:
                abort(400, "Select an attendance status for every student.")
            att_list.append({"student_id": student["id"], "status": status})
        db.record_attendance(target_class_id, att_list, target_date)
        flash(f"Attendance for date {target_date} in class '{target_class['name']}' saved successfully!", "success")
        return redirect(url_for("attendance_view", class_id=target_class_id, date=target_date))

    if selected_class_id is not None and selected_class_id not in allowed_class_ids:
        abort(403)
    if not valid_date(selected_date):
        abort(400, "Enter a valid attendance date.")
    selected_class = db.get_class_by_id(selected_class_id) if selected_class_id else None
    students_in_class = []

    if selected_class:
        existing_att = {
            a["student_id"]: a["status"]
            for a in db.data.get("attendances", [])
            if a["class_id"] == selected_class_id and a["date"] == selected_date
        }
        for s in selected_class["students"]:
            s_copy = dict(s)
            s_copy["attendance_status"] = existing_att.get(s["id"], "Present")
            students_in_class.append(s_copy)

    return render_template("attendance/index.html", classes=classes, selected_class=selected_class,
                           selected_date=selected_date, students_in_class=students_in_class,
                           active_page="attendance")

# ========================================================
# 11. REPORTS & STATISTICS
# ========================================================

@app.route("/reports")
@admin_required
def reports_view():
    summary = db.get_dashboard_summary()
    report_year = request.args.get("year", default=date.today().year, type=int)
    if not 1900 <= report_year <= 9999:
        abort(400, "Enter a report year between 1900 and 9999.")
    monthly_data = db.get_monthly_reports(target_year=report_year)
    return render_template("reports/index.html", summary=summary, monthly_data=monthly_data,
                           report_year=report_year, active_page="reports")

if __name__ == "__main__":
    print("=" * 60)
    print("ZONE SPORT CENTER - Basketball Training Center Management System")
    print("Running server at: http://127.0.0.1:5000")
    print("Admin Account: username 'admin' / password 'admin123'")
    print("Coach Account: username 'coach_nam' / password 'coach123'")
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000)
