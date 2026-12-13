"""
04_questionnaire_summary.py - Turn questionnaire answers into evidence
======================================================================

WHY are we doing this?
    The Analysis needs research evidence from stakeholders. A questionnaire
    gives lots of answers, but a pile of raw answers is hard to read.
    Counting them ("8 out of 12 people would order online") gives clear
    evidence that can be quoted in the write-up and used to justify
    requirements and success criteria.

WHAT does it do?
    It reads a CSV file of questionnaire answers (one row per person, one
    column per question) and, for each question, prints:
        - how many people gave each answer,
        - that number as a percentage,
        - a simple text bar so the most common answer stands out.

HOW does it do it?
    - The csv module reads the file. csv.DictReader turns each row into a
      dictionary, e.g. {"Device": "Phone", "WouldOrderOnline": "Yes", ...}.
    - For each question we use a dictionary as a tally chart:
      the key is the answer, the value is how many times we have seen it.
    - The tallies are then sorted from most to least common and printed.

HOW to run it:
    python3 04_questionnaire_summary.py                 (uses the sample file)
    python3 04_questionnaire_summary.py my_answers.csv  (uses your own file)

    Google Forms and Microsoft Forms can both export answers as a CSV file.

NOTE: questionnaire_sample.csv contains MADE-UP answers for practice only.
      Never present sample data as real research.
"""

import csv
import os
import sys

# Columns that are not questions, so we do not tally them.
IGNORED_COLUMNS = {"Timestamp", "ResponseID"}

BAR_WIDTH = 20   # number of characters for a 100% bar


def load_responses(file_path):
    """Read the CSV file and return a list of dictionaries (one per person)."""
    # encoding="utf-8-sig" also copes with the hidden marker that Excel
    # sometimes adds to the start of CSV files.
    with open(file_path, newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def tally_answers(responses, question):
    """Count how many times each answer was given to one question."""
    counts = {}
    for response in responses:
        answer = response[question].strip()   # strip() removes stray spaces
        if answer == "":
            answer = "(no answer)"            # keep blanks visible, not hidden
        # get(answer, 0) returns the current count, or 0 if this is the
        # first time we have seen this answer.
        counts[answer] = counts.get(answer, 0) + 1
    return counts


def print_summary(question, counts, total):
    """Print one question's results as a small table with text bars."""
    print(question)
    print("-" * len(question))

    # sorted(..., key=..., reverse=True) orders the answers by their count,
    # biggest first. counts.items() gives (answer, count) pairs.
    for answer, count in sorted(counts.items(), key=lambda pair: pair[1], reverse=True):
        percentage = count / total * 100
        bar = "#" * round(count / total * BAR_WIDTH)
        print(f"  {answer:<30}{count:>3}  {percentage:5.1f}%  {bar}")
    print()


def main():
    # Use a file name given on the command line, or the sample file if none.
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
    else:
        file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "questionnaire_sample.csv")

    if not os.path.exists(file_path):
        print(f"Cannot find {file_path}")
        return

    responses = load_responses(file_path)
    total = len(responses)
    if total == 0:
        print("The file has no responses.")
        return

    print(f"Questionnaire summary: {total} responses from {os.path.basename(file_path)}\n")

    # The first row of the CSV holds the question names (the dictionary keys).
    questions = [q for q in responses[0].keys() if q not in IGNORED_COLUMNS]
    for question in questions:
        counts = tally_answers(responses, question)
        print_summary(question, counts, total)


if __name__ == "__main__":
    main()
