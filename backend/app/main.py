import base64
import csv
import hashlib
import hmac
import io
import json
import os
import secrets
from datetime import date, datetime, timedelta
from decimal import Decimal

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.models import (
    AlertDismissal,
    Base,
    Company,
    Deal,
    DealHistory,
    Role,
    STAGE_PROBABILITY,
    Stage,
    User,
    deal_collaborators,
)
from app.schemas import (
    BulkAdvance,
    BulkReassign,
    CollaboratorInput,
    CompanyInput,
    DealInput,
    LoginRequest,
    NoteInput,
    ReassignInput,
    RegisterRequest,
    StageInput,
)

SECRET = os.getenv("SECRET_KEY", "development-only-change-me")
STAGE_ORDER = [Stage.new.value, Stage.qualified.value, Stage.proposal.value, Stage.negotiation.value]

app = FastAPI(title="Sales CRM API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
if os.path.isdir(frontend_dir):
    app.mount("/app", StaticFiles(directory=frontend_dir, html=True), name="frontend")


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hashlib.sha256((salt + password).encode()).hexdigest(), digest)


def make_token(user_id: str) -> str:
    payload = base64.urlsafe_b64encode(
        json.dumps({"sub": user_id, "exp": int((datetime.utcnow() + timedelta(days=7)).timestamp())}).encode()
    ).decode().rstrip("=")
    sig = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def current_user(db: Session = Depends(get_db), authorization: str | None = None) -> User:
    # Kept as a FastAPI dependency-compatible function; header is injected manually below.
    return require_user(db, authorization)


def require_user(db: Session, authorization: str | None) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    token = authorization[7:]
    try:
        payload_part, sig = token.rsplit(".", 1)
        expected = hmac.new(SECRET.encode(), payload_part.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise ValueError()
        padding = "=" * (-len(payload_part) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_part + padding).decode())
        if payload["exp"] < datetime.utcnow().timestamp():
            raise ValueError()
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user = db.get(User, payload["sub"])
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User no longer exists")
    return user


from fastapi import Header


