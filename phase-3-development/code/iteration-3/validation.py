"""
validation.py - Checking what users type
========================================

WHY are we doing this?
    Users make mistakes, and some try to break a system on purpose. Every
    input is checked on the server before it is used or saved. (Checks in the
    browser, like min="1" on a number box, are only a help: they can be
    switched off, so they are never relied on.)

WHAT does it do?
    Each function checks one kind of input and returns TWO values:
        Good input -> (cleaned value, None)
        Bad input  -> (None, "message to show the user")
    The page that called it shows the message next to the box.

HOW does it do it?
    - Presence, length, type, range and format checks, as in the theory course.
    - Validation only checks that data is SENSIBLE, not that it is TRUE.
      An email address can look right but not exist.

    This file started as the Phase 2 prototype. Added during development:
    validate_required (iteration 2) and validate_phone (iteration 2, after a
    failed test).

HOW to run it:
    app.py uses this file. To try it on its own: python3 validation.py
"""

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 100
MAX_EMAIL_LENGTH = 100
MAX_QUANTITY = 99

DIGITS = "0123456789"


def is_all_digits(text):
    """True if text is not empty and every character is 0 to 9.

    Used by the type checks below. It refuses "-1" (the minus sign),
    "2.5" (the dot), "abc" and "".
    """
    if text == "":
        return False
    for character in text:
        if character not in DIGITS:
            return False
    return True


def validate_required(text, label, max_length):
    """Presence check and length check for a plain text box.

    label is used in the message, e.g. "your name" -> "Enter your name".
    """
    text = text.strip()
    if text == "":
        return None, f"Enter {label}"
    if len(text) > max_length:
        return None, f"This must be {max_length} characters or fewer"
    return text, None


def validate_email(text):
    """Simple format check: one @, with a dot in the part after it."""
    email = text.strip().lower()
    if email == "":
        return None, "Enter your email address"
    if len(email) > MAX_EMAIL_LENGTH:
        return None, f"Email must be {MAX_EMAIL_LENGTH} characters or fewer"
    name, _at, domain = email.partition("@")
    if (email.count("@") != 1 or " " in email or name == "" or "." not in domain
            or domain.startswith(".") or domain.endswith(".")):
        return None, "Enter an email address like name@example.com"
    return email, None


def validate_password(text):
    """Length check. Spaces are allowed, so the password is not changed."""
    if len(text) < MIN_PASSWORD_LENGTH:
        return None, f"Password must be at least {MIN_PASSWORD_LENGTH} characters"
    if len(text) > MAX_PASSWORD_LENGTH:
        return None, f"Password must be {MAX_PASSWORD_LENGTH} characters or fewer"
    return text, None


def validate_phone(text):
    """UK phone number: 10 or 11 digits. Spaces are allowed and removed.

    Added in iteration 2: test B17 showed that "abc" was accepted as a phone
    number when only a presence check was used.
    """
    phone = text.replace(" ", "")
    if phone == "":
        return None, "Enter your phone number"
    if not is_all_digits(phone):
        return None, "Enter a phone number using digits, like 07700 900123"
    if len(phone) < 10 or len(phone) > 11:
        return None, "A phone number has 10 or 11 digits"
    return phone, None


def validate_quantity(text):
    """Type check, then range check: a whole number from 1 to 99."""
    text = text.strip()
    if not is_all_digits(text):                    # type check
        return None, "Quantity must be a whole number"
    # Range check. Leading zeros are removed ("007" is 7). The length is
    # checked before int() so that a huge pasted number is never converted.
    digits = text.lstrip("0")
    if digits == "" or len(digits) > 2:
        return None, f"Quantity must be from 1 to {MAX_QUANTITY}"
    return int(digits), None


def main():
    tests = [
        (validate_email, ["Sam@Example.com", "sam.example.com", ""]),
        (validate_password, ["longenough", "short"]),
        (validate_phone, ["07700 900123", "abc", "0770"]),
        (validate_quantity, ["1", "99", "0", "100", "-1", "abc"]),
    ]
    for function, inputs in tests:
        print(function.__name__)
        for text in inputs:
            value, error = function(text)
            print(f"  {text!r:<20} {'OK: ' + str(value) if error is None else error}")


if __name__ == "__main__":
    main()
