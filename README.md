# Zone Sport Center

An internal Flask application for managing basketball training classes, student rosters, coach assignments and monthly tuition. Admin manages center-wide records and tuition. Coaches can add, edit and withdraw students within their assigned rosters.

## Run locally

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). For this workspace, the local `.env` selects Supabase if it has already been configured. On a fresh checkout, copy `.env.example` to `.env`, set `DATABASE_URL` to the PostgreSQL connection string with `sslmode=require`, and set a long random `ZONE_SECRET_KEY` so sessions survive restarts. Keep both values private.

Check the active database and its record counts:

```powershell
python -m flask --app app check-db
```

Run the SQL migrations in `supabase/migrations/` in filename order when creating a fresh database. If the database was configured before the Flask integration, apply the migration that adds `users.session_id`. The server connects directly to PostgreSQL and does not require the Supabase Data API.

Create the first Admin on a fresh Supabase instance. The command prompts for a name, username and password. Admin can provision the existing coaches from their profiles.

```powershell
python -m flask --app app create-account
```

Without `DATABASE_URL`, the app uses the local JSON demo. To run a separate demo alongside a configured workspace, temporarily set `ZONE_DATA_FILE` to a different JSON file. Demo login hints and reset are available only in JSON mode. PostgreSQL connection failures return an error instead of switching to the demo.

## Backend structure

| Path | Responsibility |
| --- | --- |
| `app.py` | Local and WSGI entry point |
| `zone_center/__init__.py` | App factory and Flask blueprint registration |
| `zone_center/routes/` | Accounts, dashboard, students, coaches, classes, enrollment and tuition endpoints |
| `zone_center/domain/` | Business rules for each module |
| `zone_center/postgres.py` | PostgreSQL reads and transactional writes |
| `zone_center/store.py` | Local JSON demo storage |
| `zone_center/web.py` | Request lifecycle, session and access checks |
| `templates/` | Server-rendered interface |
| `supabase/migrations/` | Database schema and migrations |

Monthly charges are tracked separately per student, class and billing month. Admin and assigned coaches can mark a charge paid from the class roster and enter its receipt date. The receipt date may be in a different month. Coach access follows class and group assignments. Coaches can transfer a student when they manage both groups. Admin edits profiles shared with groups outside a coach’s assignments. Withdrawal keeps the profile and tuition history. The web interface is in Vietnamese. The live release scope excludes attendance and online payment processing.

## Tests

```powershell
python -B -m unittest -v
```

Tests use temporary local data and do not modify the configured Supabase database.
