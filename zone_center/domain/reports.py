class ReportingOperations:
    def get_dashboard_summary(self):
        students = self.data.get("students", [])
        coaches = self.data.get("coaches", [])
        classes = self.data.get("classes", [])
        enrollments = [e for e in self.data.get("enrollments", []) if e.get("status") != "Đã hủy"]
        payments = self.data.get("payments", [])

        total_collected = sum(p.get("paid_amount", 0) for p in payments)
        total_receivable = sum(p.get("amount", 0) for p in payments)
        total_debt = max(0, total_receivable - total_collected)

        # Class enrollment stats for chart
        class_stats = []
        for cl in classes:
            enr_count = sum(1 for e in enrollments if e["class_id"] == cl["id"])
            class_stats.append({
                "id": cl["id"],
                "name": cl["name"],
                "level": cl["level"],
                "count": enr_count,
                "max": cl.get("max_students", 15),
                "fill": round((enr_count / cl.get("max_students", 1)) * 100) if cl.get("max_students") else 0
            })

        active_classes = sum(1 for cl in classes if cl.get("status") == "Đang học" or cl.get("status") == "Đang mở đăng ký")

        return {
            "total_students": len(students),
            "total_coaches": len(coaches),
            "total_classes": len(classes),
            "active_classes": active_classes,
            "total_enrollments": len(enrollments),
            "total_collected": total_collected,
            "total_debt": total_debt,
            "class_stats": class_stats,
            "recent_students": sorted(students, key=lambda x: x["created_date"], reverse=True)[:5],
            "recent_payments": sorted(payments, key=lambda x: x.get("payment_date") or "", reverse=True)[:5]
        }

    def get_monthly_reports(self, target_year=2026):
        # Generate monthly statistics for reports
        months_data = []
        for m in range(1, 13):
            m_str = f"{target_year}-{m:02d}"
            # Enrollments in month
            enroll_in_m = sum(1 for e in self.data.get("enrollments", []) if e.get("enroll_date", "").startswith(m_str))
            # New students in month
            students_in_m = sum(1 for s in self.data.get("students", []) if s.get("created_date", "").startswith(m_str))
            # Revenue collected in month
            revenue_in_m = sum(p.get("paid_amount", 0) for p in self.data.get("payments", []) if self.payment_month(p).startswith(m_str))

            months_data.append({
                "month": f"Tháng {m}",
                "month_code": m_str,
                "enrollments": enroll_in_m,
                "new_students": students_in_m,
                "revenue": revenue_in_m
            })
        return months_data
