from datetime import date
from decimal import Decimal
from pydantic import BaseModel


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str
    role: str = "rep"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str


class CompanyInput(BaseModel):
    name: str
    industry: str
    website: str | None = None
    owner_id: str


class DealInput(BaseModel):
    company_id: str
    title: str
    value: Decimal
    expected_close_date: date
    owner_id: str


class StageInput(BaseModel):
    stage: str
    reason: str | None = None


class ReassignInput(BaseModel):
    owner_id: str


class CollaboratorInput(BaseModel):
    user_id: str


class NoteInput(BaseModel):
    note: str


class BulkReassign(BaseModel):
    deal_ids: list[str]
    owner_id: str


class BulkAdvance(BaseModel):
    deal_ids: list[str]
