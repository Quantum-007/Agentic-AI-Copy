import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("QUANTUM_REQUIRE_AUTH", "false")

from app.config import get_settings
from app.main import app
from app.store import store


@pytest.fixture(autouse=True)
def _reset_state():
    get_settings.cache_clear()
    store.reset()
    yield
    store.reset()
    get_settings.cache_clear()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def demo_headers():
    return {"Authorization": "Bearer qk_live_quantum_demo_console"}
