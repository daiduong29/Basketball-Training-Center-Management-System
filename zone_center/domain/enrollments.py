import copy
from datetime import datetime


class EnrollmentOperations:
    def generate_enrollment_id(self):
        max_num = 0
        for e in self.data.get("enrollments", []):
            try:
                num = int(e["id"].replace("DK", ""))
                if num > max_num:
                    max_num = num
            except Exception:
                pass
        return f"DK{max_num + 1:03d}"

    def _enrollment_target(self, class_id, group_code):
        target_class = self.get_class_by_id(class_id)
        if not target_class:
            raise ValueError("Không tìm thấy lớp.")
        if target_class.get("program_type") == "Phong trào":
            if group_code not in self.get_groups(class_id):
                raise ValueError("Chọn một nhóm tập thuộc lớp này.")
        elif group_code:
            raise ValueError("Lớp này không chia nhóm tập.")
        if target_class["current_students"] >= target_class["max_students"]:
            raise ValueError(f"Lớp đã đủ sĩ số ({target_class['max_students']} học viên).")
        return target_class

    def enroll_student(self, student_id, class_id, enroll_date=None, auto_create_payment=True, group_code=None):
        try:
            target_class = self._enrollment_target(class_id, group_code)
        except ValueError as error:
            return False, str(error)

        student = self._get_raw_student(student_id)
        if not student:
            return False, "Không tìm thấy học viên."

        # Check duplicate
        for e in self.data.get("enrollments", []):
            if e["student_id"] == student_id and e["class_id"] == class_id and e.get("status") != "Đã hủy":
                return False, f"Học viên {student['name']} đã ghi danh vào lớp {target_class['name']}."

        self._save_enrollment(student_id, target_class, group_code, enroll_date, auto_create_payment)
        return True, "Đã ghi danh học viên vào lớp."

    def register_new_student(self, class_id, group_code, name, gender, phone, note=""):
        target_class = self._enrollment_target(class_id, group_code)
        student = self._append_student(name, gender, phone, note)
        self._save_enrollment(student["id"], target_class, group_code, None, False)
        return student

    def _save_enrollment(self, student_id, target_class, group_code, enroll_date, auto_create_payment):
        class_id = target_class["id"]
        enroll_date = enroll_date or datetime.now().strftime("%Y-%m-%d")
        enrollment_id = self.generate_enrollment_id()
        new_enrollment = {
            "id": enrollment_id,
            "student_id": student_id,
            "class_id": class_id,
            "group_code": group_code,
            "enroll_date": enroll_date,
            "status": "Đang học"
        }
        self.data["enrollments"].append(new_enrollment)

        # Automatically create fee payment record if not exists
        if auto_create_payment:
            billing_month = enroll_date[:7] + "-01"
            existing_pay = next((p for p in self.data.get("payments", []) if p["student_id"] == student_id
                                 and p["class_id"] == class_id and self.payment_month(p) == billing_month), None)
            if not existing_pay:
                self._add_payment(
                    student_id=student_id,
                    class_id=class_id,
                    amount=target_class["tuition_fee"],
                    paid_amount=0,
                    status=self.payment_status(target_class["tuition_fee"], 0),
                    payment_date=None,
                    payment_method=None,
                    note="Tạo tự động khi ghi danh",
                    billing_month=billing_month,
                )

        self._save_data()

    def active_enrollment(self, enrollment_id):
        return next((row for row in self.data["enrollments"]
                     if row["id"] == enrollment_id and row["status"] != "Đã hủy"), None)

    def coach_can_manage_placement(self, coach_id, cl, group_code):
        if cl is None or not coach_id:
            return False
        if (cl.get("program_type") == "Phong trào") != bool(group_code):
            return False
        return self.can_view_class(cl, coach_id, group_code)

    def coach_has_student_history(self, coach_id, student_id):
        classes = {cl["id"]: cl for cl in self.data["classes"]}
        return any(
            self.coach_can_manage_placement(coach_id, classes.get(row["class_id"]), row.get("group_code"))
            for row in self.data["enrollments"] if row["student_id"] == student_id
        )

    def coach_can_edit_student(self, coach_id, student_id):
        classes = {cl["id"]: cl for cl in self.data["classes"]}
        active = [row for row in self.data["enrollments"]
                  if row["student_id"] == student_id and row["status"] != "Đã hủy"]
        return bool(active) and all(
            self.coach_can_manage_placement(coach_id, classes.get(row["class_id"]), row.get("group_code"))
            for row in active
        )

    def transfer_group(self, enrollment_id, group_code):
        for enrollment in self.data["enrollments"]:
            if enrollment["id"] == enrollment_id and enrollment["status"] != "Đã hủy":
                if group_code not in self.get_groups(enrollment["class_id"]):
                    raise ValueError("Chọn nhóm trong cùng lớp.")
                enrollment["group_code"] = group_code
                self._save_data()
                return
        raise ValueError("Không tìm thấy lượt ghi danh đang hoạt động.")

    def cancel_enrollment(self, enrollment_id):
        for e in self.data.get("enrollments", []):
            if e["id"] == enrollment_id:
                e["status"] = "Đã hủy"
                self._save_data()
                return True, "Đã rút học viên khỏi lớp."
        return False, "Không tìm thấy bản ghi ghi danh."

    def get_all_enrollments(self, class_id=None, student_id=None, status=None):
        enrolls = copy.deepcopy(self.data.get("enrollments", []))
        result = []
        for e in enrolls:
            s = self.get_student_by_id(e["student_id"])
            c = self.get_class_by_id(e["class_id"])
            e["student_name"] = s["name"] if s else "Học viên không tồn tại"
            e["student_phone"] = s["phone"] if s else ""
            e["class_name"] = c["name"] if c else "Lớp không tồn tại"
            e["class_level"] = c["level"] if c else ""
            e["tuition_fee"] = c["tuition_fee"] if c else 0

            # Payment
            pay = next((p for p in self.data.get("payments", []) if p["student_id"] == e["student_id"] and p["class_id"] == e["class_id"]), None)
            e["payment_status"] = pay["status"] if pay else "Chưa có"

            if class_id and e["class_id"] != class_id:
                continue
            if student_id and e["student_id"] != student_id:
                continue
            if status and e.get("status") != status:
                continue
            result.append(e)

        return sorted(result, key=lambda x: x.get("enroll_date") or "", reverse=True)
