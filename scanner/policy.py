"""Decision rules for evidence-backed checks. No Boolean 'compliant' switch."""

from datetime import datetime, timezone, date, timedelta
from .detect import HINTS
from .sources import SafeError
import json, hashlib

RULES = {
    "blocked": (
        "To fix",
        "Storage prohibited",
        "Company policy",
        "Restrict access. Confirm the prohibited copy with its owner and plan removal after checking holds.",
    ),
    "unauthorised": (
        "To fix",
        "Approval denied or expired",
        "Company policy",
        "Pause this use and obtain a new scoped decision or remove the copy after retention review.",
    ),
    "undeclared": (
        "Review",
        "Outside the data register",
        "§§4–5 · Rule 3",
        "Identify the owner and actual purpose. Reconcile the field with a signed register and the applicable notice.",
    ),
    "approval": (
        "Review",
        "Approval evidence missing",
        "Company policy",
        "Link a current Legal or Compliance decision to the exact purpose, field and policy version.",
    ),
    "terms": (
        "Review",
        "Terms not documented",
        "§5 · Rule 3",
        "Map this processing to the reviewed terms or notice. Verify disclosure, language and withdrawal routes.",
    ),
    "purpose": (
        "To fix",
        "Purpose outside approval",
        "§§4–6 · Rule 3",
        "Stop the unapproved use. Check the processing activity, applicable ground and purpose-specific notice.",
    ),
    "no_purpose": (
        "Review",
        "Purpose not evidenced",
        "§4",
        "Map an observed purpose column. Confirm that the column represents actual processing.",
    ),
    "raw": (
        "To fix",
        "Readable data where a mask is required",
        "§8(5) · Rule 6",
        "Limit read access and apply the approved mask or remove the unnecessary copy. Retest with the same role.",
    ),
    "unclear": (
        "Review",
        "Representation unclear",
        "§8(5) · Rule 6",
        "Inspect the source mapping and verify any tokenisation, key separation, or access-time masking with Security.",
    ),
    "weak": (
        "Review",
        "Classification needs verification",
        "§2(t)",
        "Validate identifiability and classification in the source. A field name alone is weak evidence.",
    ),
    "basis": (
        "Review",
        "Ground not substantiated",
        "§§4, 7",
        "Confirm a specific applicable section 7 use and document its conditions, or obtain valid consent where needed.",
    ),
    "withdrawn": (
        "To fix",
        "Consent withdrawn",
        "§6(4)–(6) · §8(7)",
        "Suspend this consent-based use. Verify timing, downstream cessation and any independent retention duty before erasure.",
    ),
    "denied": (
        "To fix",
        "Consent refused",
        "§§4, 6",
        "Block this consent-based use and reconcile the refusal with downstream systems.",
    ),
    "expired": (
        "To fix",
        "Consent expired",
        "§§4, 6",
        "Stop relying on the expired receipt. Confirm any other applicable authority separately.",
    ),
    "missing": (
        "Review",
        "Consent evidence missing",
        "§6(10)",
        "Reconcile the subject, purpose and category against the authoritative consent ledger and verify proof.",
    ),
    "conflict": (
        "Review",
        "Ambiguous consent history",
        "§6(10)",
        "Resolve conflicting or invalid timestamps and status in the consent ledger. Recheck the latest effective event.",
    ),
    "notice": (
        "Review",
        "Notice or receipt mismatch",
        "§§5–6 · Rule 3",
        "Check that the receipt identifies the approved notice version and preserves evidence of affirmative action.",
    ),
    "collection": (
        "Review",
        "Collection time missing",
        "§§5–6",
        "Map when this purpose-specific collection occurred so its timing can be checked against the grant.",
    ),
    "before": (
        "Review",
        "Collection predates grant",
        "§§5–6",
        "Check prior authority, historical receipts and transitional notice duties before relying on a later grant.",
    ),
    "age": (
        "Review",
        "Age or guardian check needed",
        "§9 · Rules 10–12",
        "Verify age, any applicable exemption, parental authority and restrictions on tracking or advertising.",
    ),
    "hold": (
        "Review",
        "Retention exception claimed",
        "§8(7) · Rule 8",
        "Confirm legal authority, expiry and separation from operational use. A hold never grants a new use.",
    ),
    "overdue": (
        "To fix",
        "Retention window exceeded",
        "§8(7) · Rules 6, 8",
        "Review legal minimums, other laws and holds. Restrict use and verify the approved disposition with processors.",
    ),
    "clock": (
        "Review",
        "Retention evidence incomplete",
        "§8(7) · Rule 8",
        "Map the approved trigger, policy window and valid event time. Check for a continuing legal duty.",
    ),
    "incomplete": (
        "Review",
        "Coverage incomplete",
        "Scope control",
        "Repeat the full scan with access to the omitted data before concluding.",
    ),
    "pass": (
        "Passed",
        "Configured checks matched",
        "Scoped policy check",
        "Preserve the policy and evidence references. Recheck when the schema, purpose or notice changes.",
    ),
}
BASES = ["consent"] + [f"7({x})" for x in "abcdefghi"]
EMPTY = {"version": "Unmapped", "source": "", "ledger": "", "fields": []}


