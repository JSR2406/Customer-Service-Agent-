import sys
import os
import tempfile
import atexit
import pytest

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Configure test environment
os.environ["OPENROUTER_API_KEY"] = "test-key"
os.environ["MODEL"] = "google/gemini-2.0-flash-exp:free"
os.environ["DEBUG"] = "true"
# Isolate TinyDB from a developer checkout or existing customer records.
_test_db = tempfile.TemporaryDirectory(prefix="sunstore-fixture-")
atexit.register(_test_db.cleanup)
os.environ["SUNSTORE_TEST_DB_PATH"] = os.path.join(_test_db.name, "inventory.json")
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_KEY"] = ""


@pytest.fixture(autouse=True)
def reject_external_llm(monkeypatch):
    async def blocked(*args, **kwargs):
        raise AssertionError("Test attempted external inference")
    monkeypatch.setattr("app.services.llm_service.call_llm", blocked)
    monkeypatch.setattr("app.services.agent_service.call_llm", blocked)


pytest_plugins = ["pytest_asyncio"]