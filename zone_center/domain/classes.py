import copy
import re


GROUP_NAMES = {"small": "Nhỏ", "medium": "Trung", "large": "Lớn"}
CLASS_LEVELS = {"basic": "Cơ bản", "talent": "Năng khiếu"}
WEEKDAY_NAMES = ("hai", "ba", "tư", "năm", "sáu", "bảy")
SCHEDULE_DAY = re.compile(
    r"(?<!\w)(?:th[ứu]\s*(hai|ba|tư|tu|năm|nam|sáu|sau|bảy|bay|[2-7])"
    r"|t([2-7])|(chủ\s*nhật|chu\s*nhat|cn))(?!\w)"
)


def schedule_weekdays(schedule):
    aliases = {"tu": "tư", "nam": "năm", "sau": "sáu", "bay": "bảy"}
    days = set()
    for name, number, sunday in SCHEDULE_DAY.findall(schedule.casefold()):
        day = name or number
        if sunday:
            days.add(6)
        elif day.isdigit():
            days.add(int(day) - 2)
        else:
            days.add(WEEKDAY_NAMES.index(aliases.get(day, day)))
    return days


def class_level(cl):
    program = cl.get("program_type")
    if program == "Năng khiếu" or (not program and cl.get("level") in {"Năng khiếu", "U13", "U15"}):
        return "talent"
    return "basic"


def class_level_label(cl):
    return CLASS_LEVELS[class_level(cl)]


