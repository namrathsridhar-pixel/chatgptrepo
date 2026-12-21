import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from datetime import datetime, timezone
import unittest
from unittest.mock import patch
from contextlib import closing
from scanner.detect import detect, hint, verhoeff
from scanner.demo import demo, example, LABEL
from scanner.policy import Ledger, check, EMPTY, parse_policy
from scanner.engine import scan
from scanner.sources import connect, SafeError, quote, validate, Relational
import app

NOW = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)


class Detection(unittest.TestCase):
    def test_ip_not_address(self):
        self.assertEqual(hint("ip_address"), "IP address")
        self.assertEqual(list(detect("192.0.2.1", hint("ip_address"))), ["IP address"])

    def test_mixed_notes(self):
        self.assertEqual(
            set(
                detect("Call +91 97000 00123, email qa@example.invalid, id AAAPZ1234Z")
            ),
            {"Email", "Mobile", "PAN"},
        )

    def test_indian_number(self):
        self.assertIn("Mobile", detect("९८७६५४३२१०"))

    def test_pan_context(self):
        self.assertEqual(detect("AAAXX1000Z", "PAN")["PAN"][0], "Unknown")

    def test_aadhaar_checksum(self):
        n = next(f"23456789012{i}" for i in range(10) if verhoeff(f"23456789012{i}"))
        self.assertIn("Aadhaar", detect(n))
        self.assertNotIn("Aadhaar", detect(n[:-1] + str((int(n[-1]) + 1) % 10)))

    def test_card_checksum(self):
        self.assertIn("Payment card", detect("4111 1111 1111 1111"))
        self.assertNotIn("Payment card", detect("4111 1111 1111 1112"))

    def test_masks(self):
        for k, v in [
            ("Mobile", "******1234"),
            ("Aadhaar", "XXXX XXXX 1234"),
            ("PAN", "*****1234*"),
            ("Email", "p***@example.invalid"),
        ]:
            with self.subTest(k=k):
                self.assertEqual(detect(v, k)[k][0], "Masked")

    def test_mixed_mask_is_not_pass(self):
        self.assertEqual(
            detect("******1234 and 9800000001", "Mobile")["Mobile"][0], "Readable"
        )
        self.assertNotEqual(detect("**** bad text", "Mobile")["Mobile"][0], "Masked")

    def test_opaque(self):
        self.assertEqual(detect("a" * 64, "Email")["Email"][0], "Opaque")

    def test_embedded_phone_and_card(self):
        self.assertIn("Mobile", detect("4111111111111111 or 9800000001"))


