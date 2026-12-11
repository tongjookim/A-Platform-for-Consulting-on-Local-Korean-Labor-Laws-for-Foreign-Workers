"""pytest 공통 설정. 앱 import 전에 테스트용 환경변수를 설정한다."""

from __future__ import annotations

import os
import pathlib
import tempfile

_db_path = pathlib.Path(tempfile.gettempdir()) / "visa_labor_api_test.db"
_db_path.unlink(missing_ok=True)

os.environ["APP_ENVIRONMENT"] = "test"
os.environ["APP_DATABASE_URL"] = f"sqlite:///{_db_path.as_posix()}"
os.environ["APP_ENCRYPTION_KEY"] = "test-encryption-key"
os.environ["APP_ADMIN_API_KEY"] = "test-admin-key"
