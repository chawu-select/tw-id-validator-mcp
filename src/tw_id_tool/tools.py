"""Taiwan identifier checksum validation. Format/checksum only;
never verifies that an identifier was issued or belongs to anyone."""
import re

_LETTER = dict(zip("ABCDEFGHJKLMNPQRSTUVXYWZIO", range(10, 36)))
# Official letter-code table (I=34, O=35 are out of alphabetical order).
_LETTER.update({"I": 34, "O": 35, "W": 32, "X": 30, "Y": 31, "Z": 33})


def _clean(v):
    return re.sub(r"[\s-]", "", str(v)).upper()


def validate_tw_tax_id(value: str) -> dict:
    """Validate a Taiwan Unified Business Number (統一編號) checksum."""
    s = _clean(value)
    if not re.fullmatch(r"\d{8}", s):
        return {"input": s, "valid": False, "reason": "must be exactly 8 digits"}
    weights = [1, 2, 1, 2, 1, 2, 4, 1]
    total = sum((d * w) // 10 + (d * w) % 10 for d, w in zip(map(int, s), weights))
    valid = total % 10 == 0 or (s[6] == "7" and (total + 1) % 10 == 0)
    return {"input": s, "valid": valid,
            "reason": "checksum ok" if valid else "checksum mismatch",
            "note": "checksum only; does not prove the business exists"}


def validate_tw_national_id(value: str) -> dict:
    """Validate a Taiwan national ID (身分證字號) checksum. Output is masked."""
    s = _clean(value)
    masked = (s[:2] + "******" + s[-1:]) if len(s) == 10 else "***"
    if not re.fullmatch(r"[A-Z][12]\d{8}", s):
        return {"input_masked": masked, "valid": False,
                "reason": "format must be 1 letter + [12] + 8 digits"}
    code = _LETTER[s[0]]
    digits = [code // 10, code % 10] + [int(c) for c in s[1:]]
    weights = [1, 9, 8, 7, 6, 5, 4, 3, 2, 1, 1]
    valid = sum(d * w for d, w in zip(digits, weights)) % 10 == 0
    return {"input_masked": masked, "valid": valid,
            "reason": "checksum ok" if valid else "checksum mismatch",
            "note": "checksum only; does not prove issuance or identity"}


def validate_tw_mobile_carrier(value: str) -> dict:
    """Validate e-invoice mobile barcode carrier format (/XXXXXXX)."""
    s = str(value).strip().upper()
    valid = bool(re.fullmatch(r"/[0-9A-Z.+\-]{7}", s))
    return {"input": s, "valid": valid,
            "reason": "format ok" if valid else "must be / plus 7 chars of 0-9 A-Z . + -",
            "note": "format only; does not prove the carrier is registered"}


_KINDS = {"tax_id": validate_tw_tax_id,
          "national_id": validate_tw_national_id,
          "mobile_carrier": validate_tw_mobile_carrier}


def validate_batch(kind: str, values: list) -> dict:
    """Validate up to 100 identifiers of one kind; returns counts + rows."""
    if kind not in _KINDS:
        return {"error": f"kind must be one of {sorted(_KINDS)}"}
    if not isinstance(values, list) or len(values) > 100:
        return {"error": "values must be a list of at most 100 items"}
    rows = [_KINDS[kind](v) for v in values]
    return {"kind": kind, "total": len(rows),
            "valid_count": sum(r["valid"] for r in rows), "results": rows}