def parse_policy(p, source):
    def require(cond, msg):
        if not cond:
            raise SafeError(msg)

    require(
        isinstance(p, dict) and set(p) <= set(EMPTY),
        "Expected policy keys version, source, ledger and fields.",
    )
    require(
        isinstance(p.get("fields"), list) and len(p["fields"]) <= 10000,
        "Expected a list of up to 10,000 fields.",
    )
    for k in ("version", "source", "ledger"):
        require(
            isinstance(p.get(k, ""), str) and len(p.get(k, "")) < 300,
            "Invalid register header.",
        )
    require(bool(p.get("version", "").strip()), "Enter a register version.")
    if p["fields"] or p.get("ledger"):
        require(
            p.get("source") == source,
            "Register source must match this database label exactly.",
        )
    index = {}
    for r in p["fields"]:
        allowed = {
            "table",
            "column",
            "category",
            "purpose",
            "purpose_field",
            "subject",
            "decision",
            "approval",
            "reviewer",
            "valid_until",
            "terms",
            "basis",
            "authority",
            "storage",
            "days",
            "trigger",
            "hold",
            "dob",
            "collected",
        }
        require(
            isinstance(r, dict) and set(r) <= allowed,
            "Unknown field in policy. Check the register format.",
        )
        require(
            all(
                isinstance(v, str) and len(v) <= 300 and v == v.strip()
                for k, v in r.items()
                if k != "days"
            ),
            "Use trimmed text in register fields.",
        )
        require(
            all(r.get(k) for k in ("table", "column", "category", "decision")),
            "A field needs a table, column, category and decision.",
        )
        require(r["category"] in HINTS, "Unknown data category.")
        require(
            r["decision"] in ["approved", "denied", "prohibited", "pending"],
            "Unknown decision.",
        )
        require(
            r.get("storage", "") in ["", "mask", "readable"],
            "Storage must be mask or readable.",
        )
        require(
            r.get("basis", "") in ["", *BASES],
            "Select consent or a specific section 7 ground.",
        )
        if r.get("valid_until"):
            try:
                date.fromisoformat(r["valid_until"])
            except ValueError:
                raise SafeError("Use an ISO date for the approval expiry.") from None
        if "days" in r:
            require(
                type(r["days"]) is int and 0 < r["days"] <= 36500,
                "Retention days must be a positive integer up to 36,500.",
            )
        key = r["table"], r["column"], r["category"]
        require(
            key not in index,
            "Duplicate register scope. Consolidate the purpose mapping first.",
        )
        index[key] = r
    return index


