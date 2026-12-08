import enum
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Column, Date, DateTime, ForeignKey, Numeric, String, Table, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Role(str, enum.Enum):
    manager = "manager"
    rep = "rep"


class Stage(str, enum.Enum):
    new = "New"
    qualified = "Qualified"
    proposal = "Proposal"
    negotiation = "Negotiation"
    won = "Won"
    lost = "Lost"


STAGE_PROBABILITY = {
    Stage.new: Decimal("0.10"),
    Stage.qualified: Decimal("0.25"),
    Stage.proposal: Decimal("0.50"),
    Stage.negotiation: Decimal("0.75"),
    Stage.won: Decimal("1.00"),
    Stage.lost: Decimal("0.00"),
}

deal_collaborators = Table(
    "deal_collaborators",
    Base.metadata,
    Column("deal_id", String(36), ForeignKey("deals.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(String(20), default=Role.rep)

    owned_companies: Mapped[list["Company"]] = relationship(back_populates="owner")
    owned_deals: Mapped[list["Deal"]] = relationship(back_populates="owner", foreign_keys="Deal.owner_id")
    collaborating_deals: Mapped[list["Deal"]] = relationship(
        secondary=deal_collaborators, back_populates="collaborators"
    )


class Company(Base):
    __tablename__ = "companies"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), index=True)
    industry: Mapped[str] = mapped_column(String(255))
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    archived: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    owner: Mapped[User] = relationship(back_populates="owned_companies")
    deals: Mapped[list["Deal"]] = relationship(back_populates="company", cascade="all")


class Deal(Base):
    __tablename__ = "deals"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(255), index=True)
    value: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    expected_close_date: Mapped[date] = mapped_column(Date)
    close_date_changed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    stage: Mapped[Stage] = mapped_column(String(20), default=Stage.new)
    closed_stage: Mapped[Stage | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company: Mapped[Company] = relationship(back_populates="deals")
    owner: Mapped[User] = relationship(back_populates="owned_deals", foreign_keys=[owner_id])
    collaborators: Mapped[list[User]] = relationship(
        secondary=deal_collaborators, back_populates="collaborating_deals"
    )
    history: Mapped[list["DealHistory"]] = relationship(back_populates="deal", cascade="all")


class DealHistory(Base):
    __tablename__ = "deal_history"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    deal_id: Mapped[str] = mapped_column(ForeignKey("deals.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(30))
    old_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    new_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    deal: Mapped[Deal] = relationship(back_populates="history")
    actor: Mapped[User] = relationship()


class AlertDismissal(Base):
    __tablename__ = "alert_dismissals"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    deal_id: Mapped[str] = mapped_column(ForeignKey("deals.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    dismissed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    dismissed_close_date: Mapped[date] = mapped_column(Date)

    __table_args__ = (UniqueConstraint("deal_id", "user_id", name="uq_alert_deal_user"),)
