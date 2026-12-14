# Zone Sport Center

Zone Sport Center is an internal web app that replaces the center's Excel workbook for basketball classes, student rosters, coach assignments, attendance, and monthly tuition. Staff sign in as administrators or coaches. The interface is in Vietnamese.

## What staff can do

| Area | Administrator | Coach |
| --- | --- | --- |
| Classes and groups | Manage classes, schedules, fees, and coach assignments. Assign group coaches from the class's coach list. | View assigned classes and the rosters they teach. |
| Students | Manage student profiles, add students to classes, transfer them between groups, and withdraw them from classes. | Add and withdraw students in assigned groups. Edit a profile when all of the student's active placements are within the coach's scope. Transfer students between groups the coach manages. |
| Attendance | View attendance by class and session date, including previously saved sessions. | Mark and update attendance for assigned classes or groups. |
| Tuition | View and filter tuition records across the center, record payments, and view reports. | Mark tuition as paid and enter or correct the receipt date from an assigned class roster. |
| Staff accounts | Manage coach profiles and create their login accounts. | Update their own profile and password. |

Open **Lớp học** to see schedules, roster counts, and coach assignments by group. Add students from the class details page. In **Điểm danh**, choose a class and date. Coaches can mark students as **Có mặt**, **Vắng có phép**, or **Vắng không phép**. Saved attendance keeps the student's group at the time it was recorded.

Tuition is tracked per student, class, and billing month. The receipt date records when the center received the payment and can fall in a different month.

## Run locally

Install the Python dependencies and start Flask from the repository root.

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000/login](http://127.0.0.1:5000/login). A blank `DATABASE_URL` selects local JSON demo data. The demo sign-in screen lists sample accounts. Use a separate JSON file to try the demo when `.env` already points to Supabase.

```powershell
$env:ZONE_DATA_FILE = Join-Path ([System.IO.Path]::GetTempPath()) 'zone-sport-center-demo.json'
python app.py
```

Remove the override in the same terminal with `Remove-Item Env:ZONE_DATA_FILE` before switching back to Supabase.

## Connect Supabase

1. Copy `.env.example` to `.env`. Set `DATABASE_URL` to your project's PostgreSQL connection string with `sslmode=require`, and set `ZONE_SECRET_KEY` to a long random value. Keep `.env` private. Flask connects directly to PostgreSQL and uses the `zone_sport_center` schema.
2. On a fresh database, apply the SQL files in [supabase/migrations/](supabase/migrations/) in filename order. For an existing database, apply only the migrations that have yet to run. The latest migrations add class training times, normalize class levels, store class-specific coach lists, and retain group information in attendance records.
3. To populate a fresh demo database on Supabase, optionally apply [supabase/seed.sql](supabase/seed.sql) after the migrations. It adds sample records for classes, coaches, students, and tuition.
4. From the project root, verify the connection and create the first administrator on a fresh database. The account command prompts for the username, full name, and a password of at least 12 characters. Administrators can then create coach login accounts from the coach profiles in the app.

```powershell
python -m flask --app app check-db
python -m flask --app app create-account
```

`check-db` reports the active backend and record counts. If the configured PostgreSQL database is unavailable, Flask reports a connection error.

## Project structure

| Path | Responsibility |
| --- | --- |
| [`app.py`](app.py) | Local and WSGI entry point |
| [`zone_center/routes/`](zone_center/routes/) | Flask routes for attendance, classes, students, tuition, and other staff workflows |
| [`zone_center/domain/`](zone_center/domain/) | Role and business rules for each workflow |
| [`zone_center/postgres.py`](zone_center/postgres.py) | PostgreSQL reads and transactional writes |
| [`zone_center/store.py`](zone_center/store.py) | Local JSON demo storage |
| [`templates/`](templates/) and [`static/`](static/) | Server-rendered pages, styles, and calendar controls |
| [`supabase/`](supabase/) | Schema migrations and optional sample data |

## Tests

```powershell
python -B -m unittest -v
```

The tests run against temporary JSON files.
