"""A fresh, deterministic synthetic database. The UI has no precomputed findings."""

import sqlite3
from contextlib import contextmanager, closing
from datetime import datetime, timezone, timedelta
from .sources import Relational

LABEL = "Commerce sandbox"


def example(now=None):
    now = now or datetime.now(timezone.utc)
    fields = []

    def add(table, column, category, purpose="Account", **kw):
        fields.append(
            dict(
                table=table,
                column=column,
                category=category,
                purpose=purpose,
                purpose_field="purpose",
                subject="ref",
                decision="approved",
                approval=f"DEMO-{100 + len(fields)}",
                reviewer="Compliance",
                valid_until=(now.date() + timedelta(days=365)).isoformat(),
                terms="notice-v3",
                basis="consent",
                storage="readable",
                days=730,
                trigger="created",
                collected="created",
            )
            | kw
        )

    add("customers", "email", "Email")
    add("customers", "mobile", "Mobile", storage="mask")
    add("customers", "full_name", "Name")
    add("customers", "address", "Address")
    add("marketing", "email", "Email", "Offers")
    add("marketing", "phone", "Mobile", "Offers", decision="pending", approval="")
    add("identity_checks", "aadhaar", "Aadhaar", "Verify", storage="mask")
    add("identity_checks", "pan", "PAN", "Verify", storage="mask")
    add("payments", "card_number", "Payment card", "Checkout", storage="mask")
    add("payments", "upi_id", "UPI ID", "Checkout")
    add("exports", "pan", "PAN", "Reporting", decision="prohibited")
    add("exports", "email", "Email", "Reporting", days=365, hold="on_hold")
    add(
        "employees",
        "bank_account",
        "Bank account",
        "Payroll",
        basis="7(i)",
        authority="DEMO-EMP-2",
        storage="mask",
    )
    add(
        "employees",
        "personal_email",
        "Email",
        "Payroll",
        basis="7(i)",
        authority="DEMO-EMP-2",
    )
    add("support", "email", "Email", "Help", terms="notice-v4")
    return {
        "source": LABEL,
        "version": "Commerce v3.2",
        "ledger": "receipts",
        "fields": fields,
    }


@contextmanager
def demo(now):
    with closing(sqlite3.connect(":memory:")) as db:

        def ago(n):
            return (now - timedelta(days=n)).isoformat(timespec="seconds")

        def build(table, cols, purpose, size, values):
            db.execute(f"CREATE TABLE {table}(ref,purpose,created,{','.join(cols)})")
            db.executemany(
                f"INSERT INTO {table} VALUES ({','.join('?' * (len(cols) + 3))})",
                (
                    (
                        f"S{i}",
                        purpose,
                        ago(410 if table == "exports" and i < 63 else 35),
                        *values(i),
                    )
                    for i in range(size)
                ),
            )

        def mail(i):
            return f"sample{i}@example.invalid"

        def phone(i):
            return f"98{i:08d}"

        def pan(i):
            return f"AAAPZ{i % 10000:04d}Z"

        build(
            "customers",
            ["email", "mobile", "full_name", "address"],
            "Account",
            1260,
            lambda i: [
                mail(i),
                phone(i) if i < 84 else "******1234",
                "Sample Person",
                "Fictional Street",
            ],
        )
        build(
            "marketing",
            ["email", "phone"],
            "Offers",
            720,
            lambda i: [mail(i), phone(i)],
        )
        build(
            "identity_checks",
            ["aadhaar", "pan"],
            "Verify",
            492,
            lambda i: ["XXXX XXXX 1234", "*****1234*"],
        )
        build(
            "payments",
            ["card_number", "upi_id"],
            "Checkout",
            508,
            lambda i: ["**** **** **** 0000", f"synthetic{i}@upi"],
        )
        build(
            "exports",
            ["pan", "email", "on_hold"],
            "Reporting",
            184,
            lambda i: [pan(i), mail(i), i < 5],
        )
        build(
            "employees",
            ["bank_account", "personal_email"],
            "Payroll",
            92,
            lambda i: ["********0000", mail(i)],
        )
        build(
            "support",
            ["email", "notes"],
            "Help",
            215,
            lambda i: [mail(i), f"Call {phone(i)}" if i < 27 else "Closed"],
        )
        build(
            "archive",
            ["email", "ip_address", "device_id"],
            "Legacy",
            136,
            lambda i: ["s***@example.invalid", "192.0.2.1", f"test-device-{i}"],
        )
        db.execute(
            "CREATE TABLE receipts(subject,purpose,category,event_at,status,notice,receipt,expires_at)"
        )
        for rule in example(now)["fields"]:
            if rule["basis"] != "consent" or rule["decision"] == "prohibited":
                continue
            ids = db.execute("SELECT ref FROM " + rule["table"]).fetchall()
            db.executemany(
                "INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)",
                (
                    (
                        ref,
                        rule["purpose"],
                        rule["category"],
                        ago(480),
                        "granted",
                        "notice-v3",
                        "synthetic",
                        None,
                    )
                    for (ref,) in ids
                ),
            )
        db.executemany(
            "INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)",
            (
                (
                    f"S{i}",
                    "Offers",
                    "Email",
                    ago(8),
                    "withdrawn",
                    "notice-v3",
                    "synthetic",
                    None,
                )
                for i in range(42)
            ),
        )
        db.commit()
        db.execute("PRAGMA query_only=ON")
        yield Relational(db, "SQLite")
