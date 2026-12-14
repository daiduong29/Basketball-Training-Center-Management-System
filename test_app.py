import unittest
from datetime import date, timedelta
from json import JSONDecodeError
from pathlib import Path
from tempfile import TemporaryDirectory
from zone_center import create_app
from zone_center.store import DataManager

class ZoneSportCenterTestCase(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.db = DataManager(Path(temporary.name) / "database.json")
        self.client = create_app(store=self.db, config={"TESTING": True}).test_client()

    def post(self, path, data=None, **kwargs):
        with self.client.session_transaction() as current_session:
            token = current_session.get("_csrf_token")
        if token is None:
            self.client.get("/login")
            with self.client.session_transaction() as current_session:
                token = current_session["_csrf_token"]
        return self.client.post(path, data={**(data or {}), "_csrf_token": token}, **kwargs)

    def login(self, username, password):
        return self.post('/login', data=dict(
            username=username,
            password=password
        ), follow_redirects=True)

    def logout(self):
        return self.post('/logout', follow_redirects=True)

    def set_up_grouped_class(self):
        cl = next(row for row in self.db.data["classes"] if row["id"] == "LH001")
        cl["program_type"] = "Phong trào"
        self.db.data["class_coaches"] = [{"class_id": cl["id"], "coach_id": coach_id}
                                         for coach_id in ("HLV001", "HLV002")]
        self.db.save_group(cl["id"], "small", ["HLV001"])
        self.db.save_group(cl["id"], "large", ["HLV002"])
        return cl

    def test_01_login_and_logout(self):
        print("Testing Login & Logout...")
        # Bad login
        res = self.login("admin", "wrongpass")
        self.assertIn("Tên đăng nhập hoặc mật khẩu không đúng".encode('utf-8'), res.data)

        # Successful Admin login
        res = self.login("admin", "admin123")
        self.assertEqual(res.status_code, 200)
        self.assertIn("ZONE SPORT CENTER".encode('utf-8'), res.data)
        self.assertIn("QUẢN TRỊ VIÊN".encode('utf-8'), res.data)

        # Logout
        res = self.logout()
        self.assertIn("Bạn đã đăng xuất".encode('utf-8'), res.data)

        # Successful Coach login
        res = self.login("coach_nam", "coach123")
        self.assertEqual(res.status_code, 200)
        self.assertIn("HLV".encode('utf-8'), res.data)
        print("-> Login & Logout: PASSED")

    def test_02_dashboard(self):
        print("Testing Dashboard...")
        self.login("admin", "admin123")
        res = self.client.get('/dashboard')
        self.assertEqual(res.status_code, 200)
        self.assertIn("TỔNG SỐ HỌC VIÊN".encode('utf-8'), res.data)
        self.assertIn("TỔNG SỐ HLV".encode('utf-8'), res.data)
        self.assertIn("LỚP TẬP LUYỆN".encode('utf-8'), res.data)
        print("-> Dashboard: PASSED")

    def test_reports_exclude_samples_and_distinguish_receipt_date_from_billing_month(self):
        self.db.data["students"] = [
            {"id": "HV001", "created_date": "2026-12-14"},
            {"id": "HV002", "created_date": "2026-12-01", "is_sample": True},
        ]
        self.db.data["enrollments"] = [
            {"student_id": "HV001", "class_id": "LH001", "enroll_date": None, "status": "Đang học"},
            {"student_id": "HV002", "class_id": "LH002", "enroll_date": "2026-12-01", "status": "Đang học"},
        ]
        self.db.data["payments"] = [
            {"student_id": "HV001", "billing_month": "2026-12-01", "payment_date": "2026-11-25", "amount": 800000, "paid_amount": 800000},
            {"student_id": "HV002", "billing_month": "2026-12-01", "payment_date": "2026-12-07", "amount": 800000, "paid_amount": 800000},
        ]
        summary = self.db.get_dashboard_summary()
        self.assertEqual((summary["total_students"], summary["total_enrollments"], summary["total_received"]), (1, 1, 800000))
        self.assertTrue(next(row for row in summary["class_stats"] if row["id"] == "LH002")["sample_only"])
        november, december = self.db.get_monthly_reports(2026)[-2:]
        self.assertEqual((november["received"], november["receivable"]), (800000, 0))
        self.assertEqual((december["received"], december["collected_for_billing_month"]), (0, 800000))
        self.assertEqual(self.db.get_monthly_reports(2026, include_samples=True)[-1]["received"], 800000)

    def test_03_student_crud(self):
        print("Testing Student CRUD...")
        self.login("admin", "admin123")

        # 1. List students
        res = self.client.get('/students')
        self.assertEqual(res.status_code, 200)
        self.assertIn("Nguyễn Văn An".encode('utf-8'), res.data)

        # 2. Add student
        res = self.post('/students/new', data={
            'name': 'John Doe Student',
            'dob': '2011-04-10',
            'gender': 'Male',
            'phone': '0919998888',
            'address': 'High Tech Park, Thu Duc',
            'note': 'Potential point guard 1m80'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn("John Doe Student".encode('utf-8'), res.data)

        # 3. Search student
        res = self.client.get('/students?q=0919998888')
        self.assertIn("John Doe Student".encode('utf-8'), res.data)

        # 4. Edit student
        st = next(s for s in self.db.get_all_students() if s['name'] == 'John Doe Student')
        res = self.post(f'/students/{st["id"]}/edit', data={
            'name': 'John Doe Updated',
            'dob': '2011-04-10',
            'gender': 'Male',
            'phone': '0919998888',
            'address': 'Updated Street Address',
            'status': 'Active',
            'note': 'Promoted to junior team'
        }, follow_redirects=True)
        self.assertIn("John Doe Updated".encode('utf-8'), res.data)

        # 5. Detail
        res = self.client.get(f'/students/{st["id"]}')
        self.assertEqual(res.status_code, 200)
        self.assertIn("HỒ SƠ HỌC VIÊN".encode('utf-8'), res.data)

        # 6. Delete
        res = self.post(f'/students/{st["id"]}/delete', follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertNotIn("John Doe Updated".encode('utf-8'), res.data)
        print("-> Student CRUD: PASSED")

    def test_04_coach_crud(self):
        print("Testing Coach CRUD...")
        self.login("admin", "admin123")

        # 1. Add Coach
        res = self.post('/coaches/new', data={
            'name': 'Coach Alex Turner',
            'phone': '0938123456',
            'email': 'alex.turner@zonesport.vn',
            'experience': '7 years',
            'specialty': '3-Point Shooting & Perimeter Defense',
            'bio': 'FIBA Level 2 Certified Coach',
            'username': 'coach_alex',
            'password': 'coach123'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn("Coach Alex Turner".encode('utf-8'), res.data)

        # 2. Detail
        coach = next(c for c in self.db.get_all_coaches() if c['name'] == 'Coach Alex Turner')
        res = self.client.get(f'/coaches/{coach["id"]}')
        self.assertEqual(res.status_code, 200)
        self.assertIn("3-Point Shooting", res.get_data(as_text=True))

        # 3. Coach login check with created account
        self.logout()
        res = self.login('coach_alex', 'coach123')
        self.assertEqual(res.status_code, 200)
        self.assertIn("Coach Alex Turner", res.get_data(as_text=True))
        print("-> Coach CRUD: PASSED")

    def test_05_class_and_enrollment(self):
        print("Testing Class and Enrollment...")
        self.login("admin", "admin123")

        # 1. Add Class with max 2 students
        res = self.post('/classes/new', data={
            'name': 'Small Group Test Camp',
            'level': 'Intermediate',
            'coach_id': 'HLV001',
            'max_students': '2',
            'tuition_fee': '1500000',
            'status': 'Đang mở đăng ký',
            'schedule': 'Sat - Sun',
            'training_time': '15:00–16:30',
            'location': 'Zone VIP Court',
            'description': 'Small camp with 2 trainees'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        cl = next(c for c in self.db.get_all_classes() if c['name'] == 'Small Group Test Camp')
        self.assertEqual(cl['training_time'], '15:00–16:30')
        self.assertIn('15:00–16:30'.encode(), res.data)

        # 2. Enroll student 1
        res = self.post('/enrollments/register', data={
            'student_id': 'HV001',
            'class_id': cl['id'],
            'enroll_date': '2026-10-30',
            'auto_payment': 'yes'
        }, follow_redirects=True)
        self.assertIn("Đã ghi danh".encode('utf-8'), res.data)

        # 3. Duplicate enroll check
        res = self.post('/enrollments/register', data={
            'student_id': 'HV001',
            'class_id': cl['id'],
            'enroll_date': '2026-10-30'
        }, follow_redirects=True)
        self.assertIn("đã ghi danh vào lớp".encode('utf-8'), res.data)

        # 4. Enroll student 2
        res = self.post('/enrollments/register', data={
            'student_id': 'HV002',
            'class_id': cl['id'],
            'enroll_date': '2026-10-30'
        }, follow_redirects=True)
        self.assertIn("Đã ghi danh".encode('utf-8'), res.data)

        # 5. Over capacity check (max is 2)
        res = self.post('/enrollments/register', data={
            'student_id': 'HV003',
            'class_id': cl['id'],
            'enroll_date': '2026-10-30'
        }, follow_redirects=True)
        self.assertIn("Lớp đã đủ sĩ số".encode('utf-8'), res.data)
        print("-> Class & Enrollment: PASSED")

    def test_06_payments_and_reports(self):
        print("Testing Payments and Reports...")
        self.login("admin", "admin123")

        # 1. View payments list
        res = self.client.get('/payments')
        self.assertEqual(res.status_code, 200)
        self.assertIn("QUẢN LÝ HỌC PHÍ".encode('utf-8'), res.data)

        # 2. Record new payment
        res = self.post('/payments/record', data={
            'student_id': 'HV002',
            'class_id': 'LH001',
            'amount': '1500000',
            'paid_amount': '1500000',
            'status': 'Đã thanh toán',
            'payment_date': '2026-10-30',
            'payment_method': 'Chuyển khoản QR',
            'note': 'Test payment deposit'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        # 3. View Reports
        res = self.client.get('/reports')
        self.assertEqual(res.status_code, 200)
        self.assertIn("BÁO CÁO VÀ THỐNG KÊ".encode('utf-8'), res.data)
        self.assertIn("BIỂU ĐỒ THU HỌC PHÍ THEO THÁNG".encode('utf-8'), res.data)
        print("-> Payments & Reports: PASSED")

    def test_attendance_scopes_coach_and_admin_to_their_roles(self):
        cl = self.set_up_grouped_class()
        placements = [row for row in self.db.data["enrollments"] if row["class_id"] == cl["id"]]
        placements[0]["group_code"] = "small"
        placements[1]["group_code"] = "large"
        own, other = (row["student_id"] for row in placements[:2])
        day = date.today().isoformat()
        path = f"/attendance?class_id={cl['id']}&date={day}"
        self.assertEqual(self.client.get(path).status_code, 302)
        self.login("coach_nam", "coach123")
        html = self.client.get(path).get_data(as_text=True)
        self.assertIn(f'name="status-{own}"', html)
        self.assertNotIn(f'name="status-{other}"', html)
        self.assertEqual(self.client.get(f"/attendance?class_id=LH003&date={day}").status_code, 403)
        self.assertEqual(self.client.get(f"/attendance?class_id=LH001&date={date.today() + timedelta(days=1)}").status_code, 400)
        self.assertEqual(self.post(path, {f"status-{own}": "Có mặt", f"status-{other}": "Có mặt"}).status_code, 403)
        self.assertFalse(any(row["date"] == day for row in self.db.data["attendances"]))

        self.post(path, {f"status-{own}": "Có mặt"})
        self.post(path, {f"status-{own}": "Có mặt"})
        self.post(path, {f"status-{own}": "Vắng có phép", f"previous-{own}": "Có mặt"})
        response = self.post(path, {f"status-{own}": "Vắng không phép", f"previous-{own}": "Có mặt"}, follow_redirects=True)
        self.assertIn("Buổi học vừa được cập nhật", response.get_data(as_text=True))
        saved = [row for row in self.db.data["attendances"] if row["date"] == day]
        self.assertEqual([(row["student_id"], row["status"], row["group_code"]) for row in saved],
                         [(own, "Vắng có phép", "small")])

        self.db.transfer_group(placements[0]["id"], "large")
        self.logout()
        self.login("admin", "admin123")
        html = self.client.get(path).get_data(as_text=True)
        self.assertIn("Vắng có phép", html)
        self.assertIn("Các buổi đã điểm danh", html)
        self.assertIn("Nhóm Nhỏ", html)
        self.assertNotIn("Lưu điểm danh", html)
        self.assertEqual(self.post(path, {f"status-{own}": "Có mặt"}).status_code, 403)
        self.assertEqual(self.client.get("/enrollments").location, "/classes")

    def test_form_token_required_for_mutation(self):
        self.login("admin", "admin123")
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(self.client.post("/students/HV001/delete").status_code, 400)
        self.assertIsNotNone(self.db.get_student_by_id("HV001"))

    def test_new_class_assigns_selected_coaches_to_groups(self):
        self.login("admin", "admin123")
        data = {"name": "Lớp kiểm thử", "program_type": "Phong trào", "max_students": "15",
                "tuition_fee": "800000", "coach_id": "HLV001", "coach_id_2": "HLV002"}
        for third_coach, expected in [("", {"small": "HLV001", "large": "HLV002"}),
                                      ("HLV003", {"small": "HLV001", "medium": "HLV002", "large": "HLV003"})]:
            response = self.post("/classes/new", {**data, "coach_id_3": third_coach})
            self.assertEqual(response.status_code, 302)
            class_id = response.location.rsplit("/", 1)[-1]
            groups = self.db.get_groups(class_id)
            self.assertEqual({code: group["coach_ids"] for code, group in groups.items()},
                             {code: [coach] for code, coach in expected.items()})
        duplicate = self.post("/classes/new", {**data, "coach_id_3": "HLV002"})
        self.assertIn("Mỗi HLV chỉ được chọn một lần.", duplicate.get_data(as_text=True))
        self.assertEqual(len([cl for cl in self.db.get_all_classes() if cl["name"] == data["name"]]), 2)

    def test_group_assignment_restricts_coaches_to_the_class(self):
        self.set_up_grouped_class()
        self.login("admin", "admin123")
        path = "/classes/LH001/groups"
        html = self.client.get(path).get_data(as_text=True)
        self.assertIn('name="coach_ids" value="HLV002"', html)
        self.assertNotIn('name="coach_ids" value="HLV003"', html)

        response = self.post(path, {"group_code": "large", "coach_ids": ["HLV002", "HLV003"]}, follow_redirects=True)
        self.assertIn("Chỉ được phân công HLV phụ trách lớp này.", response.get_data(as_text=True))
        self.assertEqual(self.db.get_groups("LH001")["large"]["coach_ids"], ["HLV002"])

        cl = self.db.get_class_by_id("LH001")
        fields = {"name": cl["name"], "max_students": cl["max_students"], "tuition_fee": cl["tuition_fee"]}
        edit_path = "/classes/LH001/edit"
        response = self.post(edit_path, {**fields, "class_coach_ids": ["HLV001"]})
        self.assertIn("Hãy đổi phân công nhóm", response.get_data(as_text=True))
        response = self.post(edit_path, {**fields, "class_coach_ids": ["HLV001", "HLV002", "HLV003"]})
        self.assertEqual(response.status_code, 302)
        self.assertIn('name="coach_ids" value="HLV003"', self.client.get(path).get_data(as_text=True))
        self.post(path, {"group_code": "large", "coach_ids": ["HLV002", "HLV003"]})
        self.assertCountEqual(self.db.get_groups("LH001")["large"]["coach_ids"], ["HLV002", "HLV003"])
        detail = self.client.get("/classes/LH001").get_data(as_text=True)
        for value in ("Nhóm Lớn", ", ".join(self.db.get_groups("LH001")["large"]["coach_names"])):
            self.assertIn(value, detail)

    def test_coach_cannot_access_other_class_or_admin_pages(self):
        self.login("coach_nam", "coach123")
        for path in ("/classes/LH003", "/coaches", "/enrollments", "/students/HV001"):
            self.assertEqual(self.client.get(path).status_code, 403)

    def test_coach_today_uses_only_assigned_roster_and_the_current_month(self):
        cls = self.set_up_grouped_class()
        today = date(2026, 12, 14)
        cls["schedule"] = "Chiều T2–T4"
        own, other, *_ = [row for row in self.db.data["enrollments"] if row["class_id"] == "LH001"]
        own.update(group_code="small")
        other.update(group_code="large")
        self.db.data["attendances"] = [
            {"class_id": "LH001", "student_id": own["student_id"], "date": today.isoformat(), "group_code": "small", "status": "Có mặt"},
            {"class_id": "LH001", "student_id": other["student_id"], "date": today.isoformat(), "group_code": "large", "status": "Vắng có phép"},
        ]
        self.db.data["payments"] = [
            {"class_id": "LH001", "student_id": own["student_id"], "billing_month": "2026-11-01", "amount": 500000, "paid_amount": 500000},
            {"class_id": "LH001", "student_id": other["student_id"], "billing_month": "2026-12-01", "amount": 500000, "paid_amount": 0},
        ]
        scheduled, assigned = self.db.get_coach_overview("HLV001", today)
        row = next(row for row in scheduled if row["id"] == "LH001")
        self.assertEqual((row["groups"], row["marked"], row["roster_count"], row["unpaid"]),
                         (["Nhỏ"], 1, 1, 1))
        self.assertEqual(row["paid"], 0)
        self.db.data["payments"][0]["billing_month"] = "2026-12-01"
        _, updated = self.db.get_coach_overview("HLV001", today)
        updated_row = next(row for row in updated if row["id"] == "LH001")
        self.assertEqual((updated_row["paid"], updated_row["unpaid"]), (1, 0))
        self.assertNotIn("LH003", [row["id"] for row in assigned])
        self.assertNotIn("LH001", [row["id"] for row in self.db.get_coach_overview("HLV001", today + timedelta(days=1))[0]])
        html = self.login("coach_nam", "coach123").get_data(as_text=True)
        self.assertIn("Lớp dạy hôm nay", html)
        self.assertIn("logout-confirmation", html)
        self.assertEqual(html.count('action="/logout"'), 1)

    def test_coach_roster_is_filtered_by_training_group(self):
        cl = self.set_up_grouped_class()
        enrollments = [row for row in self.db.data["enrollments"] if row["class_id"] == "LH001"]
        enrollments[0]["group_code"] = "small"
        enrollments[1]["group_code"] = "large"
        small = self.db.get_student_by_id(enrollments[0]["student_id"])
        large = self.db.get_student_by_id(enrollments[1]["student_id"])
        self.login("coach_nam", "coach123")
        class_list = self.client.get("/classes?q=LH001").get_data(as_text=True)
        total_and_capacity = f'{len(enrollments)} / {cl["max_students"]}'
        self.assertIn(total_and_capacity, class_list)
        self.assertIn("Học viên phụ trách (1)", class_list)
        roster = self.client.get("/classes/LH001")
        self.assertEqual(roster.status_code, 200)
        self.assertIn(total_and_capacity.encode(), roster.data)
        self.assertIn("1 Học viên".encode(), roster.data)
        self.assertIn(small["name"].encode(), roster.data)
        self.assertNotIn(large["name"].encode(), roster.data)

    def test_billing_month_is_independent_of_receipt_date(self):
        self.login("admin", "admin123")
        form = {"student_id": "HV002", "class_id": "LH001", "amount": "800000", "paid_amount": "0"}
        for month in ("2099-01", "2099-02"):
            response = self.post("/payments/record", {**form, "billing_month": month})
            self.assertEqual(response.status_code, 302)
        january = self.db.get_all_payments(billing_month="2099-01-01")[0]
        self.post(f"/payments/{january['id']}/update", {"paid_amount": "300000", "payment_date": "2099-02-01"})
        self.assertEqual(self.db.get_all_payments(billing_month="2099-01-01")[0]["paid_amount"], 300000)
        self.assertEqual(self.db.get_all_payments(billing_month="2099-02-01")[0]["paid_amount"], 0)

    def test_class_roster_month_picker_keeps_billing_month(self):
        self.login("admin", "admin123")
        page = self.client.get("/classes/LH001?month=2026-01").get_data(as_text=True)
        self.assertIn('href="/classes/LH001?month=2025-12"', page)
        self.assertIn('href="/classes/LH001?month=2026-02"', page)
        self.assertIn('name="billing_month" value="2026-01"', page)
        selected = self.client.get("/classes/LH001?month_number=12&year=2026")
        self.assertEqual(selected.status_code, 302)
        self.assertEqual(selected.location, "/classes/LH001?month=2026-12")
        self.assertEqual(self.client.get("/classes/LH001?month_number=13&year=2026").status_code, 400)

    def test_roster_student_edit_dialog(self):
        self.login("coach_nam", "coach123")
        coach_id = self.db.get_user_by_username("coach_nam")["coach_id"]
        student_id = next(e["student_id"] for e in self.db.data["enrollments"]
                          if e["class_id"] == "LH001" and self.db.coach_can_edit_student(coach_id, e["student_id"]))
        original = self.db.get_student_by_id(student_id)
        url = f"/students/{student_id}/edit?class_id=LH001&month=2026-12"
        roster = self.client.get("/classes/LH001?month=2026-12").get_data(as_text=True)
        self.assertIn("data-student-dialog", roster)
        dialog = self.client.get(url + "&dialog=1").get_data(as_text=True)
        self.assertIn('class="student-dialog__form"', dialog)
        self.assertNotIn('name="status"', dialog)

        data = {"name": "Học viên đã cập nhật", "gender": "Male", "phone": original["phone"]}
        invalid = self.post(url + "&dialog=1", {**data, "phone": ""})
        self.assertEqual(invalid.status_code, 422)
        self.assertIn(data["name"], invalid.get_data(as_text=True))
        self.assertEqual(self.db.get_student_by_id(student_id)["name"], original["name"])
        self.assertEqual(self.post(url + "&dialog=1", data).status_code, 204)
        self.assertEqual(self.db.get_student_by_id(student_id)["name"], data["name"])
        self.assertEqual(self.post(url, data).location, "/classes/LH001?month=2026-12")

    def test_admin_and_assigned_coach_can_record_full_tuition_and_receipt_date(self):
        cl = self.set_up_grouped_class()
        assigned, unassigned, *_ = [row for row in self.db.data["enrollments"] if row["class_id"] == "LH001"]
        assigned["group_code"], unassigned["group_code"] = "small", "large"
        self.login("coach_nam", "coach123")

        def payment_path(enrollment):
            return f"/payments/enrollments/{enrollment['id']}/paid"

        receipt_date = date.today() - timedelta(days=1)
        month = "2099-01"
        payload = {"billing_month": month, "payment_date": receipt_date.isoformat()}
        self.assertEqual(self.post(payment_path(unassigned), payload).status_code, 403)
        self.assertEqual(self.post(payment_path(assigned), {**payload, "payment_date": ""}).status_code, 302)
        self.assertEqual(self.db.get_all_payments(billing_month=month + "-01"), [])
        self.assertEqual(self.post(payment_path(assigned), payload).status_code, 302)
        paid = self.db.get_all_payments(billing_month=month + "-01")[0]
        self.assertEqual(paid["payment_date"], receipt_date.isoformat())
        self.assertEqual(paid["paid_amount"], cl["tuition_fee"])
        self.assertEqual(paid["status"], "Đã thanh toán")

        self.assertEqual(self.post(payment_path(assigned), payload).status_code, 302)
        self.assertEqual(len(self.db.get_all_payments(billing_month=month + "-01")), 1)
        roster = self.client.get("/classes/LH001?month=" + month).get_data(as_text=True)
        self.assertIn("Đã đóng", roster)
        self.assertIn(receipt_date.strftime("%d/%m/%Y"), roster)
        self.assertEqual(self.client.get("/payments").status_code, 403)

        self.logout()
        self.login("admin", "admin123")
        self.assertEqual(self.post(payment_path(unassigned), payload).status_code, 302)
        self.assertEqual(len(self.db.get_all_payments(billing_month=month + "-01")), 2)

    def test_coach_can_register_edit_transfer_and_withdraw_in_assigned_groups(self):
        self.set_up_grouped_class()
        self.db.save_group("LH001", "medium", ["HLV001"])
        self.login("coach_nam", "coach123")
        roster = self.client.get("/classes/LH001")
        self.assertIn("Thêm học viên".encode(), roster.data)
        page = self.client.get("/classes/LH001/register-student")
        self.assertEqual(page.status_code, 200)
        self.assertNotIn(b'value="large"', page.data)
        form = {"mode": "new", "name": "Coach Test Student", "gender": "Other", "phone": "0000000010"}
        self.assertEqual(self.post("/classes/LH001/register-student", {**form, "group_code": "large"}).status_code, 403)
        self.assertEqual(self.post("/classes/LH001/register-student", {**form, "group_code": "small"}).status_code, 302)
        student = self.db.get_all_students(query="Coach Test Student")[0]
        enrollment = next(e for e in self.db.data["enrollments"] if e["student_id"] == student["id"])
        self.assertEqual(enrollment["group_code"], "small")
        self.assertFalse(any(p["student_id"] == student["id"] for p in self.db.data["payments"]))
        edit_path = f"/students/{student['id']}/edit?class_id=LH001"
        self.assertEqual(self.post(edit_path, {
            "name": "Coach Updated Student", "gender": "Other", "phone": "0000000011", "status": "Graduated",
        }).status_code, 302)
        saved = self.db.get_student_by_id(student["id"])
        self.assertEqual((saved["name"], saved["status"]), ("Coach Updated Student", student["status"]))
        transfer_path = f"/enrollments/{enrollment['id']}/transfer"
        self.assertEqual(self.post(transfer_path, {"group_code": "large"}).status_code, 403)
        self.assertEqual(self.post(transfer_path, {"group_code": "medium"}).status_code, 302)
        self.assertEqual(enrollment["group_code"], "medium")
        self.assertEqual(self.post(f"/enrollments/{enrollment['id']}/cancel").status_code, 302)
        self.assertEqual(enrollment["status"], "Đã hủy")
        self.assertIsNotNone(self.db.get_student_by_id(student["id"]))
        self.assertEqual(self.client.get(edit_path).status_code, 403)
        self.assertEqual(self.post("/classes/LH001/register-student", {
            "mode": "existing", "student_id": student["id"], "group_code": "small",
        }).status_code, 302)

    def test_coach_cannot_edit_shared_profile_or_withdraw_unassigned_student(self):
        placements = [e for e in self.db.data["enrollments"] if e["class_id"] == "LH001"]
        student_id = placements[0]["student_id"]
        self.db.data["enrollments"].append({
            "id": "DK999", "student_id": student_id, "class_id": "LH003",
            "enroll_date": "2026-12-01", "status": "Đang học",
        })
        self.login("coach_nam", "coach123")
        self.assertEqual(self.client.get(f"/students/{student_id}/edit").status_code, 403)
        self.assertEqual(self.post("/enrollments/DK999/cancel?class_id=LH001").status_code, 403)
        self.assertEqual(self.post(f"/students/{student_id}/delete").status_code, 403)
        invoices = list(self.db.get_all_payments())
        self.assertEqual(self.post(f"/enrollments/{placements[0]['id']}/cancel").status_code, 302)
        self.assertEqual(self.db.get_all_payments(), invoices)

    def test_payment_amount_determines_status(self):
        self.login("admin", "admin123")
        fee = self.db.get_class_by_id("LH001")["tuition_fee"]
        form = {"student_id": "HV002", "class_id": "LH001", "amount": "100",
                "paid_amount": str(fee + 1), "status": "Paid"}
        count = len(self.db.get_all_payments())
        self.assertIn("Số tiền đã đóng phải từ 0".encode(), self.post("/payments/record", form).data)
        self.assertEqual(len(self.db.get_all_payments()), count)
        form["paid_amount"] = str(fee - 50)
        self.assertEqual(self.post("/payments/record", form).status_code, 302)
        invoice = next(p for p in self.db.get_all_payments() if p["student_id"] == "HV002" and p["class_id"] == "LH001")
        self.assertEqual(invoice["remaining"], 50)
        self.assertEqual(invoice["status"], "Thanh toán một phần")
        self.assertIsNone(invoice["payment_date"])
        self.assertIsNone(invoice["payment_method"])
        self.assertIn("đã có khoản học phí".encode(), self.post("/payments/record", form).data)
        response = self.post(f"/payments/{invoice['id']}/update", {
            "paid_amount": str(fee), "status": "Unpaid", "payment_method": "Tiền mặt", "note": "Balance received",
        })
        self.assertEqual(response.status_code, 302)
        saved = next(p for p in DataManager(self.db.data_file).get_all_payments() if p["id"] == invoice["id"])
        self.assertEqual(saved["status"], "Đã thanh toán")
        self.assertEqual(saved["remaining"], 0)
        self.assertEqual(saved["note"], "Balance received")
        self.assertIsNone(saved["payment_date"])

    def test_payment_dashboard_totals_match_the_filtered_rows(self):
        self.login("admin", "admin123")
        self.db.data["payments"] = []
        month = "2026-12"
        self.db.record_payment("HV001", "LH001", 500000, 500000, None, "2026-12-01", billing_month=month + "-01")
        self.db.record_payment("HV002", "LH001", 800000, 0, None, billing_month=month + "-01")
        page = self.client.get(f"/payments?month={month}&status=Đã thanh toán").get_data(as_text=True)
        self.assertIn("1 khoản học phí", page)
        self.assertIn("500.000 đ", page)
        self.assertNotIn("1.300.000 đ", page)
        self.assertNotIn("800.000 đ", page)

    def test_profile_syncs_and_legacy_password_is_migrated(self):
        user = self.db.get_user_by_username("coach_nam")
        user.pop("password_hash")
        user["password"] = "coach123"
        self.db._save_data()
        self.assertEqual(self.login("coach_nam", "coach123").status_code, 200)
        self.assertNotIn("password", user)
        self.assertIn("password_hash", user)
        response = self.post("/profile", {
            "full_name": "Updated Coach", "email": "coach@example.com", "phone": "5550100", "bio": "",
        })
        self.assertEqual(response.status_code, 302)
        coach = DataManager(self.db.data_file).get_coach_by_id("HLV001")
        self.assertEqual(coach["name"], "Updated Coach")
        self.assertEqual(coach["bio"], "")

    def test_invalid_class_capacity_does_not_change_roster(self):
        self.login("admin", "admin123")
        response = self.post("/classes/LH001/edit", {
            "name": "Updated", "schedule": "Saturday", "max_students": "2", "tuition_fee": "100",
        })
        self.assertIn("Sĩ số tối đa không được ít hơn".encode(), response.data)
        self.assertEqual(self.db.get_class_by_id("LH001")["current_students"], 3)

    def test_cancellation_frees_seat_and_reuses_existing_invoice(self):
        self.login("admin", "admin123")
        original = self.db.get_class_by_id("LH001")
        student = next(s for s in original["students"] if s["id"] == "HV001")
        invoices = self.db.get_all_payments()
        same_class_invoice = next(p for p in invoices if p["student_id"] == "HV001" and p["class_id"] == "LH001")
        payment_ids = {p["id"] for p in invoices}
        response = self.post(f"/enrollments/{student['enrollment_id']}/cancel")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.db.get_class_by_id("LH001")["current_students"], original["current_students"] - 1)
        response = self.post("/enrollments/register", {
            "student_id": "HV001", "class_id": "LH001", "auto_payment": "yes",
            "enroll_date": same_class_invoice["billing_month"],
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.db.get_class_by_id("LH001")["current_students"], original["current_students"])
        self.assertEqual({p["id"] for p in self.db.get_all_payments()}, payment_ids)

    def test_corrupt_data_is_preserved(self):
        corrupt = b'{"students":'
        self.db.data_file.write_bytes(corrupt)
        with self.assertRaises(JSONDecodeError):
            DataManager(self.db.data_file).get_all_students()
        self.assertEqual(self.db.data_file.read_bytes(), corrupt)

if __name__ == '__main__':
    unittest.main()