def get_current_user(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> User:
    return require_user(db, authorization)


def visible_company_ids(db: Session, user: User) -> list[str]:
    if user.role == Role.manager.value:
        return [row[0] for row in db.execute(select(Company.id)).all()]
    company_ids = {row[0] for row in db.execute(select(Company.id).where(Company.owner_id == user.id)).all()}
    for deal in db.execute(
        select(Deal).join(deal_collaborators, isouter=True).where(
            or_(Deal.owner_id == user.id, deal_collaborators.c.user_id == user.id)
        )
    ).scalars():
        company_ids.add(deal.company_id)
    return list(company_ids)


def can_see_deal(deal: Deal, user: User, db: Session) -> bool:
    if user.role == Role.manager.value:
        return True
    if deal.owner_id == user.id:
        return True
    return db.execute(select(deal_collaborators.c.user_id).where(
        deal_collaborators.c.deal_id == deal.id,
        deal_collaborators.c.user_id == user.id,
    ).limit(1)).first() is not None


def can_update_deal(deal: Deal, user: User, db: Session) -> bool:
    return can_see_deal(deal, user, db)


def add_history(db: Session, deal: Deal, actor: User, event_type: str,
                old_value: str | None = None, new_value: str | None = None,
                reason: str | None = None):
    db.add(DealHistory(
        deal_id=deal.id,
        event_type=event_type,
        old_value=old_value,
        new_value=new_value,
        reason=reason,
        actor_id=actor.id,
    ))


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    try:
        if db.scalar(select(User).limit(1)) is None:
            seed_users = [
                User(email="manager@salescrm.local", name="Morgan Manager", password_hash=hash_password("manager123"), role=Role.manager.value),
                User(email="rep@salescrm.local", name="Riley Rep", password_hash=hash_password("rep123"), role=Role.rep.value),
                User(email="rep2@salescrm.local", name="Casey Rep", password_hash=hash_password("rep123"), role=Role.rep.value),
            ]
            db.add_all(seed_users)
            db.flush()
            companies = [
                Company(name="Northwind Labs", industry="Technology", website="https://northwind.example", owner_id=seed_users[1].id),
                Company(name="Contoso Health", industry="Healthcare", website="https://contoso.example", owner_id=seed_users[2].id),
            ]
            db.add_all(companies)
            db.flush()
            deals = [
                Deal(company_id=companies[0].id, title="Northwind platform expansion", value=Decimal("125000"), expected_close_date=date.today() + timedelta(days=12), owner_id=seed_users[1].id, stage=Stage.qualified.value),
                Deal(company_id=companies[1].id, title="Contoso annual renewal", value=Decimal("84000"), expected_close_date=date.today() - timedelta(days=3), owner_id=seed_users[2].id, stage=Stage.negotiation.value),
                Deal(company_id=companies[0].id, title="Northwind implementation", value=Decimal("60000"), expected_close_date=date.today() - timedelta(days=15), owner_id=seed_users[1].id, stage=Stage.won.value, closed_stage=Stage.negotiation.value),
            ]
            db.add_all(deals)
            db.commit()
    finally:
        db.close()


@app.get("/")
def home():
    return {"message": "Sales CRM API is running", "docs": "/docs", "frontend": "/app"}


@app.post("/auth/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == payload.email.lower())):
        raise HTTPException(409, "Email is already registered")
    role = payload.role if payload.role in ("manager", "rep") else "rep"
    user = User(email=payload.email.lower(), name=payload.name,
                password_hash=hash_password(payload.password), role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"access_token": make_token(user.id), "token_type": "bearer", "user": user_response(user)}


@app.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"access_token": make_token(user.id), "token_type": "bearer", "user": user_response(user)}


def user_response(user: User):
    return {"id": user.id, "email": user.email, "name": user.name, "role": user.role}


@app.get("/auth/me")
def me(user: User = Depends(get_current_user)):
    return user_response(user)


@app.get("/users")
def users(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != Role.manager.value:
        raise HTTPException(403, "Only managers can list users")
    return [user_response(row) for row in db.scalars(select(User).order_by(User.name))]


@app.get("/companies")
def list_companies(include_archived: bool = False, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    ids = visible_company_ids(db, user)
    query = select(Company).where(Company.id.in_(ids))
    if not include_archived:
        query = query.where(Company.archived == False)
    return [_company_json(row) for row in db.scalars(query.order_by(Company.name))]


def _company_json(company: Company):
    return {
        "id": company.id, "name": company.name, "industry": company.industry,
        "website": company.website, "owner_id": company.owner_id, "archived": company.archived,
    }


@app.post("/companies", status_code=201)
def create_company(payload: CompanyInput, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    owner = db.get(User, payload.owner_id)
    if not owner or owner.role != Role.rep.value:
        raise HTTPException(400, "owner_id must identify a sales rep")
    company = Company(**payload.model_dump(), owner_id=payload.owner_id)
    db.add(company)
    db.commit()
    db.refresh(company)
    return _company_json(company)


@app.patch("/companies/{company_id}")
def edit_company(company_id: str, payload: CompanyInput, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    company = db.get(Company, company_id)
    if not company or company.id not in visible_company_ids(db, user):
        raise HTTPException(404, "Company not found")
    if user.role != Role.manager.value and company.owner_id != user.id:
        raise HTTPException(403, "Only the owner or a manager can edit this company")
    for field, value in payload.model_dump().items():
        setattr(company, field, value)
    db.commit()
    db.refresh(company)
    return _company_json(company)


@app.post("/companies/{company_id}/archive")
def archive_company(company_id: str, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(404, "Company not found")
    if user.role != Role.manager.value:
        raise HTTPException(403, "Only managers can archive companies")
    company.archived = True
    db.commit()
    return _company_json(company)


@app.post("/companies/{company_id}/restore")
def restore_company(company_id: str, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(404, "Company not found")
    if user.role != Role.manager.value:
        raise HTTPException(403, "Only managers can restore companies")
    company.archived = False
    db.commit()
    return _company_json(company)


def deal_json(deal: Deal, db: Session):
    probability = STAGE_PROBABILITY.get(Stage(deal.stage), Decimal("0"))
    return {
        "id": deal.id, "company_id": deal.company_id, "company_name": deal.company.name,
        "title": deal.title, "value": str(deal.value),
        "weighted_value": str((deal.value * probability).quantize(Decimal("0.01"))),
        "expected_close_date": deal.expected_close_date.isoformat(),
        "owner_id": deal.owner_id, "owner_name": deal.owner.name,
        "stage": deal.stage, "updated_at": deal.updated_at.isoformat(),
        "collaborators": [{"id": u.id, "name": u.name, "email": u.email} for u in deal.collaborators],
    }


@app.post("/deals", status_code=201)
def create_deal(payload: DealInput, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    company = db.get(Company, payload.company_id)
    if not company or company.id not in visible_company_ids(db, user):
        raise HTTPException(404, "Company not found")
    owner = db.get(User, payload.owner_id)
    if not owner or owner.role != Role.rep.value:
        raise HTTPException(400, "owner_id must identify a sales rep")
    if user.role != Role.manager.value and payload.owner_id != user.id and company.owner_id != user.id:
        raise HTTPException(403, "You cannot create a deal with this owner")
    deal = Deal(**payload.model_dump(), stage=Stage.new.value)
    db.add(deal)
    db.flush()
    add_history(db, deal, user, "created", new_value=deal.title)
    db.commit()
    db.refresh(deal)
    return deal_json(deal, db)


@app.get("/deals")
def list_deals(search: str | None = None, company_id: str | None = None,
               stage: str | None = None, owner_id: str | None = None,
               sort: str = "updated", page: int = 1, page_size: int = 20,
               db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    page = max(1, page)
    page_size = min(100, max(1, page_size))
    ids = visible_company_ids(db, user)
    query = select(Deal).join(Company).where(Company.id.in_(ids))
    if user.role != Role.manager.value:
        query = query.outerjoin(deal_collaborators, deal_collaborators.c.deal_id == Deal.id).where(
            or_(Deal.owner_id == user.id, deal_collaborators.c.user_id == user.id)
        )
    if search:
        term = f"%{search.lower()}%"
        query = query.where(or_(Deal.title.ilike(term), Company.name.ilike(term)))
    if company_id:
        query = query.where(Deal.company_id == company_id)
    if stage:
        query = query.where(Deal.stage == stage)
    if owner_id:
        query = query.where(Deal.owner_id == owner_id)
    count = len(db.scalars(query).all())
    if sort == "value":
        query = query.order_by(Deal.value.desc())
    elif sort == "close_date":
        query = query.order_by(Deal.expected_close_date.asc())
    else:
        query = query.order_by(Deal.updated_at.desc())
    rows = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [deal_json(row, db) for row in rows], "total": count,
            "page": page, "page_size": page_size}


@app.get("/companies/{company_id}/deals")
def company_deals(company_id: str, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    company = db.get(Company, company_id)
    if not company or company.id not in visible_company_ids(db, user):
        raise HTTPException(404, "Company not found")
    deals = db.scalars(select(Deal).where(Deal.company_id == company_id).order_by(Deal.updated_at.desc())).all()
    return [deal_json(deal, db) for deal in deals if can_see_deal(deal, user, db)]


@app.patch("/deals/{deal_id}")
def edit_deal(deal_id: str, payload: DealInput, db: Session = Depends(get_db),
              user: User = Depends(get_current_user)):
    deal = db.get(Deal, deal_id)
    if not deal or not can_update_deal(deal, user, db):
        raise HTTPException(404, "Deal not found")
    if deal.stage in (Stage.won.value, Stage.lost.value) and user.role != Role.manager.value:
        raise HTTPException(403, "Closed deals may only be reopened by a manager")
    old_date = deal.expected_close_date
    for field, value in payload.model_dump(exclude={"owner_id"}).items():
        setattr(deal, field, value)
    if payload.expected_close_date != old_date:
        deal.close_date_changed_at = datetime.utcnow()
    if payload.owner_id != deal.owner_id:
        if user.role != Role.manager.value and deal.owner_id != user.id:
            raise HTTPException(403, "Only a manager or the current owner can reassign")
        old_owner = deal.owner_id
        deal.owner_id = payload.owner_id
        add_history(db, deal, user, "owner_reassigned", old_owner, payload.owner_id)
    db.commit()
    db.refresh(deal)
    return deal_json(deal, db)


@app.delete("/deals/{deal_id}", status_code=204)
def delete_deal(deal_id: str, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    deal = db.get(Deal, deal_id)
    if not deal or not can_update_deal(deal, user, db):
        raise HTTPException(404, "Deal not found")
    db.delete(deal)
    db.commit()
    return None


@app.post("/deals/{deal_id}/stage")
def change_stage(deal_id: str, payload: StageInput, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    deal = db.get(Deal, deal_id)
    if not deal or not can_update_deal(deal, user, db):
        raise HTTPException(404, "Deal not found")
    if deal.stage in (Stage.won.value, Stage.lost.value):
        raise HTTPException(409, "This deal is closed. A sales manager must reopen it before stage changes.")
    old_stage = deal.stage
    if payload.stage not in (Stage.new.value, Stage.qualified.value, Stage.proposal.value,
                             Stage.negotiation.value, Stage.won.value, Stage.lost.value):
        raise HTTPException(400, f"Unknown stage: {payload.stage}")
    if payload.stage in (Stage.won.value, Stage.lost.value):
        if old_stage != Stage.negotiation.value:
            raise HTTPException(409, "A deal can only be marked Won or Lost from Negotiation.")
        deal.closed_stage = old_stage
        deal.stage = payload.stage
    else:
        if payload.stage in STAGE_ORDER:
            old_index = STAGE_ORDER.index(old_stage)
            new_index = STAGE_ORDER.index(payload.stage)
        else:
            raise HTTPException(409, "Use the open-stage lifecycle.")
        if new_index == old_index + 1:
            pass
        elif new_index == old_index - 1:
            if not payload.reason or not payload.reason.strip():
                raise HTTPException(409, "Moving backward one stage requires a recorded reason.")
        else:
            if new_index > old_index:
                raise HTTPException(409, "Cannot skip stages; advance exactly one stage at a time.")
            raise HTTPException(409, "Cannot move back more than one stage at a time.")
        deal.stage = payload.stage
    add_history(db, deal, user, "stage_changed", old_stage, deal.stage,
                payload.reason if payload.reason else None)
    db.commit()
    db.refresh(deal)
    return deal_json(deal, db)


@app.post("/deals/{deal_id}/reopen")
def reopen_deal(deal_id: str, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    deal = db.get(Deal, deal_id)
    if not deal:
        raise HTTPException(404, "Deal not found")
    if user.role != Role.manager.value:
        raise HTTPException(403, "Only sales managers can reopen closed deals")
    if deal.stage not in (Stage.won.value, Stage.lost.value):
        raise HTTPException(409, "Only closed deals can be reopened")
    old_stage = deal.stage
    restored = deal.closed_stage or Stage.negotiation.value
    deal.stage = restored
    deal.closed_stage = None
    add_history(db, deal, user, "deal_reopened", old_stage, restored)
    db.commit()
    db.refresh(deal)
    return deal_json(deal, db)


@app.post("/deals/{deal_id}/collaborators")
def add_collaborator(deal_id: str, payload: CollaboratorInput, db: Session = Depends(get_db),
                     user: User = Depends(get_current_user)):
    deal = db.get(Deal, deal_id)
    if not deal:
        raise HTTPException(404, "Deal not found")
    if user.role != Role.manager.value and deal.owner_id != user.id:
        raise HTTPException(403, "Only a manager or the deal owner can add collaborators")
    collaborator = db.get(User, payload.user_id)
    if not collaborator or collaborator.role != Role.rep.value:
        raise HTTPException(400, "Collaborator must be a sales rep")
    if collaborator not in deal.collaborators:
        deal.collaborators.append(collaborator)
        add_history(db, deal, user, "collaborator_added", new_value=collaborator.id)
        db.commit()
    db.refresh(deal)
    return deal_json(deal, db)


@app.delete("/deals/{deal_id}/collaborators/{user_id}")
def remove_collaborator(deal_id: str, user_id: str, db: Session = Depends(get_db),
                        user: User = Depends(get_current_user)):
    deal = db.get(Deal, deal_id)
    if not deal:
        raise HTTPException(404, "Deal not found")
    if user.role != Role.manager.value and deal.owner_id != user.id:
        raise HTTPException(403, "Only a manager or the deal owner can remove collaborators")
    collaborator = db.get(User, user_id)
    if collaborator in deal.collaborators:
        deal.collaborators.remove(collaborator)
        add_history(db, deal, user, "collaborator_removed", old_value=user_id)
        db.commit()
    db.refresh(deal)
    return deal_json(deal, db)


@app.post("/deals/{deal_id}/notes")
def add_note(deal_id: str, payload: NoteInput, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    deal = db.get(Deal, deal_id)
    if not deal or not can_update_deal(deal, user, db):
        raise HTTPException(404, "Deal not found")
    add_history(db, deal, user, "note", reason=payload.note)
    db.commit()
    return {"message": "Note added"}


@app.get("/deals/{deal_id}/history")
def deal_history(deal_id: str, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    deal = db.get(Deal, deal_id)
    if not deal or not can_see_deal(deal, user, db):
        raise HTTPException(404, "Deal not found")
    rows = db.scalars(select(DealHistory).where(DealHistory.deal_id == deal_id).order_by(DealHistory.created_at)).all()
    return [{
        "id": row.id, "event_type": row.event_type, "old_value": row.old_value,
        "new_value": row.new_value, "reason": row.reason,
        "actor": {"id": row.actor.id, "name": row.actor.name},
        "created_at": row.created_at.isoformat(),
    } for row in rows]


@app.post("/deals/bulk/reassign")
def bulk_reassign(payload: BulkReassign, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    if user.role != Role.manager.value:
        raise HTTPException(403, "Only sales managers can bulk reassign deals")
    owner = db.get(User, payload.owner_id)
    if not owner or owner.role != Role.rep.value:
        raise HTTPException(400, "New owner must be a sales rep")
    results = []
    for deal_id in payload.deal_ids:
        deal = db.get(Deal, deal_id)
        if not deal:
            results.append({"deal_id": deal_id, "success": False, "reason": "Deal not found"})
            continue
        old_owner = deal.owner_id
        deal.owner_id = payload.owner_id
        add_history(db, deal, user, "owner_reassigned", old_owner, payload.owner_id)
        results.append({"deal_id": deal_id, "success": True, "reason": None})
    db.commit()
    return {"results": results}


@app.post("/deals/bulk/advance")
def bulk_advance(payload: BulkAdvance, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    if user.role != Role.manager.value:
        raise HTTPException(403, "Only sales managers can bulk advance deals")
    results = []
    for deal_id in payload.deal_ids:
        deal = db.get(Deal, deal_id)
        if not deal:
            results.append({"deal_id": deal_id, "success": False, "reason": "Deal not found"})
            continue
        if deal.stage in (Stage.won.value, Stage.lost.value):
            results.append({"deal_id": deal_id, "success": False,
                            "reason": "Closed deal cannot advance; reopen it first"})
            continue
        if deal.stage == Stage.negotiation.value:
            results.append({"deal_id": deal_id, "success": False,
                            "reason": "Negotiation is closed with Won or Lost, not advanced"})
            continue
        old = deal.stage
        index = STAGE_ORDER.index(old)
        deal.stage = STAGE_ORDER[index + 1]
        add_history(db, deal, user, "stage_changed", old, deal.stage)
        results.append({"deal_id": deal_id, "success": True, "reason": None})
    db.commit()
    return {"results": results}


@app.get("/deals/export/csv")
def export_pipeline(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ids = visible_company_ids(db, user)
    deals = db.scalars(select(Deal).join(Company).where(
        Company.id.in_(ids),
        Deal.stage.not_in([Stage.won.value, Stage.lost.value]),
    ).order_by(Company.name, Deal.title)).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["deal", "company", "stage", "value", "stage_weighted_value"])
    for deal in deals:
        probability = STAGE_PROBABILITY[Stage(deal.stage)]
        writer.writerow([deal.title, deal.company.name, deal.stage, f"{deal.value:.2f}",
                         f"{(deal.value * probability):.2f}"])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=pipeline.csv"},
    )


@app.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ids = visible_company_ids(db, user)
    deals = db.scalars(select(Deal).join(Company).where(Company.id.in_(ids))).all()
    if user.role != Role.manager.value:
        deals = [d for d in deals if can_see_deal(d, user, db)]
    open_deals = [d for d in deals if d.stage not in (Stage.won.value, Stage.lost.value)]
    weighted = sum(
        (d.value * STAGE_PROBABILITY.get(Stage(d.stage), Decimal("0")) for d in open_deals),
        Decimal("0"),
    )
    month_start = date.today().replace(day=1)
    won_this_month = sum(1 for d in deals if d.stage == Stage.won.value and d.updated_at.date() >= month_start)
    lost_this_month = sum(1 for d in deals if d.stage == Stage.lost.value and d.updated_at.date() >= month_start)
    by_stage = {stage: 0 for stage in STAGE_ORDER}
    for deal in open_deals:
        if deal.stage in by_stage:
            by_stage[deal.stage] += 1
    owner_totals = {}
    for deal in open_deals:
        owner_totals[deal.owner.name] = owner_totals.get(deal.owner.name, 0) + 1

    weekly = []
    today = date.today()
    for weeks_ago in range(7, -1, -1):
        end = today - timedelta(days=7 * weeks_ago)
        start = end - timedelta(days=6)
        count = sum(
            1 for d in deals
            if d.stage == Stage.won.value
            and start <= d.updated_at.date() <= end
        )
        weekly.append({"week_start": start.isoformat(), "won": count})
    return {
        "open_deals": len(open_deals),
        "weighted_pipeline_value": str(weighted.quantize(Decimal("0.01"))),
        "won_this_month": won_this_month,
        "lost_this_month": lost_this_month,
        "by_stage": [{"stage": stage, "count": count} for stage, count in by_stage.items()],
        "by_owner": [{"owner": name, "count": count} for name, count in owner_totals.items()],
        "won_per_week": weekly,
    }


@app.get("/alerts")
def alerts(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ids = visible_company_ids(db, user)
    deals = db.scalars(select(Deal).join(Company).where(
        Company.id.in_(ids),
        Deal.stage.not_in([Stage.won.value, Stage.lost.value]),
        Deal.expected_close_date < date.today(),
    )).all()
    output = []
    for deal in deals:
        if not can_see_deal(deal, user, db):
            continue
        dismissal = db.scalar(select(AlertDismissal).where(
            AlertDismissal.deal_id == deal.id,
            AlertDismissal.user_id == user.id,
        ))
        if dismissal and deal.close_date_changed_at <= dismissal.dismissed_at:
            continue
        output.append({
            "deal_id": deal.id,
            "title": deal.title,
            "company_name": deal.company.name,
            "expected_close_date": deal.expected_close_date.isoformat(),
            "owner_name": deal.owner.name,
        })
    return {"items": output, "count": len(output)}


@app.post("/alerts/{deal_id}/dismiss")
def dismiss_alert(deal_id: str, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    deal = db.get(Deal, deal_id)
    if not deal:
        raise HTTPException(404, "Deal not found")
    if deal.owner_id != user.id and user.role != Role.manager.value:
        raise HTTPException(403, "Only the deal owner can dismiss this alert")
    dismissal = db.scalar(select(AlertDismissal).where(
        AlertDismissal.deal_id == deal.id,
        AlertDismissal.user_id == user.id,
    ))
    if dismissal:
        dismissal.dismissed_at = datetime.utcnow()
        dismissal.dismissed_close_date = deal.expected_close_date
    else:
        db.add(AlertDismissal(
            deal_id=deal.id,
            user_id=user.id,
            dismissed_close_date=deal.expected_close_date,
        ))
    db.commit()
    return {"message": "Alert dismissed"}
