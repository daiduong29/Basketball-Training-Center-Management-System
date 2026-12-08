alter table zone_sport_center.users
    add column if not exists session_id text;
