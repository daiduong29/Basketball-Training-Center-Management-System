import copy
from uuid import uuid4

from werkzeug.security import generate_password_hash


class CoachOperations:
    def _get_raw_coach(self, coach_id):
        for c in self.data.get("coaches", []):
            if c["id"] == coach_id:
                return copy.deepcopy(c)
        return None

    def get_all_coaches(self, query=None):
        coaches = copy.deepcopy(self.data.get("coaches", []))
        for c in coaches:
            # Find classes taught
            classes = [cl for cl in self.data.get("classes", []) if self.can_view_class(cl, c["id"])]
            c["classes_count"] = len(classes)
            c["classes"] = classes

        if query:
            q = query.strip().lower()
            coaches = [
                c for c in coaches
                if q in c["name"].lower() or q in c["phone"].lower() or q in c["email"].lower() or q in c["id"].lower()
            ]
        return coaches

    def get_coach_by_id(self, coach_id):
        for c in self.data.get("coaches", []):
            if c["id"] == coach_id:
                res = copy.deepcopy(c)
                # Find classes taught
                classes = [dict(cl) for cl in self.data.get("classes", []) if self.can_view_class(cl, coach_id)]
                for cl in classes:
                    enrolled = [e for e in self.data.get("enrollments", []) if e["class_id"] == cl["id"] and e.get("status") != "Đã hủy"]
                    cl["current_students"] = len(enrolled)
                res["classes"] = classes
                return res
        return None

    def generate_coach_id(self):
        max_num = 0
        for c in self.data.get("coaches", []):
            try:
                num = int(c["id"].replace("HLV", ""))
                if num > max_num:
                    max_num = num
            except Exception:
                pass
        return f"HLV{max_num + 1:03d}"

    def add_coach(self, name, phone, email, experience="", specialty="", bio="", create_user_account=True, username=None, password=None):
        coach_id = self.generate_coach_id()
        u_name = username.strip() if username else f"coach_{coach_id.lower()}"
        if create_user_account and self.get_user_by_username(u_name):
            raise ValueError("Tên đăng nhập này đã được sử dụng.")
        new_coach = {
            "id": coach_id,
            "name": name.strip(),
            "phone": phone.strip(),
            "email": email.strip(),
            "experience": experience.strip(),
            "specialty": specialty.strip(),
            "bio": bio.strip(),
            "status": "Đang hoạt động"
        }
        self.data["coaches"].append(new_coach)

        if create_user_account:
            pwd = password.strip() if password else "coach123"
            new_user = {
                "id": uuid4().hex,
                "username": u_name,
                "password_hash": generate_password_hash(pwd),
                "role": "coach",
                "full_name": name.strip(),
                "email": email.strip(),
                "phone": phone.strip(),
                "coach_id": coach_id,
                "avatar": "/static/images/default-avatar.png",
                "bio": bio.strip()
            }
            self.data["users"].append(new_user)

        self._save_data()
        return new_coach

    def update_coach(self, coach_id, name, phone, email, experience="", specialty="", bio="", status="Đang hoạt động"):
        for c in self.data.get("coaches", []):
            if c["id"] == coach_id:
                c["name"] = name.strip()
                c["phone"] = phone.strip()
                c["email"] = email.strip()
                c["experience"] = experience.strip()
                c["specialty"] = specialty.strip()
                c["bio"] = bio.strip()
                c["status"] = status

                # Sync user account if present
                for u in self.data.get("users", []):
                    if u.get("coach_id") == coach_id:
                        u["full_name"] = name.strip()
                        u["email"] = email.strip()
                        u["phone"] = phone.strip()
                        u["bio"] = bio.strip()

                self._save_data()
                return True
        return False

    def delete_coach(self, coach_id):
        self.data["coaches"] = [c for c in self.data.get("coaches", []) if c["id"] != coach_id]
        # Unassign coach from classes
        for cl in self.data.get("classes", []):
            if cl.get("coach_id") == coach_id:
                cl["coach_id"] = None
        # Remove user account linked to this coach
        self.data["users"] = [u for u in self.data.get("users", []) if u.get("coach_id") != coach_id]
        for table in ("class_coaches", "training_group_coaches"):
            self.data[table] = [row for row in self.data.get(table, []) if row["coach_id"] != coach_id]
        self._save_data()
        return True
