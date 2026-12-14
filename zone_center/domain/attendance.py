from uuid import uuid4


ATTENDANCE_STATUSES = ("Có mặt", "Vắng có phép", "Vắng không phép")


class AttendanceOperations:
    def attendance_dates(self, cl, coach_id=None):
        return sorted({row["date"] for row in self.data.get("attendances", [])
                       if row["class_id"] == cl["id"] and self._attendance_visible(cl, row, coach_id)}, reverse=True)

    def _attendance_visible(self, cl, row, coach_id):
        return coach_id is None or self.coach_can_manage_placement(coach_id, cl, row.get("group_code"))

    def attendance_roster(self, cl, day, coach_id=None):
        class_id = cl["id"]
        saved = {row["student_id"]: row for row in self.data.get("attendances", [])
                 if row["class_id"] == class_id and row["date"] == day}
        roster = {row["student_id"]: row for row in self._active_class_enrollments(class_id)
                  if not row.get("enroll_date") or row["enroll_date"] <= day}
        # A saved record keeps its group and remains visible after the student leaves the class.
        roster.update(saved)
        students = {row["id"]: row["name"] for row in self.data["students"]}
        groups = self.get_groups(class_id)
        rows = []
        for student_id, row in roster.items():
            if student_id in students and self._attendance_visible(cl, row, coach_id):
                group_code = row.get("group_code")
                rows.append({"student_id": student_id, "name": students[student_id], "group_code": group_code,
                             "group_name": groups.get(group_code, {}).get("name", ""),
                             "status": saved.get(student_id, {}).get("status", "")})
        return sorted(rows, key=lambda row: (row["name"].casefold(), row["student_id"]))

    def save_attendance(self, cl, day, coach_id, selections):
        roster = {row["student_id"]: row for row in self.attendance_roster(cl, day, coach_id)}
        if not coach_id or not selections.keys() <= roster.keys():
            raise PermissionError("Chỉ được điểm danh học viên thuộc nhóm bạn phụ trách.")

        changes = {}
        for student_id, (status, previous) in selections.items():
            if status == previous:
                continue
            if status not in ATTENDANCE_STATUSES:
                raise ValueError("Chọn trạng thái điểm danh hợp lệ.")
            current = roster[student_id]["status"]
            if current == status:
                continue
            if current != previous:
                raise ValueError("Buổi học vừa được cập nhật. Kiểm tra lại điểm danh rồi lưu.")
            changes[student_id] = status

        if not changes:
            return 0

        class_id = cl["id"]
        records = self.data.setdefault("attendances", [])
        existing = {row["student_id"]: row for row in records if row["class_id"] == class_id and row["date"] == day}
        for student_id, status in changes.items():
            if student_id in existing:
                existing[student_id]["status"] = status
            else:
                records.append({"id": uuid4().hex, "class_id": class_id, "student_id": student_id,
                                "date": day, "status": status, "group_code": roster[student_id]["group_code"]})
        self._save_data()
        return len(changes)
