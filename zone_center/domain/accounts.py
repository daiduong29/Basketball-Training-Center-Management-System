from uuid import uuid4

from werkzeug.security import check_password_hash, generate_password_hash


class AccountOperations:
    def get_user_by_username(self, username):
        for u in self.data.get("users", []):
            if u["username"].lower() == username.lower():
                return u
        return None

    def get_user_by_id(self, user_id):
        for u in self.data.get("users", []):
            if u["id"] == user_id:
                return u
        return None

    @staticmethod
    def password_matches(user, password):
        if "password_hash" in user:
            return check_password_hash(user["password_hash"], password)
        return user.get("password") == password

    def authenticate(self, username, password):
        user = self.get_user_by_username(username)
        if user is None or not self.password_matches(user, password):
            return None
        needs_save = "password" in user or not user.get("session_id")
        if "password" in user:
            user["password_hash"] = generate_password_hash(password)
            del user["password"]
        if not user.get("session_id"):
            user["session_id"] = uuid4().hex
        if needs_save:
            self._save_data()
        return user

    def create_account(self, username, full_name, password_hash, *, coach_id=None):
        coach = self._get_raw_coach(coach_id) or {}
        self.data["users"].append({
            "id": uuid4().hex, "username": username, "full_name": full_name,
            "password_hash": password_hash, "role": "coach" if coach_id else "admin",
            "coach_id": coach_id, "session_id": uuid4().hex,
            "phone": coach.get("phone", ""), "email": coach.get("email", ""),
            "bio": coach.get("bio", ""), "avatar": "/static/images/default-avatar.png",
        })
        self._save_data()

    def update_user_profile(self, user_id, full_name, email, phone, bio=None):
        for u in self.data.get("users", []):
            if u["id"] == user_id:
                u["full_name"] = full_name
                u["email"] = email
                u["phone"] = phone
                if bio is not None:
                    u["bio"] = bio
                # If this user is also a coach, sync coach info
                if u.get("coach_id"):
                    coach = next((c for c in self.data["coaches"] if c["id"] == u["coach_id"]), None)
                    if coach:
                        coach["name"] = full_name
                        coach["email"] = email
                        coach["phone"] = phone
                        if bio is not None:
                            coach["bio"] = bio
                self._save_data()
                return True
        return False

    def change_user_password(self, user_id, old_pwd, new_pwd):
        for u in self.data.get("users", []):
            if u["id"] == user_id:
                if self.password_matches(u, old_pwd):
                    u["password_hash"] = generate_password_hash(new_pwd)
                    u.pop("password", None)
                    u["session_id"] = uuid4().hex
                    self._save_data()
                    return True, "Đã đổi mật khẩu."
                else:
                    return False, "Mật khẩu hiện tại không đúng."
        return False, "Tài khoản không tồn tại."
