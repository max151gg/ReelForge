"""Persistent cost reservations. Integer microdollars keep cap checks exact."""

import hashlib
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from pathlib import Path

PRICING_SOURCES = {
    "gpt-6.3-astra": "https://developers.openai.com/api/docs/models/gpt-6.3-astra",
    "gpt-5.4-mini": "https://developers.openai.com/api/docs/models/gpt-5.4-mini",
    "gpt-image-2.6-flare": "https://developers.openai.com/api/docs/models/gpt-image-2.6-flare",
    "tts-1": "https://developers.openai.com/api/docs/models/tts-1",
    "gen4.5": "https://docs.dev.runwayml.com/guides/pricing/",
    "Pexels": "https://www.pexels.com/api/documentation/",
}


class ProviderError(ValueError):
    """Safe to display. Provider response bodies may include private input."""


class BudgetError(ProviderError):
    """An operation exceeds the configured allowance."""


def data_root():
    return Path(os.environ.get("REELFORGE_DATA_DIR", "data")).resolve()


def micros(value):
    try:
        number = Decimal(str(value))
        if not number.is_finite() or not 0 <= number <= 1_000_000:
            raise ValueError
        return int((number * 1_000_000).to_integral_value(rounding=ROUND_CEILING))
    except (InvalidOperation, ValueError, TypeError) as error:
        raise ValueError("Cost limits must be finite, nonnegative USD amounts below one million.") from error


def limits(budget=None):
    caps = [micros(os.getenv(f"REELFORGE_MAX_{period}_USD", "0")) for period in ("JOB", "DAY", "MONTH")]
    if budget is not None:
        caps[0] = min(caps[0], micros(budget))
    return caps


def digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Ledger:
    def __init__(self, root=None):
        self.root = Path(root or data_root())
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "provider-costs.sqlite3"
        with closing(self.connect()) as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS operations (
                project TEXT, fingerprint TEXT, kind TEXT, created TEXT, state TEXT,
                ceiling INTEGER, amount INTEGER, result TEXT, usage TEXT, remote_id TEXT,
                PRIMARY KEY(project, fingerprint))""")

    def connect(self):
        con = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        con.row_factory = sqlite3.Row
        return con

    def reserve(self, project, key, kind, ceiling, budget=None):
        """Return cached success. A pending/ambiguous operation needs reconciliation."""
        ceiling = micros(ceiling)
        now = datetime.now(timezone.utc).isoformat()
        with closing(self.connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute("SELECT * FROM operations WHERE project=? AND fingerprint=?", (project, key)).fetchone()
            if existing and existing["state"] == "done":
                return json.loads(existing["result"])
            if existing and existing["state"] != "released":
                raise ProviderError("A previous provider call is pending or its charge is unknown. Check the provider ledger before retrying this operation.")
            for scope, value, limit, label in zip(("project=?", "substr(created,1,10)=?", "substr(created,1,7)=?"),
                                                   (project, now[:10], now[:7]), limits(budget),
                                                   ("project", "daily", "monthly"), strict=True):
                total = conn.execute("SELECT COALESCE(SUM(COALESCE(amount,ceiling)),0) FROM operations WHERE state!='released' AND " + scope, (value,)).fetchone()[0]
                if total + ceiling > limit:
                    raise BudgetError(f"The {label} USD limit cannot cover the next {kind} reservation (${ceiling/1e6:.4f}).")
            conn.execute("INSERT OR REPLACE INTO operations VALUES (?,?,?,?,?,?,?,?,?,?)",
                         (project, key, kind, now, "reserved", ceiling, None, None, None, None))
            conn.commit()
        return None

    def remote(self, project, key, task_id):
        with closing(self.connect()) as conn:
            conn.execute("UPDATE operations SET remote_id=? WHERE project=? AND fingerprint=?", (task_id, project, key))

    def finish(self, project, key, result, amount, usage):
        with closing(self.connect()) as conn:
            conn.execute("UPDATE operations SET state='done',result=?,amount=?,usage=? WHERE project=? AND fingerprint=?",
                         (json.dumps(result, ensure_ascii=False), micros(amount) if amount is not None else None,
                          json.dumps(usage), project, key))

    def fail(self, project, key, *, rejected):
        with closing(self.connect()) as conn:
            # A polling/download rejection cannot release an already-created remote job.
            conn.execute("""UPDATE operations SET state=CASE WHEN ? AND remote_id IS NULL THEN 'released'
                            ELSE 'uncertain' END WHERE project=? AND fingerprint=? AND state='reserved'""",
                         (rejected, project, key))

    def report(self, project=None):
        now=datetime.now(timezone.utc).isoformat()
        with closing(self.connect()) as conn:
            conn.execute("BEGIN")
            rows = conn.execute("SELECT kind,state,created,ceiling,amount,usage,remote_id FROM operations" +
                                (" WHERE project=?" if project is not None else "") + " ORDER BY created",
                                (project,) if project is not None else ()).fetchall()
            remaining={}
            for label,scope,key,cap in zip(
                ("project","day","month"),
                ("project=?","substr(created,1,10)=?","substr(created,1,7)=?"),
                (project,now[:10],now[:7]),limits(),strict=True,
            ):
                if key is None:
                    continue
                total=conn.execute("SELECT COALESCE(SUM(COALESCE(amount,ceiling)),0) FROM operations "
                                   "WHERE state!='released' AND "+scope,(key,)).fetchone()[0]
                remaining[label]=max(0,cap-total)/1e6
        operations = [dict(kind=r["kind"], status=r["state"], date=r["created"], remote_id=r["remote_id"],
                           reserved_usd=r["ceiling"]/1e6 if r["amount"] is None and r["state"] != "released" else 0,
                           calculated_usd=r["amount"]/1e6 if r["amount"] is not None else None,
                           usage=json.loads(r["usage"] or "{}")) for r in rows]
        calculated = round(sum(x["calculated_usd"] or 0 for x in operations), 6)
        rate = os.getenv("REELFORGE_USD_ILS")
        try:
            ils = Decimal(rate) if rate else None
            if ils is not None and (not ils.is_finite() or not 0 < ils < 1000):
                ils = None
        except InvalidOperation:
            ils = None
        return dict(currency="USD", calculated_usd=calculated, confirmed_usd=None if rows else 0,
                    reserved_usd=round(sum(x["reserved_usd"] for x in operations), 6),
                    display_ils=round(calculated*float(ils), 2) if ils else None,
                    remaining_server_usd=remaining, pricing_sources=PRICING_SOURCES,
                    usd_ils_rate=float(ils) if ils else None, pricing_checked="2026-12-13", operations=operations)


def paid(ledger, project, kind, specification, ceiling, budget, operation):
    key = digest([kind, specification])
    cached = ledger.reserve(project, key, kind, ceiling, budget)
    if cached is not None:
        if "path" in cached and not Path(cached["path"]).is_file():
            raise ProviderError("A cached paid asset is missing. Restore its file from the project archive.")
        return cached
    try:
        result, amount, usage = operation(key)
        ledger.finish(project, key, result, amount, usage)
        return result
    except Exception as exc:
        # Explicit client rejection occurs before inference. Timeouts and malformed
        # successes are ambiguous and must keep the full reservation on the books.
        status = getattr(exc, "status_code", getattr(exc, "code", None))
        ledger.fail(project, key, rejected=status in {400, 401, 403, 404, 422, 429})
        if isinstance(exc, ProviderError):
            raise
        suffix = f" (HTTP {status})" if isinstance(status, int) else ""
        raise ProviderError(f"{kind} did not complete{suffix}. Review the provider status and cost ledger.") from None
