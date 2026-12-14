alter table zone_sport_center.students
    add column is_sample boolean not null default false;

update zone_sport_center.students set is_sample = true
where note in ('Học viên mẫu, SĐT giả lập', 'Học viên mẫu. Số điện thoại minh họa.');

alter table zone_sport_center.enrollments alter column enroll_date drop not null;
