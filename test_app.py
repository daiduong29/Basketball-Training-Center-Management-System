import unittest
from datetime import date, timedelta
from json import JSONDecodeError
from pathlib import Path
from tempfile import TemporaryDirectory
from zone_center import create_app
from data_manager import DataManager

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
            'schedule': 'Sat - Sun (15:00 - 16:30)',
            'location': 'Zone VIP Court',
            'description': 'Small camp with 2 trainees'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        cl = next(c for c in self.db.get_all_classes() if c['name'] == 'Small Group Test Camp')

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

    def test_attendance_is_out_of_scope(self):
        self.login("coach_nam", "coach123")
        self.assertEqual(self.client.get("/attendance").status_code, 404)
        self.assertNotIn("Điểm danh".encode(), self.client.get("/classes/LH001").data)

    def test_form_token_required_for_mutation(self):
        self.login("admin", "admin123")
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(self.client.post("/students/HV001/delete").status_code, 400)
        self.assertIsNotNone(self.db.get_student_by_id("HV001"))

    def test_coach_cannot_access_other_class_or_admin_pages(self):
        self.login("coach_nam", "coach123")
        for path in ("/classes/LH003", "/coaches", "/enrollments", "/students/HV001"):
            self.assertEqual(self.client.get(path).status_code, 403)

    def test_coach_roster_is_filtered_by_training_group(self):
        cl = next(row for row in self.db.data["classes"] if row["id"] == "LH001")
        cl["program_type"] = "Phong trào"
        self.db.save_group("LH001", "small", ["HLV001"])
        self.db.save_group("LH001", "large", ["HLV002"])
        enrollments = [row for row in self.db.data["enrollments"] if row["class_id"] == "LH001"]
        enrollments[0]["group_code"] = "small"
        enrollments[1]["group_code"] = "large"
        small = self.db.get_student_by_id(enrollments[0]["student_id"])
        large = self.db.get_student_by_id(enrollments[1]["student_id"])
        self.login("coach_nam", "coach123")
        roster = self.client.get("/classes/LH001")
        self.assertEqual(roster.status_code, 200)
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

    def test_admin_and_assigned_coach_can_record_full_tuition_and_receipt_date(self):
        cl = next(row for row in self.db.data["classes"] if row["id"] == "LH001")
        cl["program_type"] = "Phong trào"
        self.db.save_group("LH001", "small", ["HLV001"])
        self.db.save_group("LH001", "large", ["HLV002"])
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
        cl = next(row for row in self.db.data["classes"] if row["id"] == "LH001")
        cl["program_type"] = "Phong trào"
        self.db.save_group("LH001", "small", ["HLV001"])
        self.db.save_group("LH001", "medium", ["HLV001"])
        self.db.save_group("LH001", "large", ["HLV002"])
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
        form = {"student_id": "HV002", "class_id": "LH001", "amount": "100",
                "paid_amount": "101", "status": "Paid"}
        count = len(self.db.get_all_payments())
        self.assertIn("Số tiền đã đóng phải từ 0".encode(), self.post("/payments/record", form).data)
        self.assertEqual(len(self.db.get_all_payments()), count)
        form["paid_amount"] = "50"
        self.assertEqual(self.post("/payments/record", form).status_code, 302)
        invoice = next(p for p in self.db.get_all_payments() if p["student_id"] == "HV002" and p["class_id"] == "LH001")
        self.assertEqual(invoice["remaining"], 50)
        self.assertEqual(invoice["status"], "Thanh toán một phần")
        self.assertIn("đã có khoản học phí".encode(), self.post("/payments/record", form).data)
        response = self.post(f"/payments/{invoice['id']}/update", {
            "paid_amount": "100", "status": "Unpaid", "payment_method": "Tiền mặt", "note": "Balance received",
        })
        self.assertEqual(response.status_code, 302)
        saved = next(p for p in DataManager(self.db.data_file).get_all_payments() if p["id"] == invoice["id"])
        self.assertEqual(saved["status"], "Đã thanh toán")
        self.assertEqual(saved["remaining"], 0)
        self.assertEqual(saved["note"], "Balance received")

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