class Policy(unittest.TestCase):
    def setUp(self):
        self.rule = example(NOW)["fields"][0]
        self.row = dict(ref="s", created="2026-11-01", purpose="Account")
        self.ledger = Ledger(NOW)
        self.ledger.available = True
        self.event = dict(
            subject="s",
            purpose="Account",
            category="Email",
            status="granted",
            notice="notice-v3",
            receipt="reference",
            event_at="2026-10-01",
        )
        self.ledger.add(self.event)

    def result(self, **mods):
        return check(
            self.row, self.rule | mods, "Readable", "Value pattern", self.ledger
        )

    def add(self, **mods):
        self.ledger.add(self.event | mods)

    def test_supported(self):
        self.assertEqual(self.result(), ["pass"])

    def test_missing_evidence(self):
        self.assertIn("collection", self.result(collected=""))
        self.assertIn("no_purpose", self.result(purpose_field=""))
        self.add(event_at="2026-10-02", receipt=False)
        self.assertIn("notice", self.result())

    def test_approval_alone(self):
        self.ledger.available = False
        self.assertIn("missing", self.result())

    def test_undeclared_mask(self):
        self.assertIn(
            "undeclared",
            check(self.row, None, "Masked", "Mask pattern + field", self.ledger),
        )

    def test_expired_approval(self):
        self.assertIn("unauthorised", self.result(valid_until="2026-10-15"))

    def test_denied(self):
        self.assertIn("unauthorised", self.result(decision="denied"))

    def test_prohibition(self):
        self.assertIn("blocked", self.result(decision="prohibited"))

    def test_incomplete_approval(self):
        for k in ("approval", "reviewer", "valid_until"):
            with self.subTest(k=k):
                self.assertIn("approval", self.result(**{k: ""}))

    def test_latest_withdrawal_wins(self):
        self.add(event_at="2026-11-15", status="withdrawn")
        self.add(event_at="2026-10-15")
        self.assertIn("withdrawn", self.result())

    def test_future_event_not_current(self):
        self.add(event_at="2027-01-01", status="withdrawn")
        self.assertEqual(self.result(), ["pass"])

    def test_consent_tie(self):
        self.add(status="denied")
        self.assertIn("conflict", self.result())

    def test_bad_time(self):
        self.add(event_at="bad")
        self.assertIn("conflict", self.result())

    def test_expired_receipt(self):
        self.add(event_at="2026-10-10", expires_at="2026-12-21T12:00:00Z")
        self.assertIn("expired", self.result())

    def test_notice_changed(self):
        self.assertIn("notice", self.result(terms="v4"))

    def test_no_proof(self):
        self.add(event_at="2026-10-02", receipt="")
        self.assertIn("notice", self.result())

    def test_no_cross_person_grant(self):
        self.row["ref"] = "other"
        self.assertIn("missing", self.result())

    def test_no_cross_purpose_grant(self):
        self.assertIn("missing", self.result(purpose="Ads"))

    def test_no_cross_category_grant(self):
        self.assertIn("missing", self.result(category="Name"))

    def test_observed_use(self):
        self.row["purpose"] = "Ads"
        self.assertIn("purpose", self.result())

    def test_collection_before_grant(self):
        self.row["created"] = "2026-09-01"
        self.assertIn("before", self.result())

    def test_mask_required(self):
        self.assertIn("raw", self.result(storage="mask"))

    def test_opaque_not_auto_pass(self):
        self.assertIn("unclear", check(self.row, self.rule, "Opaque", "", self.ledger))

    def test_lawful_nonconsent(self):
        self.ledger.available = False
        self.assertIn("basis", self.result(basis="7(i)"))
        self.assertEqual(self.result(basis="7(i)", authority="verified case"), ["pass"])

    def test_child_at_collection(self):
        self.row["dob"] = "2008-11-30"
        self.assertIn("age", self.result())

    def test_retention_and_hold(self):
        self.assertIn("overdue", self.result(days=30))
        self.row["legal_hold"] = True
        self.assertIn("hold", self.result(days=30, hold="legal_hold"))
        self.assertNotIn("overdue", self.result(days=30, hold="legal_hold"))

    def test_missing_trigger(self):
        self.assertIn("clock", self.result(trigger="missing"))

    def test_duplicate_rejected(self):
        p = example(NOW)
        p["fields"].append(self.rule)
        with self.assertRaises(SafeError):
            parse_policy(p, LABEL)

    def test_scope_bound(self):
        with self.assertRaises(SafeError):
            parse_policy(example(NOW), "another database")

    def test_unknown_setting(self):
        with self.assertRaises(SafeError):
            parse_policy(example(NOW) | dict(auto_pass=True), LABEL)


