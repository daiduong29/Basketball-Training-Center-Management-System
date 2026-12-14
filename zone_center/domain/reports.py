from collections import Counter

from .classes import class_level


class ReportingOperations:
    def reporting_students(self, include_samples=False):
        return [student for student in self.data["students"] if include_samples or not student.get("is_sample")]

    def get_dashboard_summary(self, include_samples=False):
        students = self.reporting_students(include_samples)
        student_ids = {student["id"] for student in students}
        classes = self.data["classes"]
        active = [row for row in self.data["enrollments"] if row.get("status") != "Đã hủy"]
        roster = [row for row in active if row["student_id"] in student_ids]
        counts = Counter(row["class_id"] for row in roster)
        all_counts = Counter(row["class_id"] for row in active)
        payments = [row for row in self.data["payments"] if row["student_id"] in student_ids]
        levels = {"basic": set(), "talent": set()}

        class_stats = []
        for cls in classes:
            class_id = cls["id"]
            capacity = cls["max_students"]
            count = counts[class_id]
            levels[class_level(cls)].update(row["student_id"] for row in roster if row["class_id"] == class_id)
            class_stats.append({
                "id": class_id, "name": cls["name"], "level": cls["level"], "program_type": cls.get("program_type"),
                "count": count, "max": capacity, "fill": round(count * 100 / capacity) if capacity else 0,
                "sample_only": not count and all_counts[class_id] > 0,
            })

        total_receivable = sum(payment["amount"] for payment in payments)
        total_collected = sum(payment["paid_amount"] for payment in payments)
        return {
            "total_students": len(students),
            "total_coaches": len(self.data["coaches"]),
            "total_classes": len(classes),
            "active_classes": sum(cls.get("status") in ("Đang học", "Đang mở đăng ký") for cls in classes),
            "total_enrollments": len(roster),
            "total_received": total_collected,
            "total_receivable": total_receivable,
            "total_debt": total_receivable - total_collected,
            "level_counts": {level: len(ids) for level, ids in levels.items()},
            "class_stats": class_stats,
            "recent_students": sorted(students, key=lambda row: (row.get("created_date") or "", row["id"]), reverse=True)[:5],
        }

    def get_monthly_reports(self, target_year, include_samples=False):
        students = self.reporting_students(include_samples)
        student_ids = {student["id"] for student in students}
        created = Counter((row.get("created_date") or "")[:7] for row in students)
        billed, collected, received = Counter(), Counter(), Counter()
        for payment in self.data["payments"]:
            if payment["student_id"] not in student_ids:
                continue
            month = self.payment_month(payment)[:7]
            billed[month] += payment["amount"]
            collected[month] += payment["paid_amount"]
            if payment.get("payment_date"):
                received[payment["payment_date"][:7]] += payment["paid_amount"]

        result = []
        for number in range(1, 13):
            month = f"{target_year}-{number:02d}"
            result.append({
                "month": f"Tháng {number}", "month_code": month,
                "new_students": created[month], "receivable": billed[month],
                "collected_for_billing_month": collected[month], "received": received[month],
            })
        return result
