"""Shared test fixtures.

We mock the database session so tests run without PostgreSQL.
Service tests get a fake session with a mocked repository layer.
"""

import pytest
from unittest.mock import MagicMock

from sqlalchemy.orm import Session


@pytest.fixture
def mock_session():
    """Return a mocked SQLAlchemy session."""
    session = MagicMock(spec=Session)
    return session
