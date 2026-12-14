import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import RLock

from .demo_data import get_initial_seed_data
from .domain.accounts import AccountOperations
from .domain.attendance import AttendanceOperations
from .domain.students import StudentOperations
from .domain.coaches import CoachOperations
from .domain.classes import ClassOperations
from .domain.enrollments import EnrollmentOperations
from .domain.tuition import TuitionOperations
from .domain.reports import ReportingOperations


DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "database.json"


class DataManager(
    AccountOperations,
    AttendanceOperations,
    StudentOperations,
    CoachOperations,
    ClassOperations,
    EnrollmentOperations,
    TuitionOperations,
    ReportingOperations,
):
    is_demo = True

    def __init__(self, data_file=DATA_FILE):
        self.data_file = Path(data_file)
        self.lock = RLock()
        self._data = None

    def begin(self, *, writable=False):
        self.lock.acquire()

    def finish(self, *, success):
        pass

    def close(self):
        self.lock.release()

    @property
    def data(self):
        if self._data is None:
            self._load_data()
        return self._data

    def _load_data(self):
        try:
            with self.data_file.open(encoding="utf-8") as file:
                self._data = json.load(file)
        except FileNotFoundError:
            self._data = get_initial_seed_data()
            self._save_data()

    def _save_data(self):
        temporary_path = None
        try:
            self.data_file.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.data_file.parent, delete=False) as file:
                temporary_path = Path(file.name)
                json.dump(self._data, file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            temporary_path.replace(self.data_file)
        except OSError:
            self._data = None
            if self.data_file.exists():
                self._load_data()
            raise
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    def reset_to_seed(self):
        self._data = get_initial_seed_data()
        self._save_data()
