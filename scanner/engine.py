"""Stream visible rows once plus an optional first pass over authoritative receipts."""

from collections import Counter, defaultdict
from datetime import datetime, timezone
import json, re, time, uuid
from .detect import hint, detect
from .policy import RULES, Ledger, parse_policy, check, digest
from .sources import SafeError

MAX_CHARS = 65536
LEDGER_LIMIT = 250000
QUICK = 250


def safe_label(name):
    # Do not expose unconstrained dynamic map keys, e-mail addresses or ID-shaped names.
    if (
        re.fullmatch(r"[A-Za-z_][a-zA-Z0-9_$-]{0,95}", name)
        and not re.search(r"\d{6}", name)
        and not detect(name)
    ):
        return name
    return "field_" + digest(name)[:10]


def table_label(ref):
    return ".".join(safe_label(x) for x in ref if x)


def to_text(v):
    if isinstance(v, (dict, list, tuple)):
        return json.dumps(v, ensure_ascii=False, default=str)
    return str(v)


def scan(
    db,
    source,
    engine,
    policy,
    mode="Full",
    progress=lambda **x: None,
    cancel=lambda: False,
    now=None,
):
    now = now or datetime.now(timezone.utc)
    start = time.monotonic()
    if mode not in ("Full", "Quick"):
        raise SafeError("Choose Full or Quick.")
    index = parse_policy(policy, source)
    declared = defaultdict(list)
    for table, col, category in index:
        declared[table, col].append(category)
    ledger = Ledger(now)
    progress(stage="Reading catalog", done=0, rows=0)
    tables = db.catalog()
    if not tables:
        raise SafeError(
            "No visible base tables or collections. Verify scope and reader permissions."
        )
    names = {table_label(ref): ref for ref in tables}
    if len(names) != len(tables):
        raise SafeError("Ambiguous table names. Select a narrower catalog.")

    def checkpoint():
        if cancel():
            raise SafeError("Scan cancelled. Partial results were discarded.")

    gaps = []
    ledger_name = policy.get("ledger", "")
    if ledger_name:
        progress(stage="Indexing consent receipts", total=len(tables))
        if ledger_name not in names:
            gaps.append("Consent ledger is outside the visible catalog.")
        else:
            required = {"subject", "category", "purpose", "status", "event_at"}
            try:
                with db.read(names[ledger_name], LEDGER_LIMIT + 1) as (cols, events):
                    if cols and not required.issubset(cols):
                        raise ValueError()
                    for n, event in enumerate(events, 1):
                        if n % 128 == 0:
                            checkpoint()
                        if n > LEDGER_LIMIT:
                            raise OverflowError()
                        if not required.issubset(event):
                            raise ValueError()
                        ledger.add(event)
                    ledger.available = True
            except OverflowError:
                gaps.append(
                    "Consent ledger exceeds 250,000 events. Supply a scoped snapshot."
                )
            except SafeError:
                raise
            except Exception:
                gaps.append("Consent ledger unreadable or missing required columns.")
    if ledger.invalid:
        gaps.append("Consent ledger contains incomplete keys or invalid timestamps.")
    findings = {}
    inventory = []
    rows = 0
    columns = 0
    for i, (table, ref) in enumerate(names.items()):
        checkpoint()
        progress(
            stage="Inspecting fields", table=table, total=len(tables), done=i, rows=rows
        )
        summary = {
            "table": table,
            "rows": 0,
            "columns": 0,
            "skipped": 0,
            "state": "Read",
            "fields": 0,
        }
        inventory.append(summary)
        seen = {}

        def register(col):
            if col in seen:
                return seen[col]
            label = safe_label(col)
            expect = declared[table, label]
            seen[col] = (label, hint(col), expect)
            return seen[col]

        try:
            with db.read(ref, QUICK + 1 if mode == "Quick" else None) as (cols, stream):
                for col in cols:
                    register(col)
                for row in stream:
                    if mode == "Quick" and summary["rows"] >= QUICK:
                        summary["state"] = "Sampled"
                        break
                    if summary["rows"] % 128 == 0:
                        checkpoint()
                        progress(rows=rows)
                    summary["rows"] += 1
                    rows += 1
                    for col, v in row.items():
                        label, h, expect = register(col)
                        if v is None:
                            continue
                        if isinstance(v, (bytes, bytearray, memoryview)) or hasattr(
                            v, "read"
                        ):
                            summary["skipped"] += 1
                            continue
                        s = to_text(v)
                        if len(s) > MAX_CHARS:
                            summary["skipped"] += 1
                            s = s[:MAX_CHARS]
                        if not s.strip():
                            continue
                        hits = detect(s, h or (expect[0] if len(expect) == 1 else None))
                        for kind in expect:
                            if kind not in hits:
                                hits.update(detect(s, kind))
                        for kind, (state, method) in hits.items():
                            key = (table, label, kind)
                            r = index.get(key)
                            if key not in findings:
                                findings[key] = {
                                    "table": table,
                                    "column": label,
                                    "category": kind,
                                    "matched": 0,
                                    "representations": Counter(),
                                    "reasons": Counter(),
                                    "methods": Counter(),
                                    "outcomes": Counter(),
                                    "rule": r or {},
                                }
                                summary["fields"] += 1
                            f = findings[key]
                            f["matched"] += 1
                            f["representations"][state] += 1
                            f["methods"][method] += 1
                            issues = check(row, r, state, method, ledger)
                            f["reasons"].update(issues)
                            f["outcomes"][
                                next(
                                    x
                                    for x in ("To fix", "Review", "Passed")
                                    if any(RULES[k][0] == x for k in issues)
                                )
                            ] += 1
        except SafeError:
            raise
        except Exception:
            summary["state"] = "Interrupted" if summary["rows"] else "Unreadable"
            gaps.append(
                f"{table} could not be fully inspected. Check permissions, data types and timeouts."
            )
        summary["columns"] = len(seen)
        columns += len(seen)
        if summary["skipped"]:
            gaps.append(f"{table} contains binary, large or unsupported values.")
            if summary["state"] == "Read":
                summary["state"] = "Partial"
        if summary["state"] == "Read" and not summary["rows"]:
            summary["state"] = "Empty"
    checkpoint()
    if all(t["state"] == "Unreadable" for t in inventory):
        raise SafeError(
            "No table was readable. Check reader access and connection limits."
        )
    progress(stage="Reconciling evidence", done=len(names), table="", rows=rows)
    uncovered = [
        dict(table=t, column=c, category=k)
        for t, c, k in index
        if (t, c, k) not in findings
    ]
    if uncovered:
        gaps.append(
            "Some registered fields had no matching non-empty values. Reconcile missing, empty or renamed fields."
        )
    complete = not gaps and mode == "Full"
    order = {"To fix": 0, "Review": 1, "Passed": 2}
    for f in findings.values():
        if not complete and f["outcomes"].get("Passed"):
            n = f["outcomes"].pop("Passed")
            f["outcomes"]["Review"] += n
            f["reasons"].pop("pass", None)
            f["reasons"]["incomplete"] += n
        f["status"] = min(f["outcomes"], key=order.get)
        f["primary"] = next(
            k for k in RULES if k in f["reasons"] and RULES[k][0] == f["status"]
        )
        f["affected"] = f["outcomes"][f["status"]]
    items = sorted(
        findings.values(),
        key=lambda f: (
            order[f["status"]],
            list(RULES).index(f["primary"]),
            -f["affected"],
            f["table"],
            f["column"],
        ),
    )
    return dict(
        id=uuid.uuid4().hex[:12],
        time=now.isoformat(),
        source=source,
        engine=engine,
        mode=mode,
        version=policy["version"],
        policy_hash=digest(policy),
        rows=rows,
        columns=columns,
        inventory=inventory,
        findings=items,
        gaps=gaps,
        unmatched=uncovered,
        ledger="Loaded"
        if ledger.available
        else ("Unavailable" if ledger_name else "Not linked"),
        coverage="Partial" if gaps else ("Sampled" if mode == "Quick" else "Full"),
        seconds=round(time.monotonic() - start, 3),
        detector_version="1.0",
    )
