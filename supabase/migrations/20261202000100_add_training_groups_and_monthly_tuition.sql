alter table zone_sport_center.classes
    add column program_type text check (program_type in ('Phong trào', 'Năng khiếu'));

create table zone_sport_center.training_groups (
    class_id text references zone_sport_center.classes (id) on delete cascade,
    group_code text,
    name text not null,
    primary key (class_id, group_code)
);

create table zone_sport_center.training_group_coaches (
    class_id text,
    group_code text,
    coach_id text references zone_sport_center.coaches (id) on delete cascade,
    primary key (class_id, group_code, coach_id),
    foreign key (class_id, group_code)
        references zone_sport_center.training_groups (class_id, group_code) on delete cascade
);

alter table zone_sport_center.enrollments
    add column group_code text,
    add foreign key (class_id, group_code)
        references zone_sport_center.training_groups (class_id, group_code);

alter table zone_sport_center.payments
    add column billing_month date;

update zone_sport_center.payments
set billing_month = date_trunc('month', coalesce(payment_date, current_date)::timestamp)::date;

alter table zone_sport_center.payments
    alter column billing_month set not null,
    add check (extract(day from billing_month) = 1),
    drop constraint payments_student_id_class_id_key,
    add unique (student_id, class_id, billing_month);

create view zone_sport_center.monthly_tuition_roster as
select
    p.billing_month,
    c.name as class_name,
    g.name as group_name,
    s.name as full_name,
    s.phone as contact_phone,
    coalesce(coaches.names, lead_coach.name) as coaches_in_charge,
    p.amount as tuition_amount,
    p.paid_amount,
    p.paid_amount = p.amount as is_paid,
    p.payment_date
from zone_sport_center.payments p
join zone_sport_center.students s on s.id = p.student_id
join zone_sport_center.classes c on c.id = p.class_id
left join zone_sport_center.coaches lead_coach on lead_coach.id = c.coach_id
left join lateral (
    select e.class_id, e.group_code
    from zone_sport_center.enrollments e
    where e.student_id = p.student_id and e.class_id = p.class_id
        and e.enroll_date < p.billing_month + interval '1 month'
    order by e.enroll_date desc, e.id desc
    limit 1
) e on true
left join zone_sport_center.training_groups g
    on g.class_id = e.class_id and g.group_code = e.group_code
left join lateral (
    select string_agg(coach.name, ', ' order by coach.id) as names
    from zone_sport_center.training_group_coaches gc
    join zone_sport_center.coaches coach on coach.id = gc.coach_id
    where gc.class_id = g.class_id and gc.group_code = g.group_code
) coaches on true;