def digest(doc):
    return hashlib.sha256(
        json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def moment(v):
    if not v:
        return None
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return (
            d.replace(tzinfo=timezone.utc)
            if d.tzinfo is None
            else d.astimezone(timezone.utc)
        )
    except (ValueError, TypeError, OverflowError):
        return None


def token(v):
    return "" if v is None else str(v).strip()


class Ledger:
    """An ephemeral index. Do not include keys or receipt IDs in output."""

    def __init__(self, now):
        self.now = now
        self.events = {}
        self.bad = set()
        self.invalid = 0
        self.available = False

    def add(self, row):
        key = tuple(token(row.get(k)) for k in ("subject", "purpose", "category"))
        if not all(key):
            self.invalid += 1
            return
        when = moment(row.get("event_at"))
        if not when:
            self.bad.add(key)
            self.invalid += 1
            return
        if when > self.now:
            return
        event = (
            when,
            token(row.get("status")).lower(),
            token(row.get("notice")),
            isinstance(row.get("receipt"), str)
            and token(row.get("receipt")).lower()
            not in {"", "false", "none", "null", "no", "0", "na", "n/a"},
            token(row.get("expires_at")),
        )
        prev = self.events.get(key)
        if prev is None or when > prev[0]:
            self.events[key] = event
        elif when == prev[0] and prev != event:
            self.events[key] = (when, "conflict", "", False, "")

    def check(self, row, r):
        sub = token(row.get(r.get("subject")))
        key = (sub, r.get("purpose"), r["category"])
        if not self.available or not sub:
            return "missing"
        if key in self.bad:
            return "conflict"
        if key not in self.events:
            return "missing"
        when, state, notice, proof, end = self.events[key]
        if state in {"withdrawn", "denied", "expired"}:
            return state
        if state != "granted" or end and not moment(end):
            return "conflict"
        if end and moment(end) <= self.now:
            return "expired"
        if not proof or not notice or notice != r.get("terms"):
            return "notice"
        if not r.get("collected"):
            return "collection"
        if r.get("collected"):
            at = moment(row.get(r["collected"]))
            if not at or at > self.now or at < when:
                return "before"
        if self.invalid:
            return "conflict"
        return None


def check(row, r, state, method, ledger):
    issues = []
    now = ledger.now
    if state in ["Opaque", "Unknown"]:
        issues.append("unclear")
    if (
        method
        in [
            "Field hint only",
            "Field context only",
            "Possible masked ID",
            "Possible masked email",
        ]
        and not r
    ):
        issues.append("weak")
    if not r:
        return ["undeclared", *issues]
    if r["decision"] == "prohibited":
        return ["blocked", *issues]
    if r["decision"] == "denied" or (
        r.get("valid_until") and date.fromisoformat(r["valid_until"]) < now.date()
    ):
        issues.append("unauthorised")
    elif (
        r["decision"] != "approved"
        or r.get("reviewer") not in ("Legal", "Compliance")
        or not r.get("approval")
        or not r.get("valid_until")
    ):
        issues.append("approval")
    if not r.get("terms"):
        issues.append("terms")
    if (
        not r.get("purpose_field")
        or not r.get("purpose")
        or (r.get("purpose_field") and not token(row.get(r["purpose_field"])))
    ):
        issues.append("no_purpose")
    elif r.get("purpose_field") and token(row.get(r["purpose_field"])) != r["purpose"]:
        issues.append("purpose")
    if not r.get("storage") and "unclear" not in issues:
        issues.append("unclear")
    if r.get("storage") == "mask" and state == "Readable":
        issues.append("raw")
    if r.get("basis") == "consent":
        issue = ledger.check(row, r)
        if issue:
            issues.append(issue)
    elif r.get("basis") not in BASES[1:] or not r.get("authority"):
        issues.append("basis")
    dob = r.get("dob") or next(
        (x for x in ("dob", "birth_date", "date_of_birth") if x in row), None
    )
    if dob:
        birth = moment(row.get(dob))
        at = moment(row.get(r.get("collected"))) or now
        if (
            not birth
            or at.year - birth.year - ((at.month, at.day) < (birth.month, birth.day))
            < 18
        ):
            issues.append("age")
    anchor = moment(row.get(r.get("trigger")))
    hold = token(row.get(r.get("hold"))).lower()
    if hold and hold not in ("0", "no", "false", "none"):
        issues.append("hold")
    elif (
        not r.get("days") or not anchor or anchor > now or (r.get("hold") and not hold)
    ):
        issues.append("clock")
    elif now - anchor >= timedelta(days=r["days"]):
        issues.append("overdue")
    return issues or ["pass"]
