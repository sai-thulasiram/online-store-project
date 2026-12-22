"""
01_check_setup.py - Check that every tool for the project is installed
=======================================================================

WHY are we doing this?
    Before writing any real code we need to know the computer can run the
    project. If Flask or Git is missing we want to find out on day 1, not on
    the day we start building the shop. This also gives evidence for the
    "hardware and software requirements" part of the Analysis: we can show
    exactly which versions we are using.

WHAT does it do?
    It runs four checks and prints PASS or FAIL for each one:
        1. Is the Python version new enough (3.10 or later)?
        2. Is the Flask library installed?
        3. Is the sqlite3 database module available?
        4. Is Git installed?

HOW does it do it?
    - Each check is a separate function that returns two values:
      True/False (did it pass?) and a message to show the user.
    - The functions are stored in a list, and a for loop runs each one.
      This means adding a new check later only needs one new function
      and one new item in the list.

HOW to run it:
    python3 01_check_setup.py        (Mac)
    python 01_check_setup.py         (Windows)
"""

import sys       # gives us information about the Python interpreter itself
import shutil    # has a function to find programs installed on the computer
import sqlite3   # Python's built-in database module (no install needed)


# The oldest Python version we accept, written as (major, minor).
# A tuple is used because Python can compare tuples item by item,
# so (3, 12) >= (3, 10) is True.
MINIMUM_PYTHON = (3, 10)


def check_python_version():
    """Return (passed, message) for the Python version check."""
    # sys.version_info holds the version numbers, e.g. (3, 12, 7, ...).
    # We only need the first two, so we slice [:2].
    current = sys.version_info[:2]
    version_text = f"{current[0]}.{current[1]}"

    if current >= MINIMUM_PYTHON:
        return True, f"Python {version_text} found"
    return False, f"Python {version_text} is too old - install 3.10 or later"


def check_flask():
    """Return (passed, message) for the Flask check."""
    # We TRY to import Flask. If it is not installed, Python raises an
    # ImportError instead of crashing the whole program, we catch it and
    # report a helpful message. This is called exception handling.
    try:
        from importlib.metadata import version
        import flask  # noqa: F401  (imported only to prove it exists)
        return True, f"Flask {version('flask')} found"
    except ImportError:
        return False, "Flask not found - run: python -m pip install flask (on a Mac: python3 -m pip install flask)"


def check_sqlite():
    """Return (passed, message) for the SQLite check."""
    # sqlite3 comes with Python, but we still check the version so we can
    # record it in the Analysis.
    return True, f"SQLite {sqlite3.sqlite_version} found"


def check_git():
    """Return (passed, message) for the Git check."""
    # shutil.which searches the computer for a program by name.
    # It returns the program's location, or None if it cannot find it.
    location = shutil.which("git")
    if location is None:
        return False, "Git not found - install it from git-scm.com"
    return True, f"Git found at {location}"


def main():
    """Run every check and print a summary."""
    # A list of the check functions themselves (note: no brackets after the
    # names, so we store the functions rather than call them here).
    checks = [check_python_version, check_flask, check_sqlite, check_git]

    print("Project setup check")
    print("-------------------")

    failures = 0
    for check in checks:
        passed, message = check()          # now we call each function
        label = "PASS" if passed else "FAIL"
        print(f"[{label}] {message}")
        if not passed:
            failures += 1

    print()
    if failures == 0:
        print("Everything is ready. Take a screenshot of this for your evidence.")
    else:
        print(f"{failures} check(s) failed. Fix them, then run this again.")


# This line means: only run main() when this file is run directly.
# If another file imports this one, main() will NOT run automatically.
if __name__ == "__main__":
    main()
