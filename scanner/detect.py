"""Deterministic candidates. A match is a signal, never an identity lookup."""

import re
import unicodedata
import ipaddress
from datetime import date

HINTS = {
    "Aadhaar": "aadhaar|aadhar|uidai",
    "PAN": "pan|permanent_account_number",
    "Email": "email|e_mail|mail_id",
    "Mobile": "mobile|phone|telephone|whatsapp|contact_number",
    "Payment card": "card_no|card_number|credit_card|debit_card",
    "Bank account": "account_number|bank_account|account_no|acct_no",
    "UPI ID": "upi|vpa",
    "Passport": "passport",
    "Voter ID": "voter_id|epic_no",
    "Driving licence": "driving_licen[cs]e|dl_no",
    "Name": "name|first_name|full_name|surname|last_name|customer_name|guardian_name",
    "IP address": "ip|ip_address|client_ip",
    "Address": "address|postal_address|street|residence",
    "Date of birth": "dob|date_of_birth|birth_date",
    "Health": "medical|diagnosis|health|prescription|blood_group",
    "Device ID": "device_id|imei|advertising_id",
    "Location": "latitude|longitude|geolocation|gps",
    "Biometric": "biometric|fingerprint|face_template",
    "Identifier": "customer_id|employee_id|user_id|subject_id|patient_id",
    "Custom": "(?!)",
}
PATTERNS = {k: re.compile(r"(?:^|_)(?:" + v + r")(?:_|$)") for k, v in HINTS.items()}
MAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,6}\b")
PHONE = re.compile(r"(?<!\d)(?:\+?91[- ]?)?[6-9]\d{4}[- ]?\d{5}(?!\d)")
PAN = re.compile(r"\b[A-Z]{3}[ABCFGHLJPT][A-Z]\d{4}[A-Z]\b", re.I)
AAD = re.compile(r"(?<!\d)[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?!\d)")
CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
MASK = re.compile(r"(?:[*•●]{3,}|[xX]{4,}|\[REDACTED\])")
OPAQUE = re.compile(
    r"(?:[0-9a-fA-F]{32,128}|(?:tok_|enc:|token:|vault:|sha256:).{4,})", re.I
)
V_D = (
    "0123456789",
    "1234067895",
    "2340178956",
    "3401289567",
    "4012395678",
    "5987604321",
    "6598710432",
    "7659821043",
    "8765932104",
    "9876543210",
)
V_P = (
    "0123456789",
    "1576283094",
    "5803796142",
    "8916043527",
    "9453126870",
    "4286573901",
    "2793806415",
    "7046913258",
)


def verhoeff(n):
    c = 0
    for i, x in enumerate(reversed(n)):
        c = int(V_D[c][int(V_P[i % 8][int(x)])])
    return c == 0


def luhn(n):
    return (
        len(set(n)) > 1
        and sum(
            int(v) if i % 2 == 0 else (2 * int(v) - 9 if int(v) > 4 else 2 * int(v))
            for i, v in enumerate(reversed(n))
        )
        % 10
        == 0
    )


def hint(column):
    key = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", column).lower()
    key = re.sub(r"[^a-z0-9]+", "_", key)
    return next((k for k, p in PATTERNS.items() if p.search(key)), None)


def safe_mask(s, expected):
    if expected == "Email":
        return bool(re.fullmatch(r"[\w.-]{0,3}(?:[*•●]{3,}|[xX]{4,})@[\w.-]+", s))
    if expected == "PAN":
        return bool(
            re.fullmatch(r"[A-Z*•●x]{5}[0-9*•●xX]{4}[A-Z*•●x]", s)
            and len(re.sub("[*•●xX]", "", s)) <= 5
        )
    if expected in ("Payment card", "Mobile", "Aadhaar", "Bank account"):
        chars = re.sub(r"[ -]", "", s)
        return bool(re.fullmatch(r"[xX*•●]{6,}\d{0,4}", chars))
    return bool(re.fullmatch(r"[*•●]{4,}|\[REDACTED\]", s))


def detect(s, expected=None):
    """One worst representation per data category per cell. Raw beats any mask."""
    s = unicodedata.normalize("NFKC", s.strip())
    if not s:
        return {}
    if not s.isascii():
        s = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in s)
    # Suppress overlapping numeric detections only, never a separate match in the same note.
    occupied = []
    hits = {}

    def put(kind, state="Readable", why="Value pattern"):
        hits[kind] = (state, why)

    if MAIL.search(s):
        put("Email")
    if PAN.search(s):
        put("PAN")
    for m in AAD.finditer(s):
        n = re.sub(r"\D", "", m[0])
        if verhoeff(n):
            occupied.append(m.span())
            put("Aadhaar", "Readable", "Pattern + Verhoeff")
    for m in CARD.finditer(s):
        n = re.sub(r"\D", "", m[0])
        if luhn(n):
            occupied.append(m.span())
            put("Payment card", "Readable", "Pattern + Luhn")
    if occupied:
        # A phone-like fragment inside another identifier is not a second category.
        from bisect import bisect_right

        occupied.sort()
        for m in PHONE.finditer(s):
            i = bisect_right(occupied, (m.end() - 1, len(s) + 1))
            if not i or occupied[i - 1][1] <= m.start():
                put("Mobile")
                break
    elif PHONE.search(s):
        put("Mobile")
    if re.search(
        r"\b[\w.-]{2,80}@(?:ybl|ok\w+|upi|paytm|axl|ibl|apl|sbi|icici|hdfcbank)\b(?!\.)",
        s,
        re.I,
    ):
        put("UPI ID")
    if expected == "IP address" or ("." in s or ":" in s) and len(s) <= 45:
        try:
            if "." in s or ":" in s:
                ipaddress.ip_address(s)
                put("IP address")
        except ValueError:
            pass
    if expected and expected not in hits:
        if MASK.search(s) and len(s) < 128 and not hits and safe_mask(s, expected):
            put(expected, "Masked", "Mask pattern + field")
        elif OPAQUE.fullmatch(s) and not hits:
            put(expected, "Opaque", "Token or digest shape")
        elif expected in (
            "Date of birth",
            "Bank account",
            "Passport",
            "Voter ID",
            "Driving licence",
            "UPI ID",
        ):
            patterns = {
                "Date of birth": r"\d{4}-\d\d-\d\d",
                "Bank account": r"\d{9,18}",
                "Passport": r"[A-Z]\d{7}",
                "Voter ID": r"[A-Z]{3}\d{7}",
                "Driving licence": r"[A-Z]{2}[- ]?\d{2}[- ]?\d{11}",
                "UPI ID": r"[\w.-]+@[\w-]+",
            }
            if re.fullmatch(patterns[expected], s, re.I):
                try:
                    if expected == "Date of birth":
                        date.fromisoformat(s)
                    put(expected, "Readable", "Field + value pattern")
                except ValueError:
                    pass
            else:
                put(expected, "Unknown", "Field hint only")
        elif expected in (
            "Name",
            "Address",
            "Health",
            "Location",
            "Biometric",
            "Device ID",
            "Custom",
            "Identifier",
        ):
            put(expected, "Readable", "Field context only")
        else:
            put(expected, "Unknown", "Field hint only")
    if not expected and MASK.search(s):
        if re.fullmatch(r"[Xx*•]{4}[ -]?[Xx*•]{4}[ -]?\d{4}", s):
            put("Aadhaar", "Masked", "Possible masked ID")
        elif "@" in s and not hits:
            put("Email", "Masked", "Possible masked email")
    return hits
