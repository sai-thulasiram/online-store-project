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
    - Money is turned into whole pence ("1.45" -> 145) without using floats,
      so it is always exact.
    - Validation only checks that data is SENSIBLE, not that it is TRUE.
      "AG1 2BX" may look right but not be a real address.

    This file started as the Phase 2 prototype. Added during development:
    validate_required (iteration 2), validate_phone (iteration 2, after a
    failed test), validate_price and validate_stock (iteration 5).

HOW to run it:
    app.py uses this file. To try it on its own: python3 validation.py
"""

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 100
MAX_EMAIL_LENGTH = 100
MAX_QUANTITY = 99
MAX_PRICE_PENCE = 100000            # 1000 pounds: nothing in the shop costs more
MAX_STOCK = 9999

DIGITS = "0123456789"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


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


def validate_price(text):
    """Turn a price in pounds into whole pence: "1.45" -> 145, "2" -> 200.

    Mr Mehta types prices in pounds, but the database stores pence (N5).
    Floats are not used, because 1.45 cannot be stored exactly in binary.
    Instead the text is split at the dot into pounds and pence.
    """
    text = text.strip().replace("£", "")
    pounds, dot, pence = text.partition(".")
    if pounds == "":
        pounds = "0"                 # ".99" means 0 pounds 99 pence
    if dot == "":
        pence = "00"                 # "2" means 2 pounds exactly
    # Every character must be a digit, with 1 or 2 digits of pence.
    # The pounds part is limited to 4 digits before int() is used.
    if (len(pounds) > 4 or len(pence) == 0 or len(pence) > 2
            or not is_all_digits(pounds) or not is_all_digits(pence)):
        return None, "Enter a price like 1.45"
    # "1.5" means 1 pound 50, not 1 pound 5. Iteration 5, test B19, found
    # that this line was missing and 1.5 was saved as 105p.
    if len(pence) == 1:
        pence = pence + "0"
    total = int(pounds) * 100 + int(pence)
    if total <= 0 or total > MAX_PRICE_PENCE:
        return None, "The price must be more than £0 and at most £1000"
    return total, None


def validate_stock(text):
    """Type check and range check: a whole number from 0 to 9999."""
    text = text.strip()
    if not is_all_digits(text) or len(text) > 4:
        return None, "Stock must be a whole number from 0 to 9999"
    return int(text), None


def main():
    tests = [
        (validate_email, ["Sam@Example.com", "sam.example.com", ""]),
        (validate_password, ["longenough", "short"]),
        (validate_phone, ["07700 900123", "abc", "0770"]),
        (validate_quantity, ["1", "99", "0", "100", "-1", "abc"]),
        (validate_postcode, ["AG1 2BX", "ag2 4dt", "12345", ""]),
        (validate_price, ["1.45", "1.5", "2", "0", "abc", "1.456"]),
        (validate_stock, ["0", "12", "-1", "abc"]),
    ]
    for function, inputs in tests:
        print(function.__name__)
        for text in inputs:
            value, error = function(text)
            print(f"  {text!r:<20} {'OK: ' + str(value) if error is None else error}")


if __name__ == "__main__":
    main()
