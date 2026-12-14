update zone_sport_center.classes
set tuition_fee = case program_type when 'Phong trào' then 500000 else 800000 end
where program_type in ('Phong trào', 'Năng khiếu');

-- The imported workbook supplied receipt dates. These charges used the old rate for both amounts.
update zone_sport_center.payments as payment
set amount = 500000,
    paid_amount = case when payment.paid_amount = payment.amount then 500000 else 0 end
from zone_sport_center.students as student
where student.id = payment.student_id
  and not student.is_sample
  and payment.class_id in ('LH001', 'LH002')
  and payment.billing_month = date '2026-12-01'
  and payment.note = 'Theo bảng học phí tháng 12/2026.'
  and payment.amount = 800000
  and payment.paid_amount in (0, payment.amount);
