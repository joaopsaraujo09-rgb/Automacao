from __future__ import annotations

import re


EMAIL_PATTERN = re.compile(r"^[^@\s;,]+@[^@\s;,]+\.[^@\s;,]+$")


def split_email_addresses(value: str) -> list[str]:
    parts = re.split(r"[;,]", value or "")
    addresses = []
    seen = set()
    for part in parts:
        address = part.strip()
        key = address.casefold()
        if address and key not in seen:
            addresses.append(address)
            seen.add(key)
    return addresses


def invalid_email_addresses(value: str) -> list[str]:
    return [address for address in split_email_addresses(value) if not EMAIL_PATTERN.fullmatch(address)]


def format_email_addresses(addresses: list[str] | tuple[str, ...]) -> str:
    return ", ".join(addresses)
