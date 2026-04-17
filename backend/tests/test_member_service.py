"""Tests for MemberService business logic."""

import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone

from app.models.member import Member
from app.services.member_service import MemberService
from app.services.exceptions import (
    AlreadyExistsError,
    NotFoundError,
    ValidationError,
)


def _make_member(**overrides) -> Member:
    defaults = dict(
        id=1,
        name="Jane Doe",
        email="jane@example.com",
        phone="555-0100",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    defaults.update(overrides)
    member = MagicMock(spec=Member)
    for k, v in defaults.items():
        setattr(member, k, v)
    return member


class TestCreateMember:
    def test_creates_member_with_valid_input(self, mock_session):
        svc = MemberService(mock_session)
        with patch.object(svc.repo, "get_by_email", return_value=None), \
             patch.object(svc.repo, "create", return_value=_make_member()):
            member = svc.create_member(name="Jane Doe", email="jane@example.com")
            assert member.name == "Jane Doe"
            svc.repo.create.assert_called_once()

    def test_rejects_empty_name(self, mock_session):
        svc = MemberService(mock_session)
        with pytest.raises(ValidationError, match="Name is required"):
            svc.create_member(name="", email="jane@example.com")

    def test_rejects_empty_email(self, mock_session):
        svc = MemberService(mock_session)
        with pytest.raises(ValidationError, match="Email is required"):
            svc.create_member(name="Jane", email="")

    def test_rejects_invalid_email(self, mock_session):
        svc = MemberService(mock_session)
        with pytest.raises(ValidationError, match="not a valid email"):
            svc.create_member(name="Jane", email="not-an-email")

    def test_rejects_duplicate_email(self, mock_session):
        existing = _make_member(id=99)
        svc = MemberService(mock_session)
        with patch.object(svc.repo, "get_by_email", return_value=existing):
            with pytest.raises(AlreadyExistsError, match="already exists"):
                svc.create_member(name="Jane", email="jane@example.com")


class TestGetMember:
    def test_returns_member_when_found(self, mock_session):
        member = _make_member()
        svc = MemberService(mock_session)
        with patch.object(svc.repo, "get_by_id", return_value=member):
            result = svc.get_member(1)
            assert result.email == "jane@example.com"

    def test_raises_not_found(self, mock_session):
        svc = MemberService(mock_session)
        with patch.object(svc.repo, "get_by_id", return_value=None):
            with pytest.raises(NotFoundError):
                svc.get_member(999)


class TestUpdateMember:
    def test_rejects_duplicate_email_on_update(self, mock_session):
        member = _make_member(id=1, email="jane@example.com")
        other = _make_member(id=2, email="taken@example.com")
        svc = MemberService(mock_session)
        with patch.object(svc.repo, "get_by_id", return_value=member), \
             patch.object(svc.repo, "get_by_email", return_value=other):
            with pytest.raises(AlreadyExistsError):
                svc.update_member(member_id=1, email="taken@example.com")
