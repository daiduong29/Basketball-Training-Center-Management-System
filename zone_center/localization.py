from datetime import date


LABELS = {
    "": "Chưa cập nhật",
    "Active": "Đang hoạt động",
    "In Progress": "Đang học",
    "Finished": "Đã kết thúc",
    "Open": "Đang mở đăng ký",
    "Open for Registration": "Đang mở đăng ký",
    "Enrolling": "Đang mở đăng ký",
    "On Leave": "Tạm nghỉ",
    "Resigned": "Đã nghỉ việc",
    "Graduated": "Đã tốt nghiệp",
    "Cancelled": "Đã rút",
    "Đã hủy": "Đã rút",
    "Beginner": "Cơ bản",
    "Intermediate": "Trung cấp",
    "Advanced": "Nâng cao",
    "Male": "Nam",
    "Female": "Nữ",
    "Other": "Khác",
    "Small": "Nhỏ",
    "Medium": "Trung",
    "Large": "Lớn",
    "Paid": "Đã đóng",
    "Unpaid": "Chưa đóng",
    "Đã thanh toán": "Đã đóng",
    "Chưa thanh toán": "Chưa đóng",
    "Thanh toán một phần": "Đóng một phần",
    "Bank transfer": "Chuyển khoản",
    "Cash": "Tiền mặt",
    "Card": "Thẻ",
}


def vi_label(value):
    return LABELS.get(value, value)


def vi_date(value):
    if not value:
        return "—"
    try:
        return date.fromisoformat(str(value)).strftime("%d/%m/%Y")
    except ValueError:
        return value


def vi_money(value):
    return f"{value:,}".replace(",", ".") + " đ"