class ClassOperations:
    def _get_raw_class(self, class_id):
        for c in self.data.get("classes", []):
            if c["id"] == class_id:
                return copy.deepcopy(c)
        return None

    def _active_class_enrollments(self, class_id):
        return [e for e in self.data.get("enrollments", [])
                if e["class_id"] == class_id and e.get("status") != "Đã hủy"]

    @staticmethod
    def _set_class_capacity(cl, enrolled_count):
        capacity = cl.get("max_students", 0)
        cl["current_students"] = enrolled_count
        cl["available_slots"] = max(0, capacity - enrolled_count)
        cl["fill_percentage"] = round(enrolled_count / capacity * 100) if capacity else 0

    def _class_roster_enrollments(self, cl, enrollments, coach_id):
        if not coach_id:
            return enrollments
        if cl.get("program_type") != "Phong trào":
            return enrollments if cl.get("coach_id") == coach_id else []
        assigned_groups = {code for code, group in self.get_groups(cl["id"]).items() if coach_id in group["coach_ids"]}
        return [e for e in enrollments if e.get("group_code") in assigned_groups]

    def get_all_classes(self, level=None, status=None, coach_id=None, query=None):
        classes = copy.deepcopy(self.data.get("classes", []))
        if coach_id:
            classes = [c for c in classes if self.can_view_class(c, coach_id)]
        for cl in classes:
            coach = self._get_raw_coach(cl.get("coach_id"))
            cl["coach_name"] = coach["name"] if coach else "Chưa phân công"
            if cl.get("program_type") == "Phong trào":
                self._set_class_coach_details(cl, self.get_groups(cl["id"]))
                cl["coach_name"] = ", ".join(coach["name"] for coach in cl["class_coaches"]) or cl["coach_name"]
            enrollments = self._active_class_enrollments(cl["id"])
            self._set_class_capacity(cl, len(enrollments))
            cl["roster_count"] = len(self._class_roster_enrollments(cl, enrollments, coach_id))

        if level:
            classes = [c for c in classes if c.get("level") == level]
        if status:
            classes = [c for c in classes if c.get("status") == status]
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

    def _class_coach_ids(self, cl, groups):
        # Include existing assignments when reading older local data.
        coach_ids = {row["coach_id"] for row in self.data.get("class_coaches", []) if row["class_id"] == cl["id"]}
        coach_ids.update(coach_id for group in groups.values() for coach_id in group["coach_ids"])
        if cl.get("coach_id"):
            coach_ids.add(cl["coach_id"])
        return coach_ids

    def _set_class_coach_details(self, cl, groups):
        coach_ids = self._class_coach_ids(cl, groups)
        cl["class_coaches"] = [{"id": coach["id"], "name": coach["name"]} for coach in self.data["coaches"]
                               if coach["id"] in coach_ids]
        cl["coach_groups"] = [groups[code] for code in GROUP_NAMES if code in groups]
        assigned_ids = {coach_id for group in groups.values() for coach_id in group["coach_ids"]}
        cl["unassigned_coaches"] = [coach["name"] for coach in cl["class_coaches"] if coach["id"] not in assigned_ids]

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
        if not coach_ids:
            raise ValueError("Chọn ít nhất một HLV phụ trách lớp này.")
        class_coach_ids = self._class_coach_ids(cl, self.get_groups(class_id))
        if not set(coach_ids) <= class_coach_ids:
            raise ValueError("Chỉ được phân công HLV phụ trách lớp này.")
        self._set_class_coaches(class_id, sorted(class_coach_ids))
        self._assign_group_coaches(class_id, code, coach_ids)
        self._save_data()

    def _assign_group_coaches(self, class_id, code, coach_ids):
        if code not in self.get_groups(class_id):
            self.data.setdefault("training_groups", []).append(
                {"class_id": class_id, "group_code": code, "name": GROUP_NAMES[code]}
            )
        self.data["training_group_coaches"] = [
            row for row in self.data.get("training_group_coaches", [])
            if (row["class_id"], row["group_code"]) != (class_id, code)
        ] + [{"class_id": class_id, "group_code": code, "coach_id": identifier} for identifier in coach_ids]

    def get_class_by_id(self, class_id, *, billing_month=None, coach_id=None):
        for cl in self.data.get("classes", []):
            if cl["id"] == class_id:
                res = copy.deepcopy(cl)
                coach = self._get_raw_coach(res.get("coach_id"))
                res["coach"] = coach
                res["coach_name"] = coach["name"] if coach else "Chưa phân công"
                res["groups"] = groups = self.get_groups(class_id)
                if res.get("program_type") == "Phong trào":
                    self._set_class_coach_details(res, groups)

                enrollments = self._active_class_enrollments(class_id)
                self._set_class_capacity(res, len(enrollments))
                students_in_class = []
                for e in self._class_roster_enrollments(res, enrollments, coach_id):
                    group_code = e.get("group_code")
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

    def add_class(self, name, level, coach_id, max_students, tuition_fee, status="Đang học", schedule="", location="", description="", program_type=None, *, training_time="", group_coaches=None):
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
            "training_time": training_time.strip(),
            "location": location.strip(),
            "description": description.strip()
        }
        if program_type:
            new_class["level"] = class_level_label(new_class)
        self.data["classes"].append(new_class)
        if program_type == "Phong trào":
            coach_ids = set((group_coaches or {}).values())
            if coach_id:
                coach_ids.add(coach_id)
            self._set_class_coaches(class_id, sorted(coach_ids))
        for group_code, assigned_coach in (group_coaches or {}).items():
            self._assign_group_coaches(class_id, group_code, [assigned_coach])
        self._save_data()
        return new_class

    def _set_class_coaches(self, class_id, coach_ids):
        self.data["class_coaches"] = [row for row in self.data.get("class_coaches", []) if row["class_id"] != class_id]
        self.data["class_coaches"].extend({"class_id": class_id, "coach_id": coach_id} for coach_id in coach_ids)

    def update_class(self, class_id, name, level, coach_id, max_students, tuition_fee, status, schedule="", location="", description="", program_type=None, *, training_time=None, class_coach_ids=None):
        for cl in self.data.get("classes", []):
            if cl["id"] == class_id:
                if class_coach_ids is not None:
                    class_coach_ids = list(dict.fromkeys(class_coach_ids))
                    if not set(class_coach_ids) <= {coach["id"] for coach in self.data["coaches"]}:
                        raise ValueError("Chọn HLV có trong danh sách.")
                    assigned = {identifier for group in self.get_groups(class_id).values() for identifier in group["coach_ids"]}
                    if not assigned <= set(class_coach_ids):
                        raise ValueError("Hãy đổi phân công nhóm trước khi bỏ HLV đang dạy nhóm đó.")
                    # Keep the existing primary coach when still in the class roster.
                    coach_id = cl.get("coach_id")
                    if coach_id not in class_coach_ids:
                        coach_id = next(iter(class_coach_ids), None)
                    self._set_class_coaches(class_id, class_coach_ids)
                elif program_type == "Phong trào" and cl.get("program_type") != "Phong trào" and coach_id:
                    self._set_class_coaches(class_id, [coach_id])
                cl["name"] = name.strip()
                cl["level"] = level
                cl["coach_id"] = coach_id if coach_id else None
                cl["max_students"] = int(max_students)
                cl["tuition_fee"] = int(tuition_fee)
                cl["status"] = status
                cl["schedule"] = schedule.strip()
                if training_time is not None:
                    cl["training_time"] = training_time.strip()
                cl["location"] = location.strip()
                cl["description"] = description.strip()
                if program_type is not None:
                    cl["program_type"] = program_type
                if cl.get("program_type"):
                    cl["level"] = class_level_label(cl)
                self._save_data()
                return True
        return False

    def delete_class(self, class_id):
        self.data["classes"] = [cl for cl in self.data.get("classes", []) if cl["id"] != class_id]
        self.data["enrollments"] = [e for e in self.data.get("enrollments", []) if e["class_id"] != class_id]
        self.data["payments"] = [p for p in self.data.get("payments", []) if p["class_id"] != class_id]
        self.data["attendances"] = [a for a in self.data.get("attendances", []) if a["class_id"] != class_id]
        for table in ("class_coaches", "training_groups", "training_group_coaches"):
            self.data[table] = [row for row in self.data.get(table, []) if row["class_id"] != class_id]
        self._save_data()
        return True
