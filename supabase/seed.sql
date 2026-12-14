insert into zone_sport_center.coaches (id, name, status) values
    ('HLV001', 'Đại Dương', 'Đang hoạt động'),
    ('HLV002', 'Phước Mẫn', 'Đang hoạt động'),
    ('HLV003', 'Nhật Hào', 'Đang hoạt động'),
    ('HLV004', 'Phúc Đạt', 'Đang hoạt động'),
    ('HLV005', 'Huy Phương', 'Đang hoạt động'),
    ('HLV006', 'Minh Vương', 'Đang hoạt động'),
    ('HLV007', 'Phương Nhi', 'Đang hoạt động');

insert into zone_sport_center.classes
    (id, name, program_type, level, coach_id, max_students, tuition_fee, status, schedule)
values
    ('LH001', 'Phong trào chiều T2–T4', 'Phong trào', 'Cơ bản', 'HLV001', 20, 800000, 'Đang học', 'Chiều thứ Hai và thứ Tư'),
    ('LH002', 'Phong trào chiều T3–T5', 'Phong trào', 'Cơ bản', 'HLV001', 30, 800000, 'Đang học', 'Chiều thứ Ba và thứ Năm'),
    ('LH003', 'Phong trào sáng T7–CN', 'Phong trào', 'Cơ bản', 'HLV001', 20, 800000, 'Đang học', 'Sáng thứ Bảy và Chủ nhật'),
    ('LH004', 'Phong trào chiều T7–CN', 'Phong trào', 'Cơ bản', 'HLV004', 30, 800000, 'Đang học', 'Chiều thứ Bảy và Chủ nhật'),
    ('LH005', 'Năng khiếu U13', 'Năng khiếu', 'Năng khiếu', 'HLV001', 16, 1000000, 'Đang học', ''),
    ('LH006', 'Năng khiếu U15', 'Năng khiếu', 'Năng khiếu', 'HLV004', 16, 1000000, 'Đang học', '');

insert into zone_sport_center.training_groups (class_id, group_code, name) values
    ('LH001', 'small', 'Nhỏ'), ('LH001', 'large', 'Lớn'),
    ('LH002', 'small', 'Nhỏ'), ('LH002', 'medium', 'Trung'), ('LH002', 'large', 'Lớn'),
    ('LH003', 'small', 'Nhỏ'), ('LH003', 'large', 'Lớn'),
    ('LH004', 'small', 'Nhỏ'), ('LH004', 'medium', 'Trung'), ('LH004', 'large', 'Lớn');

insert into zone_sport_center.class_coaches (class_id, coach_id) values
    ('LH001', 'HLV001'), ('LH001', 'HLV002'),
    ('LH002', 'HLV001'), ('LH002', 'HLV002'), ('LH002', 'HLV003'),
    ('LH003', 'HLV001'), ('LH003', 'HLV004'),
    ('LH004', 'HLV004'), ('LH004', 'HLV005'), ('LH004', 'HLV006'), ('LH004', 'HLV007');

insert into zone_sport_center.training_group_coaches (class_id, group_code, coach_id) values
    ('LH001', 'small', 'HLV001'), ('LH001', 'large', 'HLV002'),
    ('LH002', 'small', 'HLV002'), ('LH002', 'medium', 'HLV001'), ('LH002', 'large', 'HLV003'),
    ('LH003', 'small', 'HLV001'), ('LH003', 'large', 'HLV004'),
    ('LH004', 'small', 'HLV007'), ('LH004', 'medium', 'HLV005'),
    ('LH004', 'large', 'HLV004'), ('LH004', 'large', 'HLV006');

-- These names, phone numbers and payment records are demonstration data.
with sample_students (n, full_name, gender, class_id, group_code, is_paid) as (
    values
        (1, 'Nguyễn Minh Khôi', 'Nam', 'LH001', 'small', true),
        (2, 'Trần Gia Hân', 'Nữ', 'LH001', 'small', false),
        (3, 'Lê Đức Anh', 'Nam', 'LH001', 'large', true),
        (4, 'Phạm Thảo Vy', 'Nữ', 'LH001', 'large', true),
        (5, 'Võ Gia Bảo', 'Nam', 'LH002', 'small', true),
        (6, 'Đặng Ngọc Linh', 'Nữ', 'LH002', 'small', false),
        (7, 'Nguyễn Hoàng Nam', 'Nam', 'LH002', 'medium', true),
        (8, 'Bùi Minh Châu', 'Nữ', 'LH002', 'medium', false),
        (9, 'Trần Quốc Huy', 'Nam', 'LH002', 'large', true),
        (10, 'Lê Hải Yến', 'Nữ', 'LH002', 'large', true),
        (11, 'Phan Tuấn Kiệt', 'Nam', 'LH003', 'small', false),
        (12, 'Nguyễn Khánh Ngân', 'Nữ', 'LH003', 'small', true),
        (13, 'Phạm Minh Quân', 'Nam', 'LH003', 'large', true),
        (14, 'Vũ Mai Anh', 'Nữ', 'LH003', 'large', false),
        (15, 'Đỗ Anh Khoa', 'Nam', 'LH004', 'small', true),
        (16, 'Trần Quỳnh Anh', 'Nữ', 'LH004', 'small', false),
        (17, 'Lê Đăng Khang', 'Nam', 'LH004', 'medium', true),
        (18, 'Nguyễn Thiên Kim', 'Nữ', 'LH004', 'medium', true),
        (19, 'Võ Nhật Minh', 'Nam', 'LH004', 'large', true),
        (20, 'Phạm Bảo Ngọc', 'Nữ', 'LH004', 'large', false),
        (21, 'Bùi Quốc An', 'Nam', 'LH005', null, true),
        (22, 'Đặng Thanh Trúc', 'Nữ', 'LH005', null, false),
        (23, 'Nguyễn Hữu Phúc', 'Nam', 'LH006', null, true),
        (24, 'Trần Mỹ Duyên', 'Nữ', 'LH006', null, true)
), added_students as (
    insert into zone_sport_center.students (id, name, gender, phone, created_date, status, note, is_sample)
    select 'HV' || lpad(n::text, 3, '0'), full_name, gender, '000000' || lpad(n::text, 4, '0'),
        date '2026-12-01', 'Đang học', 'Học viên mẫu, SĐT giả lập', true
    from sample_students
    returning id
), added_enrollments as (
    insert into zone_sport_center.enrollments (id, student_id, class_id, group_code, enroll_date, status)
    select 'DK' || lpad(s.n::text, 3, '0'), a.id, s.class_id, s.group_code, date '2026-12-01', 'Đang học'
    from sample_students s
    join added_students a on a.id = 'HV' || lpad(s.n::text, 3, '0')
    returning student_id, class_id
)
insert into zone_sport_center.payments
    (id, student_id, class_id, billing_month, amount, paid_amount, status, payment_date, payment_method, note)
select 'PAY' || lpad(s.n::text, 3, '0'), e.student_id, e.class_id, date '2026-12-01',
    c.tuition_fee, case when s.is_paid then c.tuition_fee else 0 end,
    case when s.is_paid then 'Đã thanh toán' else 'Chưa thanh toán' end,
    case when s.is_paid then date '2026-12-01' end,
    case when s.is_paid then 'Chuyển khoản' end, 'Học phí mẫu tháng 12/2026'
from sample_students s
join added_enrollments e on e.student_id = 'HV' || lpad(s.n::text, 3, '0')
join zone_sport_center.classes c on c.id = e.class_id;
