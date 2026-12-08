import unittest
from json import JSONDecodeError
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from app import app
from data_manager import DataManager

class ZoneSportCenterTestCase(unittest.TestCase):
    def setUp(self):
        config = patch.dict(app.config, TESTING=True)
        config.start()
        self.addCleanup(config.stop)
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.db = DataManager(Path(temporary.name) / "database.json")
        patcher = patch("app.db", self.db)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = app.test_client()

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
        self.assertIn("Invalid username or password".encode('utf-8'), res.data)

        # Successful Admin login
        res = self.login("admin", "admin123")
        self.assertEqual(res.status_code, 200)
        self.assertIn("ZONE SPORT CENTER".encode('utf-8'), res.data)
        self.assertIn("ADMIN".encode('utf-8'), res.data)

        # Logout
        res = self.logout()
        self.assertIn("signed out successfully".encode('utf-8'), res.data)

        # Successful Coach login
        res = self.login("coach_nam", "coach123")
        self.assertEqual(res.status_code, 200)
        self.assertIn("COACH".encode('utf-8'), res.data)
        print("-> Login & Logout: PASSED")

    def test_02_dashboard(self):
        print("Testing Dashboard...")
        self.login("admin", "admin123")
        res = self.client.get('/dashboard')
        self.assertEqual(res.status_code, 200)
        self.assertIn("TOTAL STUDENTS".encode('utf-8'), res.data)
        self.assertIn("TOTAL COACHES".encode('utf-8'), res.data)
        self.assertIn("TRAINING CLASSES".encode('utf-8'), res.data)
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
        self.assertIn("STUDENT PROFILE".encode('utf-8'), res.data)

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
        self.assertIn("enrolled".encode('utf-8'), res.data)

        # 3. Duplicate enroll check
        res = self.post('/enrollments/register', data={
            'student_id': 'HV001',
            'class_id': cl['id'],
            'enroll_date': '2026-10-30'
        }, follow_redirects=True)
        self.assertIn("already enrolled".encode('utf-8'), res.data)

        # 4. Enroll student 2
        res = self.post('/enrollments/register', data={
            'student_id': 'HV002',
            'class_id': cl['id'],
            'enroll_date': '2026-10-30'
        }, follow_redirects=True)
        self.assertIn("enrolled".encode('utf-8'), res.data)

        # 5. Over capacity check (max is 2)
        res = self.post('/enrollments/register', data={
            'student_id': 'HV003',
            'class_id': cl['id'],
            'enroll_date': '2026-10-30'
        }, follow_redirects=True)
        self.assertIn("maximum capacity".encode('utf-8'), res.data)
        print("-> Class & Enrollment: PASSED")

    def test_06_payments_and_reports(self):
        print("Testing Payments and Reports...")
        self.login("admin", "admin123")

        # 1. View payments list
        res = self.client.get('/payments')
        self.assertEqual(res.status_code, 200)
        self.assertIn("TUITION & REVENUE MANAGEMENT".encode('utf-8'), res.data)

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
        self.assertIn("REPORTS & ANALYTICS".encode('utf-8'), res.data)
        self.assertIn("MONTHLY REVENUE TREND".encode('utf-8'), res.data)
        print("-> Payments & Reports: PASSED")

    def test_07_attendance(self):
        print("Testing Attendance...")
        self.login("coach_nam", "coach123")

        # Coach accesses attendance
        res = self.client.get('/attendance')
        self.assertEqual(res.status_code, 200)
        self.assertIn("ATTENDANCE".encode('utf-8'), res.data)

        # Post attendance
        res = self.post('/attendance', data={
            'class_id': 'LH001',
            'date': '2026-10-30',
            'status_HV001': 'Present',
            'status_HV003': 'Present',
            'status_HV005': 'Excused'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn("saved successfully".encode('utf-8'), res.data)
        print("-> Attendance: PASSED")

    def test_form_token_required_for_mutation(self):
        self.login("admin", "admin123")
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(self.client.post("/students/HV001/delete").status_code, 400)
        self.assertIsNotNone(self.db.get_student_by_id("HV001"))

    def test_coach_cannot_access_another_class_attendance(self):
        self.login("coach_nam", "coach123")
        self.assertEqual(self.client.get("/classes/LH003").status_code, 403)
        self.assertEqual(self.client.get("/attendance?class_id=LH003").status_code, 403)
        response = self.post("/attendance", {"class_id": "LH003", "date": "2026-10-21"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get("/coaches").status_code, 302)
        self.assertEqual(self.client.get("/enrollments").status_code, 302)
        self.assertNotIn(b"TUITION PAYMENT HISTORY", self.client.get("/students/HV001").data)

    def test_payment_amount_determines_status(self):
        self.login("admin", "admin123")
        form = {"student_id": "HV002", "class_id": "LH001", "amount": "100",
                "paid_amount": "101", "status": "Paid"}
        count = len(self.db.get_all_payments())
        self.assertIn(b"between zero", self.post("/payments/record", form).data)
        self.assertEqual(len(self.db.get_all_payments()), count)
        form["paid_amount"] = "50"
        self.assertEqual(self.post("/payments/record", form).status_code, 302)
        invoice = next(p for p in self.db.get_all_payments() if p["student_id"] == "HV002" and p["class_id"] == "LH001")
        self.assertEqual(invoice["remaining"], 50)
        self.assertEqual(invoice["status"], "Chưa thanh toán")
        self.assertIn(b"already exists", self.post("/payments/record", form).data)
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
        self.assertIn(b"Capacity must fit the current roster", response.data)
        self.assertEqual(self.db.get_class_by_id("LH001")["current_students"], 3)

    def test_cancellation_frees_seat_and_reuses_existing_invoice(self):
        self.login("admin", "admin123")
        original = self.db.get_class_by_id("LH001")
        student = next(s for s in original["students"] if s["id"] == "HV001")
        payment_ids = {p["id"] for p in self.db.get_all_payments()}
        response = self.post(f"/enrollments/{student['enrollment_id']}/cancel")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.db.get_class_by_id("LH001")["current_students"], original["current_students"] - 1)
        response = self.post("/enrollments/register", {
            "student_id": "HV001", "class_id": "LH001", "auto_payment": "yes",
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
