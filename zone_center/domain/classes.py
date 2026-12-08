import copy


GROUP_NAMES = {"small": "Nhỏ", "medium": "Trung", "large": "Lớn"}


class ClassOperations:
    def _get_raw_class(self, class_id):
        for c in self.data.get("classes", []):
            if c["id"] == class_id:
                return copy.deepcopy(c)
        return None

    def get_all_classes(self, level=None, status=None, coach_id=None, query=None):
        classes = copy.deepcopy(self.data.get("classes", []))
        for cl in classes:
            coach = self.get_coach_by_id(cl.get("coach_id"))
            cl["coach_name"] = coach["name"] if coach else "Chưa phân công"
            enrolled = [e for e in self.data.get("enrollments", []) if e["class_id"] == cl["id"] and e.get("status") != "Đã hủy"]
            cl["current_students"] = len(enrolled)
            cl["available_slots"] = max(0, cl.get("max_students", 0) - cl["current_students"])
            cl["fill_percentage"] = round((cl["current_students"] / cl.get("max_students", 1)) * 100) if cl.get("max_students") else 0

        if level:
            classes = [c for c in classes if c.get("level") == level]
        if status:
            classes = [c for c in classes if c.get("status") == status]
        if coach_id:
            classes = [c for c in classes if self.can_view_class(c, coach_id)]
        if query:
            q = query.strip().lower()
            classes = [c for c in classes if q in c["name"].lower() or q in c["id"].lower() or q in c["coach_name"].lower()]

        return classes

    def get_groups(self, class_id):
        assignments = self.data.get("training_group_coaches", [])
        result = {}
        for group in self.data.get("training_groups", []):
            if group["class_id"] != class_id:
                continue
            code = group["group_code"]
            coach_ids = [row["coach_id"] for row in assignments if row["class_id"] == class_id and row["group_code"] == code]
            result[code] = {
                "name": group["name"], "coach_ids": coach_ids,
                "coach_names": [coach["name"] for coach in self.data["coaches"] if coach["id"] in coach_ids],
            }
        return result

    def can_view_class(self, cl, coach_id, group_code=None):
        if not coach_id:
            return False
        if cl.get("program_type") != "Phong trào":
            return cl.get("coach_id") == coach_id
        groups = self.get_groups(cl["id"])
        if group_code is not None:
            return coach_id in groups.get(group_code, {}).get("coach_ids", ())
        return any(coach_id in group["coach_ids"] for group in groups.values())

    def save_group(self, class_id, code, coach_ids):
        cl = self._get_raw_class(class_id)
        if not cl or cl.get("program_type") != "Phong trào" or code not in GROUP_NAMES:
            raise ValueError("Chọn một nhóm phong trào hợp lệ.")
        coach_ids = list(dict.fromkeys(coach_ids))
        if not coach_ids or any(not self._get_raw_coach(identifier) for identifier in coach_ids):
            raise ValueError("Chọn ít nhất một HLV có trong danh sách.")
        if code not in self.get_groups(class_id):
            self.data.setdefault("training_groups", []).append(
                {"class_id": class_id, "group_code": code, "name": GROUP_NAMES[code]}
            )
        self.data["training_group_coaches"] = [
            row for row in self.data.get("training_group_coaches", [])
            if (row["class_id"], row["group_code"]) != (class_id, code)
        ] + [{"class_id": class_id, "group_code": code, "coach_id": identifier} for identifier in coach_ids]
        self._save_data()

    def get_class_by_id(self, class_id, *, billing_month=None, coach_id=None):
        for cl in self.data.get("classes", []):
            if cl["id"] == class_id:
                res = copy.deepcopy(cl)
                coach = self._get_raw_coach(res.get("coach_id"))
                res["coach"] = coach
                res["coach_name"] = coach["name"] if coach else "Chưa phân công"
                res["groups"] = groups = self.get_groups(class_id)

                # Get students enrolled
                enrolls = [e for e in self.data.get("enrollments", []) if e["class_id"] == class_id and e.get("status") != "Đã hủy"]
                students_in_class = []
                for e in enrolls:
                    group_code = e.get("group_code")
                    if coach_id and (not self.can_view_class(res, coach_id, group_code)
                                     or (res.get("program_type") == "Phong trào" and not group_code)):
                        continue
                    s = self._get_raw_student(e["student_id"])
                    if s:
                        s_info = {
                            "id": s["id"],
                            "name": s["name"],
                            "phone": s["phone"],
                            "gender": s.get("gender"),
                            "enroll_date": e["enroll_date"],
                            "enrollment_id": e["id"]
                        }
                        group = groups.get(group_code, {})
                        s_info["group_name"] = group.get("name", "—")
                        s_info["coach_names"] = ", ".join(group.get("coach_names", [])) or res["coach_name"]
                        # Payment status in this class
                        pay = next((p for p in self.data.get("payments", []) if p["student_id"] == s["id"] and p["class_id"] == class_id
                                    and (billing_month is None or self.payment_month(p) == billing_month)), None)
                        s_info["payment_status"] = self.payment_status(pay["amount"], pay["paid_amount"]) if pay else "Chưa tạo học phí"
                        s_info["paid_amount"] = pay["paid_amount"] if pay else 0
                        s_info["payment_date"] = pay.get("payment_date") if pay else None
                        students_in_class.append(s_info)

                res["students"] = students_in_class
                res["current_students"] = len(students_in_class)
                res["available_slots"] = max(0, res.get("max_students", 0) - res["current_students"])
                res["fill_percentage"] = round((res["current_students"] / res.get("max_students", 1)) * 100) if res.get("max_students") else 0
                return res
        return None

    def generate_class_id(self):
        max_num = 0
        for cl in self.data.get("classes", []):
            try:
                num = int(cl["id"].replace("LH", ""))
                if num > max_num:
                    max_num = num
            except Exception:
                pass
        return f"LH{max_num + 1:03d}"

    def add_class(self, name, level, coach_id, max_students, tuition_fee, status="Đang học", schedule="", location="", description="", program_type=None):
        class_id = self.generate_class_id()
        new_class = {
            "id": class_id,
            "program_type": program_type,
            "name": name.strip(),
            "level": level,
            "coach_id": coach_id if coach_id else None,
            "max_students": int(max_students),
            "tuition_fee": int(tuition_fee),
            "status": status,
            "schedule": schedule.strip(),
            "location": location.strip(),
            "description": description.strip()
        }
        self.data["classes"].append(new_class)
        self._save_data()
        return new_class

    def update_class(self, class_id, name, level, coach_id, max_students, tuition_fee, status, schedule="", location="", description="", program_type=None):
        for cl in self.data.get("classes", []):
            if cl["id"] == class_id:
                cl["name"] = name.strip()
                cl["level"] = level
                cl["coach_id"] = coach_id if coach_id else None
                cl["max_students"] = int(max_students)
                cl["tuition_fee"] = int(tuition_fee)
                cl["status"] = status
                cl["schedule"] = schedule.strip()
                cl["location"] = location.strip()
                cl["description"] = description.strip()
                if program_type is not None:
                    cl["program_type"] = program_type
                self._save_data()
                return True
        return False

    def delete_class(self, class_id):
        self.data["classes"] = [cl for cl in self.data.get("classes", []) if cl["id"] != class_id]
        self.data["enrollments"] = [e for e in self.data.get("enrollments", []) if e["class_id"] != class_id]
        self.data["payments"] = [p for p in self.data.get("payments", []) if p["class_id"] != class_id]
        self.data["attendances"] = [a for a in self.data.get("attendances", []) if a["class_id"] != class_id]
        for table in ("training_groups", "training_group_coaches"):
            self.data[table] = [row for row in self.data.get(table, []) if row["class_id"] != class_id]
        self._save_data()
        return True
