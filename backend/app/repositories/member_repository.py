from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.member import Member


class MemberRepository:
    """Data access layer for members."""

    def __init__(self, session: Session):
        self.session = session

    def create(self, name: str, email: str,
               phone: str | None = None) -> Member:
        """Create a new member. Flush to get the auto-generated ID without committing."""
        member = Member(
            name=name,
            email=email,
            phone=phone or None,
        )
        self.session.add(member)
        self.session.flush()
        return member

    def get_by_id(self, member_id: int) -> Member | None:
        return self.session.get(Member, member_id)

    def get_by_email(self, email: str) -> Member | None:
        return (
            self.session.query(Member)
            .filter(Member.email == email)
            .first()
        )

    def update(self, member: Member, **fields) -> Member:
        """Update only provided fields; skip None values and invalid attributes."""
        for key, value in fields.items():
            if hasattr(member, key) and value is not None:
                setattr(member, key, value)
        self.session.flush()
        return member

    def list_members(self, cursor: int = 0, page_size: int = 20,
                     search: str | None = None) -> list[Member]:
        """List members with cursor-based pagination and optional search.

        Cursor is the ID of the last item from the previous page.
        """
        query = self.session.query(Member)

        # Keyset pagination: fetch the next set of IDs after cursor
        if cursor > 0:
            query = query.filter(Member.id > cursor)

        # Case-insensitive search on name and email
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(Member.name.ilike(pattern), Member.email.ilike(pattern))
            )

        return query.order_by(Member.id).limit(page_size).all()
