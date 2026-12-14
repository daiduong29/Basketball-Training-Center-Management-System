from copy import deepcopy

import psycopg2
from psycopg2 import sql

from .store import DataManager


SCHEMA = "zone_sport_center"
# Parent tables precede their dependent records.
TABLES = {
    "coaches": (("id",), "id name phone email experience specialty bio status"),
    "students": (("id",), "id name gender phone created_date status note is_sample"),
    "classes": (("id",), "id name level coach_id max_students tuition_fee status schedule location description program_type training_time"),
    "users": (("id",), "id username password_hash role full_name email phone coach_id avatar bio session_id"),
    "class_coaches": (("class_id", "coach_id"), "class_id coach_id"),
    "training_groups": (("class_id", "group_code"), "class_id group_code name"),
    "training_group_coaches": (("class_id", "group_code", "coach_id"), "class_id group_code coach_id"),
    "enrollments": (("id",), "id student_id class_id enroll_date status group_code"),
    "payments": (("id",), "id student_id class_id billing_month amount paid_amount status payment_date payment_method note"),
    "attendances": (("id",), "id class_id student_id date status group_code"),
}


def table_identifier(table):
    return sql.Identifier(SCHEMA, table)


class PostgresStore(DataManager):
    """One PostgreSQL transaction per request, with row-level writes from the shared domain logic."""

    is_demo = False

    def __init__(self, database_url):
        self.database_url = database_url
        self.connection = None
        self._data = None
        self.original = None

    def begin(self, *, writable=False):
        self.connection = psycopg2.connect(self.database_url, connect_timeout=8)
        self.connection.set_session(readonly=not writable)
        if writable:
            with self.connection.cursor() as cursor:
                cursor.execute("set local lock_timeout = '5s'")
                cursor.execute(
                    sql.SQL("lock table {} in share row exclusive mode").format(
                        sql.SQL(", ").join(map(table_identifier, TABLES))
                    )
                )

    def finish(self, *, success):
        if self.connection is not None and not self.connection.closed:
            if success:
                self.connection.commit()
            else:
                self.connection.rollback()

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def _load_data(self):
        # One statement gives all collections a consistent snapshot at READ COMMITTED.
        table_reads = []
        for table, (key, _) in TABLES.items():
            table_reads.append(sql.SQL("{} , (select coalesce(jsonb_agg(to_jsonb(t) order by {}), '[]'::jsonb) from {} t)").format(
                sql.Literal(table), sql.SQL(", ").join(map(sql.Identifier, key)), table_identifier(table)
            ))
        with self.connection.cursor() as cursor:
            cursor.execute(sql.SQL("select jsonb_build_object({})").format(sql.SQL(", ").join(table_reads)))
            self._data = cursor.fetchone()[0]
        self.original = deepcopy(self._data)

    def _save_data(self):
        changes = {}
        for table, (key, columns) in TABLES.items():
            def row_key(row):
                return tuple(row[col] for col in key)

            old = {row_key(row): row for row in self.original[table]}
            new = {row_key(row): row for row in self.data[table]}
            changes[table] = (key, columns.split(), old, new)

        with self.connection.cursor() as cursor:
            for table, (key, _, old, new) in reversed(changes.items()):
                where = sql.SQL(" and ").join(sql.SQL("{} = %s").format(sql.Identifier(col)) for col in key)
                for identifier in old.keys() - new.keys():
                    cursor.execute(sql.SQL("delete from {} where {}").format(table_identifier(table), where), identifier)

            for table, (key, columns, old, new) in changes.items():
                where = sql.SQL(" and ").join(sql.SQL("{} = %s").format(sql.Identifier(col)) for col in key)
                for identifier, row in new.items():
                    previous = old.get(identifier)
                    if previous is None:
                        fields = [col for col in columns if col in row]
                        cursor.execute(
                            sql.SQL("insert into {} ({}) values ({})").format(
                                table_identifier(table), sql.SQL(", ").join(map(sql.Identifier, fields)),
                                sql.SQL(", ").join(sql.Placeholder() for _ in fields),
                            ),
                            [row[col] for col in fields],
                        )
                    else:
                        fields = [col for col in columns if col not in key and row.get(col) != previous.get(col)]
                        if fields:
                            assignments = sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(col)) for col in fields)
                            cursor.execute(
                                sql.SQL("update {} set {} where {}").format(table_identifier(table), assignments, where),
                                [row.get(col) for col in fields] + list(identifier),
                            )
        self.original = deepcopy(self._data)

    def reset_to_seed(self):
        raise RuntimeError("Demo reset is disabled for PostgreSQL.")
