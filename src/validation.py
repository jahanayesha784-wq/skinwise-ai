"""Input validation helpers for authentication and user skin assessments."""

from __future__ import annotations

import re

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_]{3,30}$")


def validate_username(username: str) -> tuple[bool, str]:
    """Validate username length and allowed characters."""
    clean = (username or "").strip()
    if not USERNAME_REGEX.match(clean):
        return False, "Username must be 3–30 characters using only letters, numbers, or underscores."
    return True, clean


def validate_email(email: str) -> tuple[bool, str]:
    """Validate and normalize email address format."""
    clean = (email or "").strip().lower()
    if not EMAIL_REGEX.match(clean) or len(clean) > 255:
        return False, "Please enter a valid email address."
    return True, clean


def validate_password(password: str) -> tuple[bool, str]:
    """Enforce minimum password strength without logging or echoing secrets."""
    if not isinstance(password, str) or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password.encode("utf-8")) > 72:
        return False, "Password cannot exceed 72 bytes."
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        return False, "Password must contain at least one letter and one number."
    return True, ""


def validate_budget_input(budget_pkr: float | None) -> tuple[bool, str]:
    """Validate user PKR budget input."""
    if budget_pkr is None:
        return False, "Please enter a budget amount in PKR."
    try:
        val = float(budget_pkr)
    except (TypeError, ValueError):
        return False, "Budget must be a valid number in PKR."
    if val < 100 or val > 250_000:
        return False, "Please enter a realistic skincare budget between PKR 100 and PKR 250,000."
    return True, ""