class Integration(unittest.TestCase):
    def test_fixture(self):
        with demo(NOW) as db:
            r = scan(db, LABEL, "SQLite", example(NOW), now=NOW)
        self.assertEqual((r["rows"], r["columns"], len(r["inventory"])), (12528, 52, 9))
        self.assertEqual(len(r["findings"]), 19)
        m = {f["primary"]: f["affected"] for f in r["findings"]}
        self.assertEqual(
            [m[k] for k in ("blocked", "raw", "withdrawn", "overdue")],
            [184, 84, 42, 58],
        )
        self.assertNotIn("sample1@example.invalid", json.dumps(r))
        for f in r["findings"]:
            self.assertEqual(sum(f["outcomes"].values()), f["matched"])

    def test_quick(self):
        with demo(NOW) as db:
            r = scan(db, LABEL, "SQLite", example(NOW), "Quick", now=NOW)
        self.assertEqual(r["coverage"], "Sampled")
        self.assertTrue(all(t["rows"] <= 250 for t in r["inventory"]))
        self.assertFalse(any(f["status"] == "Passed" for f in r["findings"]))

    def test_late_discovery_and_no_writes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "one #1.db"
            with closing(sqlite3.connect(p)) as c:
                c.execute('CREATE TABLE "order""history"(payload TEXT)')
                c.executemany(
                    'INSERT INTO "order""history" VALUES (?)',
                    [("clean",)] * 251 + [("hidden-canary@example.invalid",)],
                )
                c.commit()
            h = hashlib.sha256(p.read_bytes()).digest()
            with connect(dict(file=str(p), engine="SQLite")) as a:
                with self.assertRaises(sqlite3.OperationalError):
                    a.db.execute("CREATE TABLE bad(x)")
                q = scan(a, "qa", "SQLite", EMPTY, "Quick")
                r = scan(a, "qa", "SQLite", EMPTY)
            self.assertEqual(len(q["findings"]), 0)
            self.assertEqual(len(r["findings"]), 1)
            self.assertNotIn("hidden-canary", json.dumps(r))
            self.assertEqual(h, hashlib.sha256(p.read_bytes()).digest())

    def test_incomplete(self):
        with demo(NOW) as db:
            db.db.execute("PRAGMA query_only=OFF")
            db.db.execute("CREATE TABLE binary_data(payload BLOB)")
            db.db.execute("INSERT INTO binary_data VALUES (X'AB')")
            db.db.execute("PRAGMA query_only=ON")
            r = scan(db, LABEL, "SQLite", example(NOW), now=NOW)
        self.assertEqual(r["coverage"], "Partial")
        self.assertTrue(all(f["status"] != "Passed" for f in r["findings"]))

    def test_cancel(self):
        with demo(NOW) as db, self.assertRaises(SafeError):
            scan(db, LABEL, "SQLite", EMPTY, cancel=lambda: True)

    def test_bad_ledger(self):
        with demo(NOW) as db:
            r = scan(db, LABEL, "SQLite", example(NOW) | {"ledger": "absent"}, now=NOW)
        self.assertEqual(r["coverage"], "Partial")
        self.assertEqual(r["ledger"], "Unavailable")

    def test_no_tables(self):
        with closing(sqlite3.connect(":memory:")) as db, self.assertRaises(SafeError):
            scan(Relational(db, "SQLite"), "empty", "SQLite", EMPTY)

    def test_identifier_escaping(self):
        self.assertEqual(quote("a]b", "SQL Server"), "[a]]b]")
        self.assertEqual(quote('x"y', "PostgreSQL"), '"x""y"')

    def test_blocked_host(self):
        with (
            patch.dict(os.environ, {"SCOPE_HOSTS": "db.example.invalid"}),
            self.assertRaises(SafeError),
        ):
            validate(dict(engine="PostgreSQL", host="other.example.invalid"))

    def test_no_error_leak(self):
        self.assertNotIn(
            "private-value", app.public_error(RuntimeError("private-value"))
        )

    def test_duckdb(self):
        try:
            import duckdb
        except ImportError:
            self.skipTest("Optional driver not installed")
        with tempfile.TemporaryDirectory() as d:
            p = str(Path(d) / "scan.duckdb")
            with duckdb.connect(p) as c:
                c.execute(
                    "CREATE TABLE people AS SELECT 'duck-canary@example.invalid' AS payload"
                )
            with connect(dict(file=p, engine="DuckDB")) as a:
                r = scan(a, "qa", "DuckDB", EMPTY)
                with self.assertRaises(duckdb.Error):
                    a.db.execute("DELETE FROM people")
            self.assertEqual(r["findings"][0]["category"], "Email")
            self.assertNotIn("duck-canary", json.dumps(r))


if __name__ == "__main__":
    unittest.main()
