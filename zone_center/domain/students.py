import copy
from datetime import datetime


class StudentOperations:
    def _get_raw_student(self, student_id):
        for s in self.data.get("students", []):
            if s["id"] == student_id:
                return copy.deepcopy(s)
        return None

    def get_all_students(self, query=None):
        students = copy.deepcopy(self.data.get("students", []))
        for s in students:
            # Count enrolled classes
            enrolled = [e for e in self.data.get("enrollments", []) if e["student_id"] == s["id"] and e.get("status") != "Đã hủy"]
            s["enrolled_count"] = len(enrolled)

        if query:
            q = query.strip().lower()
            students = [
                s for s in students
                if q in s["name"].lower() or q in s["phone"].lower() or q in s["id"].lower()
            ]
        return sorted(students, key=lambda x: x["id"], reverse=True)

    def get_student_by_id(self, student_id):
        for s in self.data.get("students", []):
            if s["id"] == student_id:
                res = copy.deepcopy(s)
                # Get enrolled classes info
                enrolls = [e for e in self.data.get("enrollments", []) if e["student_id"] == student_id]
                classes_info = []
                for e in enrolls:
                    c = self._get_raw_class(e["class_id"])
                    if c:
                        c["enroll_date"] = e["enroll_date"]
                        c["enrollment_status"] = e.get("status", "Đang học")
                        c["enrollment_id"] = e["id"]
                        classes_info.append(c)
                res["classes"] = classes_info

                # Get payments
                payments = [dict(p) for p in self.data.get("payments", []) if p["student_id"] == student_id]
                for p in payments:
                    c = self._get_raw_class(p["class_id"])
                    p["class_name"] = c["name"] if c else "Không rõ lớp"
                    p["billing_month"] = self.payment_month(p)
                    p["status"] = self.payment_status(p["amount"], p["paid_amount"])
                res["payments"] = sorted(payments, key=lambda x: x.get("payment_date") or "1970-01-01", reverse=True)
                return res
        return None

    def generate_student_id(self):
        max_num = 0
        for s in self.data.get("students", []):
            try:
                num = int(s["id"].replace("HV", ""))
                if num > max_num:
                    max_num = num
            except Exception:
                pass
        return f"HV{max_num + 1:03d}"

    def add_student(self, name, gender, phone, note=""):
        student = self._append_student(name, gender, phone, note)
        self._save_data()
        return student

    def _append_student(self, name, gender, phone, note):
        student_id = self.generate_student_id()
        created_date = datetime.now().strftime("%Y-%m-%d")
        new_student = {
            "id": student_id,
            "name": name.strip(),
            "gender": gender,
            "phone": phone.strip(),
            "created_date": created_date,
            "status": "Đang học",
            "note": note.strip()
        }
        self.data["students"].append(new_student)
        return new_student

    def update_student(self, student_id, name, gender, phone, status, note=""):
        for s in self.data.get("students", []):
            if s["id"] == student_id:
                s["name"] = name.strip()
                s["gender"] = gender
                s["phone"] = phone.strip()
                s["status"] = status
                s["note"] = note.strip()
                self._save_data()
                return True
        return False

    def delete_student(self, student_id):
        self.data["students"] = [s for s in self.data.get("students", []) if s["id"] != student_id]
        # Also clean up or flag enrollments and payments
        self.data["enrollments"] = [e for e in self.data.get("enrollments", []) if e["student_id"] != student_id]
        self.data["payments"] = [p for p in self.data.get("payments", []) if p["student_id"] != student_id]
        self.data["attendances"] = [a for a in self.data.get("attendances", []) if a["student_id"] != student_id]
        self._save_data()
        return True
