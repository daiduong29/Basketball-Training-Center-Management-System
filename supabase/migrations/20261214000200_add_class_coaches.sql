create table zone_sport_center.class_coaches (
    class_id text references zone_sport_center.classes (id) on delete cascade,
    coach_id text references zone_sport_center.coaches (id) on delete cascade,
    primary key (class_id, coach_id)
);

alter table zone_sport_center.class_coaches enable row level security;

insert into zone_sport_center.class_coaches (class_id, coach_id)
select class_id, coach_id from zone_sport_center.training_group_coaches
union
select id, coach_id from zone_sport_center.classes
where program_type = 'Phong trào' and coach_id is not null;

alter table zone_sport_center.training_group_coaches
    add constraint training_group_coaches_class_coach_fkey
    foreign key (class_id, coach_id) references zone_sport_center.class_coaches (class_id, coach_id);
