import asyncio
import logging
import os
import sqlite3
import urllib.request
import json
from contextlib import asynccontextmanager
from datetime import date, datetime, time, timedelta, timezone
from enum import Enum
from typing import Annotated, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger("lil-subtracker")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

DB_PATH = os.getenv("DB_PATH", "./subs.db")
EXPIRING_WINDOW_DAYS = 7
USD_TO_IDR_FALLBACK = 17000.0
FX_USER_AGENT = "lil-subtracker/1.0 (+https://github.com)"
FX_PROVIDERS = [
  {
    "name": "open.er-api",
    "url": "https://open.er-api.com/v6/latest/USD",
    "pick": lambda body: body.get("rates", {}).get("IDR"),
  },
  {
    "name": "frankfurter",
    "url": "https://api.frankfurter.dev/v1/latest?base=USD&symbols=IDR",
    "pick": lambda body: body.get("rates", {}).get("IDR"),
  },
]
FX_STARTUP_RETRIES = 3
FX_STARTUP_BACKOFF_SECONDS = 2.0
FX_RETRY_AFTER_FAILURE_SECONDS = 600.0

CYCLE_MONTHLY_MULTIPLIER: dict[str, float] = {
  "daily": 30.0,
  "weekly": 4.33,
  "monthly": 1.0,
  "quarterly": 1.0 / 3.0,
  "annually": 1.0 / 12.0,
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS subscriptions (
  id                   INTEGER PRIMARY KEY AUTOINCREMENT,
  name                 TEXT    NOT NULL,
  owner                TEXT    NOT NULL,
  renewal_date         TEXT    NOT NULL,
  cost                 REAL    NOT NULL,
  currency             TEXT    NOT NULL DEFAULT 'IDR' CHECK (currency IN ('IDR','USD')),
  status               TEXT    NOT NULL DEFAULT 'active' CHECK (status IN ('active','expired','cancelled')),
  cancelled_date       TEXT,
  last_payment_date    TEXT,
  last_payment_amount  REAL,
  billing_cycle        TEXT    CHECK (billing_cycle IN ('daily','weekly','monthly','quarterly','annually') OR billing_cycle IS NULL),
  notes                TEXT,
  created_at           TEXT    NOT NULL,
  updated_at           TEXT    NOT NULL
) STRICT;
"""

API_DESCRIPTION = """
Personal subscription tracker.

## Status model

- Server stores three statuses: `active`, `expired`, `cancelled`.
- Status is re-derived from `renewal_date` on every write (POST/PUT/PAY).
- `expiring_soon` is a derived flag, not a stored status. Computed from active subs renewing within 7 days.

## Status transitions

- New subscriptions land at `active` or `expired` depending on `renewal_date` vs today.
- Daily cron (00:00) re-runs the same derivation as a safety net.
- PUT lets the client toggle between `active` and `cancelled`. Setting `expired` from the client is rejected.
- POST `/subscriptions/{id}/pay` records a payment, sets a new `renewal_date`, updates `cost` to the paid amount,
  and re-activates the subscription if it was `expired` or `cancelled`.
- POST `/subscriptions/{id}/cancel` cancels a subscription with a given cancelled date.

## Billing cycle

Optional metadata: `daily`, `weekly`, `monthly`, `quarterly`, `annually`, or null.
Used by `/dashboard` to estimate monthly spend. Does not affect statuses.

## Currency

Stored in IDR or USD. The dashboard's monthly estimate normalizes USD to IDR
using a live rate fetched from open.er-api.com (cached, refreshed daily, falls back to 16400).
"""

tags_metadata = [
  {"name": "subscriptions", "description": "CRUD on subscription records."},
  {"name": "actions", "description": "Pay and cancel actions on a subscription."},
  {"name": "dashboard", "description": "Aggregate counts and estimates for the dashboard view."},
  {"name": "system", "description": "Health and infrastructure endpoints."},
]

class Status(str, Enum):
  active = "active"
  expired = "expired"
  cancelled = "cancelled"

class StatusFilter(str, Enum):
  all = "all"
  active = "active"
  expiring_soon = "expiring_soon"
  expired = "expired"
  cancelled = "cancelled"

class Currency(str, Enum):
  IDR = "IDR"
  USD = "USD"

class BillingCycle(str, Enum):
  daily = "daily"
  weekly = "weekly"
  monthly = "monthly"
  quarterly = "quarterly"
  annually = "annually"

class SortField(str, Enum):
  renewal_date = "renewal_date"
  cost = "cost"
  name = "name"
  created_at = "created_at"
  updated_at = "updated_at"

class SortOrder(str, Enum):
  asc = "asc"
  desc = "desc"

class UpdateStatus(str, Enum):
  active = "active"
  cancelled = "cancelled"

def connect() -> sqlite3.Connection:
  conn = sqlite3.connect(DB_PATH, check_same_thread=False)
  conn.row_factory = sqlite3.Row
  conn.execute("PRAGMA journal_mode = WAL;")
  conn.execute("PRAGMA foreign_keys = ON;")
  conn.execute("PRAGMA busy_timeout = 5000;")
  conn.execute("PRAGMA synchronous = NORMAL;")
  return conn

def migrate(conn: sqlite3.Connection) -> None:
  existing = conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table' AND name='subscriptions'"
  ).fetchone()
  if existing:
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(subscriptions)").fetchall()}
    if "monthly_cost" in cols and "cost" not in cols:
      conn.execute("ALTER TABLE subscriptions RENAME COLUMN monthly_cost TO cost;")
      conn.commit()
  conn.executescript(SCHEMA)
  cols = {row["name"] for row in conn.execute("PRAGMA table_info(subscriptions)").fetchall()}
  if "last_payment_date" not in cols:
    conn.execute("ALTER TABLE subscriptions ADD COLUMN last_payment_date TEXT;")
  if "last_payment_amount" not in cols:
    conn.execute("ALTER TABLE subscriptions ADD COLUMN last_payment_amount REAL;")
  if "billing_cycle" not in cols:
    conn.execute("ALTER TABLE subscriptions ADD COLUMN billing_cycle TEXT;")
  conn.commit()

def now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()

def today_str() -> str:
  return date.today().isoformat()

def derive_status(renewal_date: str, current_status: Optional[str] = None) -> str:
  if current_status == Status.cancelled.value:
    return Status.cancelled.value
  try:
    rd = date.fromisoformat(renewal_date)
  except ValueError:
    return Status.active.value
  return Status.expired.value if rd < date.today() else Status.active.value

class FxCache:
  def __init__(self) -> None:
    self.usd_to_idr: float = USD_TO_IDR_FALLBACK
    self.fetched_at: Optional[datetime] = None
    self.source: Optional[str] = None

  def _try_provider(self, provider: dict) -> Optional[float]:
    req = urllib.request.Request(provider["url"], headers={"User-Agent": FX_USER_AGENT})
    with urllib.request.urlopen(req, timeout=8) as r:
      if r.status >= 400:
        raise RuntimeError(f"HTTP {r.status}")
      body = json.loads(r.read().decode())
    idr = provider["pick"](body)
    if isinstance(idr, (int, float)) and idr > 0:
      return float(idr)
    raise ValueError(f"no usable IDR rate in body: {body}")

  def refresh(self) -> bool:
    for provider in FX_PROVIDERS:
      try:
        rate = self._try_provider(provider)
        if rate is not None:
          self.usd_to_idr = rate
          self.fetched_at = datetime.now(timezone.utc)
          self.source = provider["name"]
          logger.info("fx refreshed via %s: 1 USD = %.2f IDR", provider["name"], rate)
          return True
      except Exception as e:
        logger.warning("fx provider %s failed: %s", provider["name"], e)
    logger.error("fx refresh: all providers failed; keeping rate %.2f", self.usd_to_idr)
    return False

  async def refresh_with_startup_retry(self) -> None:
    delay = FX_STARTUP_BACKOFF_SECONDS
    for attempt in range(1, FX_STARTUP_RETRIES + 1):
      if self.refresh():
        return
      if attempt == FX_STARTUP_RETRIES:
        return
      logger.info("fx startup attempt %d failed; retrying in %.0fs", attempt, delay)
      await asyncio.sleep(delay)
      delay *= 2

fx = FxCache()

def expire_past_due(conn: sqlite3.Connection) -> None:
  conn.execute(
    "UPDATE subscriptions SET status='expired', updated_at=? "
    "WHERE status='active' AND renewal_date < ?",
    (now_iso(), today_str()),
  )
  conn.commit()

async def daily_cron(conn: sqlite3.Connection) -> None:
  while True:
    now = datetime.now()
    tomorrow = datetime.combine(now.date() + timedelta(days=1), time.min)
    await asyncio.sleep((tomorrow - now).total_seconds())
    try:
      expire_past_due(conn)
    except Exception:
      logger.exception("daily cron: expire sweep failed")
    ok = fx.refresh()
    if not ok:
      logger.info("fx refresh failed; will retry in %.0fs", FX_RETRY_AFTER_FAILURE_SECONDS)
      await asyncio.sleep(FX_RETRY_AFTER_FAILURE_SECONDS)
      fx.refresh()

@asynccontextmanager
async def lifespan(app: FastAPI):
  conn = connect()
  migrate(conn)
  expire_past_due(conn)
  await fx.refresh_with_startup_retry()
  task = asyncio.create_task(daily_cron(conn))
  app.state.db = conn
  try:
    yield
  finally:
    task.cancel()
    conn.close()

app = FastAPI(
  title="lil-subtracker",
  description=API_DESCRIPTION,
  version="0.4.0",
  openapi_tags=tags_metadata,
  lifespan=lifespan,
)

app.add_middleware(
  CORSMiddleware,
  allow_origins=["*"],
  allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
  allow_headers=["Content-Type"],
)

def get_db():
  conn = connect()
  try:
    yield conn
  finally:
    conn.close()

def _validate_iso_date(value: str, field: str) -> str:
  try:
    date.fromisoformat(value)
  except ValueError:
    raise HTTPException(400, f"{field} must be YYYY-MM-DD")
  return value

class SubscriptionIn(BaseModel):
  name: str = Field(min_length=1, description="Tool or application name.", examples=["Notion"])
  owner: str = Field(min_length=1, description="Owner of the subscription.", examples=["Engineering"])
  renewal_date: str = Field(description="Next renewal date in YYYY-MM-DD.", examples=["2026-07-15"])
  cost: float = Field(ge=0, description="Cost in the given currency.", examples=[150000])
  currency: Currency = Field(default=Currency.IDR, description="IDR or USD.")
  billing_cycle: Optional[BillingCycle] = Field(
    default=None,
    description="Optional billing-cycle tag. Used for the dashboard's monthly estimate.",
    examples=["monthly"],
  )
  last_payment_date: Optional[str] = Field(
    default=None,
    description="Optional. Date of the most recent payment, YYYY-MM-DD.",
    examples=["2026-06-15"],
  )
  notes: Optional[str] = Field(default=None, description="Free-form notes.", examples=["Team plan, 10 seats"])

  @field_validator("renewal_date")
  @classmethod
  def _renewal_date_valid(cls, v: str) -> str:
    return _validate_iso_date(v, "renewal_date")

  @field_validator("last_payment_date")
  @classmethod
  def _last_payment_valid(cls, v: Optional[str]) -> Optional[str]:
    if v is None or v == "":
      return None
    return _validate_iso_date(v, "last_payment_date")

class SubscriptionUpdate(SubscriptionIn):
  status: UpdateStatus = Field(description="Client can only set 'active' or 'cancelled'.", examples=["active"])
  cancelled_date: Optional[str] = Field(
    default=None,
    description="Required when status is 'cancelled', YYYY-MM-DD.",
    examples=["2026-06-27"],
  )

  @field_validator("cancelled_date")
  @classmethod
  def _cancelled_date_valid(cls, v: Optional[str]) -> Optional[str]:
    if v is None:
      return v
    return _validate_iso_date(v, "cancelled_date")

class PayAction(BaseModel):
  payment_date: str = Field(description="Date the payment was made, YYYY-MM-DD.", examples=["2026-06-27"])
  new_renewal_date: str = Field(description="Next renewal date after this payment, YYYY-MM-DD.", examples=["2026-07-27"])
  amount_paid: float = Field(
    ge=0,
    description=(
      "Amount actually paid. Becomes the subscription's new `cost`, "
      "and is stored as `last_payment_amount`."
    ),
    examples=[150000],
  )

  @field_validator("payment_date", "new_renewal_date")
  @classmethod
  def _dates_valid(cls, v: str) -> str:
    return _validate_iso_date(v, "date")

class CancelAction(BaseModel):
  cancelled_date: str = Field(description="Date the subscription was cancelled, YYYY-MM-DD.", examples=["2026-06-27"])

  @field_validator("cancelled_date")
  @classmethod
  def _cancelled_valid(cls, v: str) -> str:
    return _validate_iso_date(v, "cancelled_date")

class Subscription(BaseModel):
  id: int
  name: str
  owner: str
  renewal_date: str
  cost: float
  currency: Currency
  status: Status
  cancelled_date: Optional[str]
  last_payment_date: Optional[str]
  last_payment_amount: Optional[float]
  billing_cycle: Optional[BillingCycle]
  notes: Optional[str]
  created_at: str
  updated_at: str

class DashboardCounts(BaseModel):
  total: int
  active: int
  expiring_soon: int = Field(description="Active subs with renewal_date within the next 7 days.")
  expired: int
  cancelled: int
  monthly_estimate_idr: float = Field(
    description=(
      "Estimated monthly spend in IDR if all active subs are maintained. "
      "Costs are normalized by `billing_cycle` (daily x 30, weekly x 4.33, monthly x 1, "
      "quarterly / 3, annually / 12, null = monthly). USD converted to IDR via live rate."
    )
  )
  usd_to_idr: float = Field(description="USD to IDR rate used for the estimate.")
  fx_fetched_at: Optional[str] = Field(description="When the FX rate was last refreshed (ISO).")

def row_to_sub(row: sqlite3.Row) -> Subscription:
  return Subscription(**dict(row))

@app.get("/", include_in_schema=False)
def root():
  return RedirectResponse(url="/docs")

@app.post(
  "/api/fx/refresh",
  tags=["system"],
  summary="Refresh FX rate now",
  description="Force a USD to IDR rate refresh from the upstream providers.",
)
def fx_refresh():
  ok = fx.refresh()
  return {
    "ok": ok,
    "usd_to_idr": fx.usd_to_idr,
    "source": fx.source,
    "fetched_at": fx.fetched_at.isoformat() if fx.fetched_at else None,
  }

@app.get(
  "/api/health",
  tags=["system"],
  summary="Liveness check",
  description="Returns 200 with `{\"ok\": true}` if the server is up.",
)
def health():
  return {"ok": True}

@app.get(
  "/api/subscriptions",
  response_model=list[Subscription],
  tags=["subscriptions"],
  summary="List subscriptions (with filters)",
  description=(
    "Returns all subscriptions matching the optional filters. "
    "Filtering, sorting, and search happen server-side. "
    "Pass `status=expiring_soon` to fetch active subs renewing within the next 7 days."
  ),
)
def list_subs(
  db: sqlite3.Connection = Depends(get_db),
  q: Annotated[Optional[str], Query(description="Search in name, owner, notes (case-insensitive).", examples=["notion"])] = None,
  status: Annotated[StatusFilter, Query(description="Filter by status. `expiring_soon` is derived (active + renewal within 7 days).")] = StatusFilter.all,
  currency: Annotated[Optional[Currency], Query(description="Filter by currency.")] = None,
  billing_cycle: Annotated[Optional[BillingCycle], Query(description="Filter by billing cycle.")] = None,
  sort: Annotated[SortField, Query(description="Field to sort by.")] = SortField.renewal_date,
  order: Annotated[SortOrder, Query(description="Sort direction.")] = SortOrder.asc,
):
  where: list[str] = []
  params: list = []

  if q:
    where.append("(LOWER(name) LIKE ? OR LOWER(owner) LIKE ? OR LOWER(COALESCE(notes,'')) LIKE ?)")
    needle = f"%{q.lower()}%"
    params.extend([needle, needle, needle])

  if status == StatusFilter.expiring_soon:
    today = date.today()
    window_end = (today + timedelta(days=EXPIRING_WINDOW_DAYS)).isoformat()
    where.append("status = 'active' AND renewal_date >= ? AND renewal_date <= ?")
    params.extend([today.isoformat(), window_end])
  elif status != StatusFilter.all:
    where.append("status = ?")
    params.append(status.value)

  if currency is not None:
    where.append("currency = ?")
    params.append(currency.value)

  if billing_cycle is not None:
    where.append("billing_cycle = ?")
    params.append(billing_cycle.value)

  sql = "SELECT * FROM subscriptions"
  if where:
    sql += " WHERE " + " AND ".join(where)
  sql += f" ORDER BY (status = 'cancelled'), {sort.value} {order.value.upper()}, id ASC"

  rows = db.execute(sql, params).fetchall()
  return [row_to_sub(r) for r in rows]

@app.get(
  "/api/subscriptions/{sub_id}",
  response_model=Subscription,
  tags=["subscriptions"],
  summary="Get one subscription",
  responses={404: {"description": "Subscription not found."}},
)
def get_sub(sub_id: int, db: sqlite3.Connection = Depends(get_db)):
  row = db.execute("SELECT * FROM subscriptions WHERE id=?", (sub_id,)).fetchone()
  if not row:
    raise HTTPException(404, "not found")
  return row_to_sub(row)

@app.post(
  "/api/subscriptions",
  response_model=Subscription,
  status_code=201,
  tags=["subscriptions"],
  summary="Create a subscription",
  description="Creates a subscription. Status is derived from `renewal_date` vs today.",
)
def create_sub(payload: SubscriptionIn, db: sqlite3.Connection = Depends(get_db)):
  now = now_iso()
  status = derive_status(payload.renewal_date)
  cur = db.execute(
    "INSERT INTO subscriptions (name, owner, renewal_date, cost, currency, status, cancelled_date, last_payment_date, last_payment_amount, billing_cycle, notes, created_at, updated_at) "
    "VALUES (?, ?, ?, ?, ?, ?, NULL, ?, NULL, ?, ?, ?, ?)",
    (
      payload.name,
      payload.owner,
      payload.renewal_date,
      payload.cost,
      payload.currency.value,
      status,
      payload.last_payment_date,
      payload.billing_cycle.value if payload.billing_cycle else None,
      payload.notes,
      now,
      now,
    ),
  )
  db.commit()
  return get_sub(cur.lastrowid, db)

@app.put(
  "/api/subscriptions/{sub_id}",
  response_model=Subscription,
  tags=["subscriptions"],
  summary="Update a subscription",
  description=(
    "Full replacement. Status may only be set to `active` or `cancelled` by the client. "
    "If set to `active`, the server may immediately re-derive it to `expired` based on `renewal_date`. "
    "When `cancelled`, `cancelled_date` is required. "
    "When switched back to `active`, `cancelled_date` is cleared."
  ),
  responses={
    400: {"description": "Validation failed."},
    404: {"description": "Subscription not found."},
  },
)
def update_sub(sub_id: int, payload: SubscriptionUpdate, db: sqlite3.Connection = Depends(get_db)):
  if payload.status == UpdateStatus.cancelled:
    if not payload.cancelled_date:
      raise HTTPException(400, "cancelled_date is required when status is cancelled")
    cancelled_date: Optional[str] = payload.cancelled_date
    final_status = Status.cancelled.value
  else:
    cancelled_date = None
    final_status = derive_status(payload.renewal_date)

  cur = db.execute(
    "UPDATE subscriptions SET name=?, owner=?, renewal_date=?, cost=?, currency=?, status=?, cancelled_date=?, last_payment_date=?, billing_cycle=?, notes=?, updated_at=? "
    "WHERE id=?",
    (
      payload.name,
      payload.owner,
      payload.renewal_date,
      payload.cost,
      payload.currency.value,
      final_status,
      cancelled_date,
      payload.last_payment_date,
      payload.billing_cycle.value if payload.billing_cycle else None,
      payload.notes,
      now_iso(),
      sub_id,
    ),
  )
  db.commit()
  if cur.rowcount == 0:
    raise HTTPException(404, "not found")
  return get_sub(sub_id, db)

@app.post(
  "/api/subscriptions/{sub_id}/pay",
  response_model=Subscription,
  tags=["actions"],
  summary="Record a payment",
  description=(
    "Records a payment date and amount, updates `cost` to that amount, sets the next renewal date, "
    "and re-activates if it was `expired` or `cancelled` (clears `cancelled_date`). "
    "Final status is then derived from the new `renewal_date` vs today."
  ),
  responses={404: {"description": "Subscription not found."}},
)
def pay_sub(sub_id: int, payload: PayAction, db: sqlite3.Connection = Depends(get_db)):
  status = derive_status(payload.new_renewal_date)
  cur = db.execute(
    "UPDATE subscriptions SET last_payment_date=?, last_payment_amount=?, cost=?, renewal_date=?, status=?, cancelled_date=NULL, updated_at=? "
    "WHERE id=?",
    (payload.payment_date, payload.amount_paid, payload.amount_paid, payload.new_renewal_date, status, now_iso(), sub_id),
  )
  db.commit()
  if cur.rowcount == 0:
    raise HTTPException(404, "not found")
  return get_sub(sub_id, db)

@app.post(
  "/api/subscriptions/{sub_id}/cancel",
  response_model=Subscription,
  tags=["actions"],
  summary="Cancel a subscription",
  description="Sets status to `cancelled` and records the cancelled date.",
  responses={404: {"description": "Subscription not found."}},
)
def cancel_sub(sub_id: int, payload: CancelAction, db: sqlite3.Connection = Depends(get_db)):
  cur = db.execute(
    "UPDATE subscriptions SET status='cancelled', cancelled_date=?, updated_at=? WHERE id=?",
    (payload.cancelled_date, now_iso(), sub_id),
  )
  db.commit()
  if cur.rowcount == 0:
    raise HTTPException(404, "not found")
  return get_sub(sub_id, db)

@app.delete(
  "/api/subscriptions/{sub_id}",
  status_code=204,
  tags=["subscriptions"],
  summary="Delete a subscription",
  description="Hard delete. No soft-delete or audit trail.",
  responses={404: {"description": "Subscription not found."}},
)
def delete_sub(sub_id: int, db: sqlite3.Connection = Depends(get_db)):
  cur = db.execute("DELETE FROM subscriptions WHERE id=?", (sub_id,))
  db.commit()
  if cur.rowcount == 0:
    raise HTTPException(404, "not found")

@app.get(
  "/api/dashboard",
  response_model=DashboardCounts,
  tags=["dashboard"],
  summary="Aggregate counts and monthly estimate",
  description=(
    "Global counts and an estimated monthly spend (IDR) across active subs. "
    "Cost normalization by billing cycle: daily x 30, weekly x 4.33, monthly x 1, "
    "quarterly / 3, annually / 12, null = monthly. "
    "USD costs are converted to IDR using a live rate cached on the server."
  ),
)
def dashboard(db: sqlite3.Connection = Depends(get_db)):
  total = db.execute("SELECT COUNT(*) FROM subscriptions").fetchone()[0]
  active = db.execute("SELECT COUNT(*) FROM subscriptions WHERE status='active'").fetchone()[0]
  expired = db.execute("SELECT COUNT(*) FROM subscriptions WHERE status='expired'").fetchone()[0]
  cancelled = db.execute("SELECT COUNT(*) FROM subscriptions WHERE status='cancelled'").fetchone()[0]
  window_end = (date.today() + timedelta(days=EXPIRING_WINDOW_DAYS)).isoformat()
  expiring = db.execute(
    "SELECT COUNT(*) FROM subscriptions "
    "WHERE status='active' AND renewal_date >= ? AND renewal_date <= ?",
    (today_str(), window_end),
  ).fetchone()[0]

  rows = db.execute(
    "SELECT cost, currency, billing_cycle FROM subscriptions WHERE status='active'"
  ).fetchall()
  monthly = 0.0
  for r in rows:
    cost = float(r["cost"])
    if r["currency"] == "USD":
      cost *= fx.usd_to_idr
    multiplier = CYCLE_MONTHLY_MULTIPLIER.get(r["billing_cycle"], 1.0)
    monthly += cost * multiplier

  return DashboardCounts(
    total=total,
    active=active,
    expiring_soon=expiring,
    expired=expired,
    cancelled=cancelled,
    monthly_estimate_idr=round(monthly, 2),
    usd_to_idr=fx.usd_to_idr,
    fx_fetched_at=fx.fetched_at.isoformat() if fx.fetched_at else None,
  )
