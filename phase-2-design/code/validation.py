"""
validation.py - Checking what users type
========================================

WHY are we doing this?
    Users make mistakes, and some try to break a system on purpose. Every
    input must be checked before it is used or saved.

WHAT does it do?
    Four functions check an email address, a password, a quantity and a
    postcode. Each returns TWO values: (cleaned value, error message).
        Good input -> (value, None)
        Bad input  -> (None, "message to show the user")

HOW does it do it?
    - Presence, length, range and format checks, as in the theory course.
    - The postcode check uses a length check (5 to 7 characters without the
      space), then checks the first character is a letter and the last three
      are a digit followed by two letters, like "2BX".

    Validation only checks that data is SENSIBLE, not that it is TRUE.
    "AG1 2BX" may have a valid format but not be a real address.

HOW to run it:
    python3 validation.py
"""

MIN_PASSWORD_LENGTH = 8
MAX_QUANTITY = 99

DIGITS = "0123456789"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def validate_email(text):
    """Simple format check: one @, with a dot in the part after it."""
    email = text.strip().lower()
    if email == "":
        return None, "Enter your email address"
    name, _at, domain = email.partition("@")
    if (email.count("@") != 1 or " " in email or name == "" or "." not in domain
            or domain.startswith(".") or domain.endswith(".")):
        return None, "Enter an email address like name@example.com"
    return email, None


def validate_password(text):
    """Length check. Spaces are allowed, so the password is not changed."""
    if len(text) < MIN_PASSWORD_LENGTH:
        return None, f"Password must be at least {MIN_PASSWORD_LENGTH} characters"
    return text, None


def validate_quantity(text):
    """Type check, then range check: a whole number from 1 to 99."""
    text = text.strip()
    # Type check: every character must be a digit. This refuses "",
    # "-1" (the minus sign), "2.5" (the dot) and "abc".
    if text == "":
        return None, "Quantity must be a whole number"
    for character in text:
        if character not in DIGITS:
            return None, "Quantity must be a whole number"
    # Range check. Leading zeros are removed ("007" is 7). The length is
    # checked before int() so that a huge pasted number is never converted.
    digits = text.lstrip("0")
    if digits == "" or len(digits) > 2:
        return None, f"Quantity must be from 1 to {MAX_QUANTITY}"
    return int(digits), None


def validate_postcode(text):
    """Check the format and return it tidied up, e.g. 'ag12bx' -> 'AG1 2BX'."""
    compact = text.upper().replace(" ", "")
    if compact == "":
        return None, "Enter your postcode"
    # Length check, then format check. A UK postcode has 5 to 7 characters
    # without the space. It starts with a letter and ends with a digit and
    # two letters, e.g. AG1 2BX.
    if (len(compact) < 5 or len(compact) > 7
            or compact[0] not in LETTERS
            or compact[-3] not in DIGITS
            or compact[-2] not in LETTERS
            or compact[-1] not in LETTERS):
        return None, "Enter a valid UK postcode, like AG1 2BX"
    outward = compact[:-3]          # everything except the last three
    inward = compact[-3:]           # the last three characters
    return f"{outward} {inward}", None


def main():
    tests = [
        (validate_email, ["Sam@Example.com", "sam.example.com", ""]),
        (validate_password, ["longenough", "short"]),
        (validate_quantity, ["1", "99", "0", "100", "-1", "abc"]),
        (validate_postcode, ["AG1 2BX", "ag2 4dt", "12345", ""]),
    ]
    for function, inputs in tests:
        print(function.__name__)
        for text in inputs:
            value, error = function(text)
            print(f"  {text!r:<20} {'OK: ' + str(value) if error is None else error}")


if __name__ == "__main__":
    main()
