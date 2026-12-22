# Phase 3: Development - Training Material

1. Open `Phase-3-Development-Guide.html` and read Part A.
2. Work through the five iterations in Part B. For each one, run the code in the
   matching `code/iteration-N` folder, read the files, then run its tests.
3. After each iteration, read the matching part of section 3 in
   `../project-report/Project-Report.html`.
4. Answer the "Your turn" questions for your own project, then use the checklist in Part D.

Each `iteration-N` folder is a complete, working program: the state of the
project at the END of that iteration. Compare two folders to see exactly what
was added.

| Folder | What it adds | Tests |
|---|---|---|
| `code/iteration-1` | Database, categories, product list | B1, B2 |
| `code/iteration-2` | Register, log in, log out | + B3 to B6, B17 |
| `code/iteration-3` | Search, sort, basket | + B7, B8, B16 |
| `code/iteration-4` | Checkout, my orders | + B9 to B12, B18, B20 |
| `code/iteration-5` | Admin pages, sales summary (the finished system) | + B13 to B15, B19 |

To run any iteration (on Windows type `python` instead of `python3`):

```
cd code/iteration-1
python3 setup_database.py
python3 app.py
```

Then open http://127.0.0.1:5000 in a browser. Press Ctrl+C in the terminal to stop.
Iteration 5's setup asks you to choose an admin email and password.

To run the tests: `python3 test_iteration_1.py` (and so on). Each test file also
runs the tests of every earlier iteration.

The only library needed is Flask (`python3 -m pip install flask`).

Your report and code must be your own work about your own project.
