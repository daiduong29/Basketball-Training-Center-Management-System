alter table zone_sport_center.classes
    add column if not exists training_time text not null default '';
