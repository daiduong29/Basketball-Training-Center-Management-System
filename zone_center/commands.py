import click
from werkzeug.security import generate_password_hash


def register_commands(app):
    @app.cli.command("check-db")
    def check_db():
        store = app.extensions["zone_store_factory"]()
        try:
            store.begin()
            counts = ", ".join(f"{len(store.data.get(key, []))} {key}" for key in ("classes", "coaches", "students", "payments"))
            click.echo(f"{'JSON demo' if store.is_demo else 'PostgreSQL'}: {counts}")
        finally:
            store.close()

    @app.cli.command("create-account")
    @click.option("--username", prompt=True)
    @click.option("--full-name", prompt=True)
    @click.option("--coach-id", help="Existing coach ID. Omit to create an admin.")
    @click.password_option()
    def create_account(username, full_name, coach_id, password):
        if len(password) < 12:
            raise click.ClickException("Use at least 12 characters for the password.")
        store = app.extensions["zone_store_factory"]()
        try:
            store.begin(writable=True)
            if store.get_user_by_username(username):
                raise click.ClickException("This username already exists.")
            if coach_id and not store.get_coach_by_id(coach_id):
                raise click.ClickException("Coach ID does not exist.")
            store.create_account(username, full_name, generate_password_hash(password), coach_id=coach_id)
            store.finish(success=True)
            click.echo("Account created.")
        finally:
            store.close()
