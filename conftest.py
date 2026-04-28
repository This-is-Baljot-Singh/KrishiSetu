"""
Pytest configuration and fixtures for KrishiSetu.

Provides common test fixtures and configuration for the test suite.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """
    Provide a TestClient for FastAPI testing.

    Yields:
        TestClient: FastAPI test client.
    """
    return TestClient(app)


@pytest.fixture(autouse=True)
def setup_teardown():
    """
    Setup and teardown for each test.

    Use this fixture for any global test setup/teardown logic.
    """
    # Setup
    yield
    # Teardown
