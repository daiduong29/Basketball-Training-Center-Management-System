with capacities as (
    select id, case program_type when 'Phong trào' then 40 else 15 end as capacity
    from zone_sport_center.classes
    where program_type in ('Phong trào', 'Năng khiếu')
)
update zone_sport_center.classes as target
set max_students = capacities.capacity
from capacities
where target.id = capacities.id
  and capacities.capacity >= (
      select count(*)
      from zone_sport_center.enrollments as enrollment
      where enrollment.class_id = target.id and enrollment.status <> 'Đã hủy'
  );
