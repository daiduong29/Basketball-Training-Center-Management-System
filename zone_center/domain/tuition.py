from datetime import date


class TuitionOperations:
    def mark_tuition_paid(self, enrollment, billing_month, receipt_date):
        student_id, class_id = enrollment["student_id"], enrollment["class_id"]
        payment = next((row for row in self.data["payments"]
                        if row["student_id"] == student_id and row["class_id"] == class_id
                        and self.payment_month(row) == billing_month), None)
        if payment is None:
            if enrollment.get("enroll_date") and billing_month[:7] < enrollment["enroll_date"][:7]:
                raise ValueError("Tháng học phí không được trước tháng ghi danh.")
            amount = self._get_raw_class(class_id)["tuition_fee"]
            self._add_payment(student_id, class_id, amount, amount, "Đã thanh toán",
                              receipt_date, None, billing_month=billing_month)
        else:
            payment["paid_amount"] = payment["amount"]
            payment["status"] = "Đã thanh toán"
            payment["payment_date"] = receipt_date
        self._save_data()

    def generate_payment_id(self):
        max_num = 0
        for p in self.data.get("payments", []):
            try:
                num = int(p["id"].replace("HP", ""))
                if num > max_num:
                    max_num = num
            except Exception:
                pass
        return f"HP{max_num + 1:03d}"

    @staticmethod
    def payment_month(payment):
        receipt = payment.get("payment_date")
        return payment.get("billing_month") or (receipt[:7] + "-01" if receipt else None)

    def _add_payment(self, student_id, class_id, amount, paid_amount, status, payment_date=None, payment_method=None, note="", billing_month=None):
        payment_id = self.generate_payment_id()

        new_pay = {
            "id": payment_id,
            "student_id": student_id,
            "class_id": class_id,
            "billing_month": billing_month or (payment_date or date.today().isoformat())[:7] + "-01",
            "amount": int(amount),
            "paid_amount": int(paid_amount),
            "status": status,
            "payment_date": payment_date,
            "payment_method": payment_method,
            "note": note.strip()
        }
        self.data["payments"].append(new_pay)
        return new_pay

    @staticmethod
    def payment_status(amount, paid_amount):
        if amount < 0 or not 0 <= paid_amount <= amount:
            raise ValueError("Số tiền đã đóng phải từ 0 đến tổng học phí.")
        if paid_amount == amount:
            return "Đã thanh toán"
        return "Thanh toán một phần" if paid_amount else "Chưa thanh toán"

    def roster_payment_status(self, payment):
        if payment is None:
            return "Chưa thanh toán"
        return self.payment_status(payment["amount"], payment["paid_amount"])

    def record_payment(self, student_id, class_id, amount, paid_amount, status, payment_date=None, payment_method=None, note="", billing_month=None):
        if not self._get_raw_student(student_id) or not self._get_raw_class(class_id):
            raise ValueError("Chọn học viên và lớp có trong danh sách.")
        billing_month = billing_month or (payment_date or date.today().isoformat())[:7] + "-01"
        if any(p["student_id"] == student_id and p["class_id"] == class_id and self.payment_month(p) == billing_month
               for p in self.data["payments"]):
            raise ValueError("Học viên đã có khoản học phí cho lớp và tháng này.")
        try:
            amount, paid_amount = int(amount), int(paid_amount)
        except (ValueError, TypeError):
            raise ValueError("Nhập số tiền bằng số nguyên hợp lệ.") from None
        status = self.payment_status(amount, paid_amount)
        new_pay = self._add_payment(student_id, class_id, amount, paid_amount, status,
                                    payment_date if paid_amount else None,
                                    payment_method if paid_amount else None, note, billing_month)
        self._save_data()
        return new_pay

    def update_payment(self, payment_id, paid_amount, status, payment_method, payment_date=None, note=""):
        for p in self.data.get("payments", []):
            if p["id"] == payment_id:
                try:
                    paid_amount = int(paid_amount)
                except (ValueError, TypeError):
                    raise ValueError("Nhập số tiền đã đóng bằng số nguyên hợp lệ.") from None
                status = self.payment_status(p["amount"], paid_amount)
                p["paid_amount"] = paid_amount
                p["status"] = status
                method = p.get("payment_method") if payment_method is None else payment_method
                p["payment_method"] = (method or None) if paid_amount else None
                if not paid_amount:
                    p["payment_date"] = None
                elif payment_date:
                    p["payment_date"] = payment_date
                p["note"] = note.strip()
                self._save_data()
                return True
        return False

    def get_all_payments(self, status=None, query=None, billing_month=None):
        students = {row["id"]: row for row in self.data["students"]}
        classes = {row["id"]: row for row in self.data["classes"]}
        result = []
        for payment in self.data.get("payments", []):
            p = dict(payment)
            p["billing_month"] = self.payment_month(p)
            if billing_month and p["billing_month"] != billing_month:
                continue
            p["status"] = self.payment_status(p["amount"], p["paid_amount"])
            s = students.get(p["student_id"])
            c = classes.get(p["class_id"])
            p["student_name"] = s["name"] if s else "Không rõ"
            p["student_phone"] = s["phone"] if s else ""
            p["class_name"] = c["name"] if c else "Không rõ"
            p["remaining"] = max(0, p.get("amount", 0) - p.get("paid_amount", 0))

            if status and p.get("status") != status:
                continue
            if query:
                q = query.strip().lower()
                if q not in p["student_name"].lower() and q not in p["id"].lower() and q not in p["student_phone"].lower() and q not in p["class_name"].lower():
                    continue
            result.append(p)

        return sorted(result, key=lambda x: x.get("id"), reverse=True)
