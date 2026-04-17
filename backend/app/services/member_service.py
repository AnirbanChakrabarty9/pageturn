from sqlalchemy.orm import Session

from app.models.member import Member
from app.repositories.member_repository import MemberRepository
from app.services.exceptions import (
    AlreadyExistsError,
    NotFoundError,
    ValidationError,
)


class MemberService:
    """Business logic for member operations."""

    def __init__(self, session: Session):
        self.repo = MemberRepository(session)

    def create_member(
        self, name: str, email: str, phone: str = ""
    ) -> Member:
        if not name or not name.strip():
            raise ValidationError("Name is required.")
        if not email or not email.strip():
            raise ValidationError("Email is required.")

        # Basic email format check
        email_clean = email.strip().lower()
        if "@" not in email_clean or "." not in email_clean.split("@")[-1]:
            raise ValidationError(f"'{email}' is not a valid email address.")

        existing = self.repo.get_by_email(email_clean)
        if existing:
            raise AlreadyExistsError(
                f"A member with email '{email_clean}' already exists (id={existing.id})."
            )

        return self.repo.create(
            name=name.strip(),
            email=email_clean,
            phone=phone.strip() if phone else None,
        )

    def update_member(
        self,
        member_id: int,
        name: str = "",
        email: str = "",
        phone: str = "",
        is_active: bool | None = None,
    ) -> Member:
        member = self.repo.get_by_id(member_id)
        if not member:
            raise NotFoundError(f"Member with id {member_id} not found.")

        fields = {}
        if name and name.strip():
            fields["name"] = name.strip()

        if email and email.strip():
            email_clean = email.strip().lower()
            if email_clean != member.email:
                existing = self.repo.get_by_email(email_clean)
                if existing and existing.id != member_id:
                    raise AlreadyExistsError(
                        f"Email '{email_clean}' is already used by another member."
                    )
                fields["email"] = email_clean

        if phone and phone.strip():
            fields["phone"] = phone.strip()

        if is_active is not None:
            fields["is_active"] = is_active

        return self.repo.update(member, **fields)

    def get_member(self, member_id: int) -> Member:
        member = self.repo.get_by_id(member_id)
        if not member:
            raise NotFoundError(f"Member with id {member_id} not found.")
        return member

    def list_members(
        self, cursor: int = 0, page_size: int = 20, search: str = ""
    ) -> list[Member]:
        size = min(page_size, 100) if page_size > 0 else 20
        return self.repo.list_members(
            cursor=cursor,
            page_size=size,
            search=search.strip() if search else None,
        )
