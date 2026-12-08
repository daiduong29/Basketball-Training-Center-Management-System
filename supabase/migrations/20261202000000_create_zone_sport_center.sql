create schema zone_sport_center;

create table zone_sport_center.coaches (
    id text primary key,
    name text not null,
    phone text not null default '',
    email text not null default '',
    experience text not null default '',
    specialty text not null default '',
    bio text not null default '',
    status text not null
);

create table zone_sport_center.users (
    id text primary key,
    username text not null,
    password_hash text not null,
    role text not null check (role in ('admin', 'coach')),
    full_name text not null,
    email text not null default '',
    phone text not null default '',
    coach_id text references zone_sport_center.coaches (id) on delete cascade,
    avatar text not null default '/static/images/default-avatar.png',
    bio text not null default ''
);

create unique index users_username_unique on zone_sport_center.users (lower(username));
create index users_coach_id_idx on zone_sport_center.users (coach_id);

create table zone_sport_center.students (
    id text primary key,
    name text not null,
    dob date,
    gender text not null,
    phone text not null default '',
    address text not null default '',
    created_date date not null default current_date,
    status text not null,
    note text not null default ''
);

create table zone_sport_center.classes (
    id text primary key,
    name text not null,
    level text not null,
    coach_id text references zone_sport_center.coaches (id) on delete set null,
    max_students integer not null check (max_students > 0),
    tuition_fee bigint not null check (tuition_fee >= 0),
    status text not null,
    schedule text not null default '',
    location text not null default '',
    description text not null default ''
);

create index classes_coach_id_idx on zone_sport_center.classes (coach_id);

create table zone_sport_center.enrollments (
    id text primary key,
    student_id text not null references zone_sport_center.students (id) on delete cascade,
    class_id text not null references zone_sport_center.classes (id) on delete cascade,
    enroll_date date not null default current_date,
    status text not null
);

create unique index enrollments_active_unique
    on zone_sport_center.enrollments (student_id, class_id) where status <> 'Đã hủy';
create index enrollments_student_id_idx on zone_sport_center.enrollments (student_id);
create index enrollments_class_id_idx on zone_sport_center.enrollments (class_id);

create table zone_sport_center.payments (
    id text primary key,
    student_id text not null references zone_sport_center.students (id) on delete cascade,
    class_id text not null references zone_sport_center.classes (id) on delete cascade,
    amount bigint not null check (amount >= 0),
    paid_amount bigint not null check (paid_amount between 0 and amount),
    status text not null,
    payment_date date,
    payment_method text,
    note text not null default '',
    unique (student_id, class_id)
);

create index payments_class_id_idx on zone_sport_center.payments (class_id);

create table zone_sport_center.attendances (
    id text primary key,
    class_id text not null references zone_sport_center.classes (id) on delete cascade,
    student_id text not null references zone_sport_center.students (id) on delete cascade,
    date date not null,
    status text not null,
    unique (class_id, date, student_id)
);

create index attendances_student_id_idx on zone_sport_center.attendances (student_id);
