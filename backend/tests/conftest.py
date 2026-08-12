import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Configure test environment
os.environ["OPENROUTER_API_KEY"] = "test-key"
os.environ["MODEL"] = "google/gemini-2.0-flash-exp:free"
os.environ["DEBUG"] = "true"

pytest_plugins = ["pytest_asyncio"]