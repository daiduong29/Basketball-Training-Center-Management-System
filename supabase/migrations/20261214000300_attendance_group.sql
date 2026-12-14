alter table zone_sport_center.attendances
    add column group_code text,
    add constraint attendances_training_group_fkey
        foreign key (class_id, group_code) references zone_sport_center.training_groups (class_id, group_code),
    add constraint attendances_status_check
        check (status in ('Có mặt', 'Vắng có phép', 'Vắng không phép'));
