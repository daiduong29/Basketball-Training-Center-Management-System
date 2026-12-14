from pathlib import Path
from secrets import token_hex
import os

from dotenv import load_dotenv
from flask import Flask, render_template
from psycopg2 import OperationalError
from werkzeug.exceptions import HTTPException

from .localization import vi_date, vi_label, vi_money
from .domain.classes import class_level_label
from .store import DATA_FILE, DataManager
from .postgres import PostgresStore
from .web import register_request_hooks


ROOT = Path(__file__).resolve().parents[1]


def create_app(*, store=None, config=None):
    load_dotenv(ROOT / ".env")
    app = Flask(__name__, template_folder=str(ROOT / "templates"), static_folder=str(ROOT / "static"))
    app.config.from_mapping(
        SECRET_KEY=os.getenv("ZONE_SECRET_KEY") or token_hex(32),
        DATABASE_URL=os.getenv("DATABASE_URL", ""),
        ZONE_DATA_FILE=os.getenv("ZONE_DATA_FILE"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if config:
        app.config.update(config)

    database_url = app.config["DATABASE_URL"]
    if database_url and store is None and not app.config["ZONE_DATA_FILE"]:
        def make_store():
            return PostgresStore(database_url)
    else:
        demo_store = store if store is not None else DataManager(app.config["ZONE_DATA_FILE"] or DATA_FILE)

        def make_store():
            return demo_store

    app.extensions["zone_store_factory"] = make_store
    register_request_hooks(app)
    for formatter in (vi_date, vi_label, vi_money, class_level_label):
        app.add_template_filter(formatter)

    from .routes import accounts, attendance, classes, coaches, dashboard, enrollments, payments, students
    for module in (accounts, dashboard, students, coaches, classes, enrollments, payments, attendance):
        app.register_blueprint(module.bp)

    @app.errorhandler(OperationalError)
    def database_unavailable(error):
        app.logger.warning("PostgreSQL connection or transaction unavailable (%s).", error.pgcode or "connection")
        return render_template("error.html", status=503, message="Cơ sở dữ liệu tạm thời không truy cập được. Vui lòng thử lại."), 503

    @app.errorhandler(HTTPException)
    def localized_http_error(error):
        messages = {
            400: "Yêu cầu không hợp lệ.",
            403: "Bạn không có quyền truy cập chức năng hoặc dữ liệu này.",
            404: "Không tìm thấy trang hoặc dữ liệu.",
            405: "Thao tác này không được hỗ trợ.",
            500: "Có lỗi xảy ra. Vui lòng thử lại.",
        }
        message = error.description if error.code == 400 and error.description != type(error).description else (
            messages.get(error.code, "Không thể xử lý yêu cầu.")
        )
        headers = [(key, value) for key, value in error.get_headers() if key.lower() != "content-type"]
        return render_template("error.html", status=error.code, message=message), error.code, headers

    from .commands import register_commands
    register_commands(app)
    return app
