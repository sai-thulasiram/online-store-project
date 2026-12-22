# Phase 4: Testing and Evaluation - Training Material

1. Open `Phase-4-Testing-Evaluation-Guide.html` and read Part A.
2. Run the two programs below and read their WHY / WHAT / HOW notes.
3. Work through Part B: the tests you run yourself, with other people, and with your stakeholder.
4. Read section 4 of `../project-report/Project-Report.html` alongside Part C (Evaluation).
5. Use the checklist in Part D.

| Command (from the `code` folder) | What it does |
|---|---|
| `python3 final_tests.py` | Runs 69 tests on the finished system: algorithms, every development test again, robustness, security and database rules. Saves `test_results.csv`. |
| `python3 performance_test.py` | Times the pages with 450 products, and compares merge sort with bubble sort. |

Both programs test the finished application in
`../phase-3-development/code/iteration-5`. They use a temporary database,
so your own `shop.db` is never changed.

`usability_test_record.csv` is a blank sheet for timing real people (test C3).

On Windows, type `python` instead of `python3`.

Your report and code must be your own work about your own project.
