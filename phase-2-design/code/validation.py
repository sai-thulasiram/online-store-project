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
    - The postcode check turns each character into L (letter) or D (digit).
      "AG1" becomes "LLD". That "shape" is looked up in a set of valid shapes.

    Validation only checks that data is SENSIBLE, not that it is TRUE.
    "AG1 2BX" may have a valid format but not be a real address.

HOW to run it:
    python3 validation.py
"""

MIN_PASSWORD_LENGTH = 8
MAX_QUANTITY = 99

# The six shapes allowed for the first part of a UK postcode.
OUTWARD_SHAPES = {"LD", "LDD", "LLD", "LLDD", "LDL", "LLDL"}
INWARD_SHAPE = "DLL"                # the last three characters, e.g. 2BX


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
    # isdecimal() is False for "", "-1", "2.5" and "abc".
    # isascii() keeps out digits from other alphabets.
    if not (text.isascii() and text.isdecimal()):
        return None, "Quantity must be a whole number"
    # The length is checked first so that a huge number is never converted.
    digits = text.lstrip("0")
    if digits == "" or len(digits) > 2:
        return None, f"Quantity must be from 1 to {MAX_QUANTITY}"
    return int(digits), None


def get_shape(text):
    """Turn text into a pattern: letter = L, digit = D, anything else = ?"""
    shape = ""
    for character in text:
        if "A" <= character <= "Z":
            shape += "L"
        elif "0" <= character <= "9":
            shape += "D"
        else:
            shape += "?"
    return shape


def validate_postcode(text):
    """Check the format and return it tidied up, e.g. 'ag12bx' -> 'AG1 2BX'."""
    compact = text.upper().replace(" ", "")
    if compact == "":
        return None, "Enter your postcode"
    outward = compact[:-3]          # everything except the last three
    inward = compact[-3:]           # the last three characters
    if get_shape(outward) not in OUTWARD_SHAPES or get_shape(inward) != INWARD_SHAPE:
        return None, "Enter a valid UK postcode, like AG1 2BX"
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
