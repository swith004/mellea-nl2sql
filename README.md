# mellea-nl2sql
FIU Student Mellea Project: Ask-Your-Database

Ask questions about a database in plain English and get answers back. Mellea generates SQL, checks that the query runs against the database, and retries invalid queries.

## Setup
This project requires Python 3.11+ and uv for managing dependencies.

Clone the repository:

git clone https://github.com/swith004/mellea-nl2sql.git
cd mellea-nl2sql

Create a virtual environment:
```bash
uv python install 3.11
uv venv --python 3.11
```
Activate the environment:

Mac/Linux:
```bash
source .venv/bin/activate
```
Windows:
```bash
.venv\Scripts\Activate.ps1
```
Install the dependencies:
```bash
uv pip install -r requirements.txt
```
To check that Mellea installed correctly:
```bash
python -c "import mellea; print('Mellea installed successfully')"
```
Ollama and an IBM Granite model are used for the LLM backend.

## How to contribute
Fork this repo, pick an open issue, and open a pull request. The interface (CLI, notebook, or web app) is your team's choice

## Database

This project uses the MovieLens Latest Small dataset,
published by GroupLens Research at the University of Minnesota.

Dataset:
https://grouplens.org/datasets/movielens/latest/

Download:
https://files.grouplens.org/datasets/movielens/ml-latest-small.zip

### Database setup

Download and extract the dataset:

```bash
mkdir -p data
curl -L --fail -o data/ml-latest-small.zip https://files.grouplens.org/datasets/movielens/ml-latest-small.zip
unzip -q data/ml-latest-small.zip -d data
```

Create and populate the SQLite database:

```bash
python load_movielens.py
```

The database is generated at `data/movielens.db`.

Running the script lists the loaded tables and their row counts.

### Database schema

**movies**
- movieId: INTEGER, primary key
- title: TEXT
- genres: TEXT (pipe-separated genres)

**ratings**
- userId: INTEGER
- movieId: INTEGER, foreign key to movies
- rating: REAL (0.5 to 5.0)
- timestamp: INTEGER (Unix timestamp)
- Primary key: (userId, movieId)

**tags**
- userId: INTEGER
- movieId: INTEGER, foreign key to movies
- tag: TEXT
- timestamp: INTEGER (Unix timestamp)

**links**
- movieId: INTEGER, primary key and foreign key to movies
- imdbId: TEXT
- tmdbId: INTEGER

### Relationships

`ratings.movieId`, `tags.movieId`, and `links.movieId`
reference `movies.movieId`.

MovieLens provides anonymized user IDs but no separate users table.

### Data attribution

Dataset: MovieLens Latest Small, GroupLens Research,
University of Minnesota.

Harper, F. M., & Konstan, J. A. (2015).
The MovieLens Datasets: History and Context.
ACM Transactions on Interactive Intelligent Systems, 5(4).
https://doi.org/10.1145/2827872

See the original dataset README for usage and redistribution conditions.

## Run the query-generation example

Run the example from the repository root:

```bash
python query_example.py
```

The script asks for the MovieLens movie with the highest average rating. Mellea requires the generated query to parse and execute against the database; invalid queries are rejected and retried. The script then validates the query before executing it and prints the SQL, validation status, and result.

## Group 3: Baseline (issue #15)

The "before Mellea" version: the model writes SQL once, with no checking and no retries.

| File | What it does |
|---|---|
| `baseline.py` | `generate_sql(question)` asks Granite for SQL once (`strategy=None`, so no validation). It reads the table definitions from `data/movielens.db`, the same way Group 4's Mellea version does, so both are told about the same tables. |
| `scripts/setup_db.py` | Downloads MovieLens "small" and builds `data/movielens.db` (same tables as Group 4's) |
| `run_baseline.py` | Runs every question in `tests/questions.json` and saves results to `results/baseline_sql.json` |
| `tests/questions.json` | Group 2's 32 questions, copied from their PR #18, with `gold_sql` + `expected_rows` filled in by `tests/gold_sql.py` |

### Run it

You need Python 3.11+ and [Ollama](https://ollama.com) running.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama pull granite4.1:3b

python scripts/setup_db.py   # once: builds data/movielens.db
python run_baseline.py       # about 2-3 minutes
```

### Latest result (Nov 28, 2026, granite4.1:3b)

- SQL produced for **32/32** questions
- **29** ran, **3** crashed (q023, q031, q032)
- "Ran" doesn't mean "correct." For example, q030 asks for a user's age (the database has no ages); the SQL ran but made up an answer. Accuracy is measured in #16.

## Group 3: Baseline score (issue #16)

Group 2's answer key (#10) and scorer (#11) aren't written yet, so we wrote our own to be able to grade.

| File | What it does |
|---|---|
| `tests/gold_sql.py` | The answer key: the correct SQL for each question. Run it to fill `gold_sql` and `expected_rows` in `tests/questions.json` |
| `scorer.py` | `score(generate_fn)` runs a generator on every question and grades it; `is_correct()` grades one answer |
| `score_baseline.py` | Grades the saved baseline SQL in `results/baseline_sql.json` (no model needed) and writes `results/baseline_score.json` |

```bash
python run_baseline.py     # needs Ollama
python score_baseline.py
```

**How answers are graded:** the model's result must contain the same rows as the answer key's (row order doesn't matter, extra columns are fine, numbers compared to 2 decimals). For ties (q017, q023) any of the tied answers counts. The 3 trick questions (q030-q032) only count as right if the model doesn't write a query, since the database can't answer them.

### Result (Nov 28, 2026, granite4.1:3b)

| Metric | Baseline |
|---|---|
| **Accuracy** | **23/32 (71.9%)** |
| **Failure rate** (query crashed) | **3/32 (9.4%)** |

- Wrong: q017, q021, q022, q024, q025, q030. Crashed: q023, q031, q032.
- The baseline wrote a query for all 3 trick questions (made-up `director` / `box_office` columns, a made-up age) instead of saying it can't answer.
- Heads-up: the questions were written for the big MovieLens, but this is the small one. q015, q020 and q029 have no matching data here, so their right answer is "no rows", and a query that finds nothing gets credit.

## Group 3: Benchmark (issue #14)

Baseline vs. Mellea, 2 Granite sizes, same 32 questions, same DB.

- **baseline**: one shot, no checks (`baseline.py`)
- **mellea**: SQL has to run. If it crashes, the error goes back to the model, up to 3 tries

```bash
python benchmark.py --models granite4.1:3b granite4:1b
python benchmark.py --limit 3   # quick test
python benchmark.py --regrade   # re-grade saved results, no models
```

Writes `results/benchmark.json` + `results/benchmark.md`.

### Results (temp 0, CPU laptop)

> Results use the DB from `scripts/setup_db.py`. main's `load_movielens.py` skips the `ratingId`/`tagId` columns, so 9 saved queries crash there and `--regrade` won't match. Build the DB with `setup_db.py` first.

| Model | System | Ran | Crashed | Accuracy | Avg tries | Avg sec |
|---|---|---|---|---|---|---|
| granite4.1:3b | baseline | 28/32 | 4 | 22/32 (69%) | 1.0 | 18.2 |
| granite4.1:3b | mellea | **30/32** | **2** | **24/32 (75%)** | 1.16 | 13.8 |
| granite4:1b | baseline | 29/32 | 3 | 26/32 (81%) | 1.0 | 26.8 |
| granite4:1b | mellea | 29/32 | 3 | 26/32 (81%) | 1.19 | 14.2 |

Graded with `scorer.py` + the #16 answer key.

### Takeaways

- **3b:** crashes 4 → 2, accuracy 22 → 24. Fixed q023 and q027 from the error message.
- **1b:** no change (26 → 26). Fixed q016, but made up a user's age on q030.
- **1b beats 3b** because it says "can't answer" on the trick questions (q030-q032). The 3b invents columns like `director`.
- Mellea fixes SQL that crashes, not SQL that runs but answers wrong. Next step: a "schema columns only" requirement.
- The 3b baseline here differs by ~1 question from #16; separate runs, model output varies a bit.

### Notes

- granite4.1:8b ran out of memory on a laptop, so the small model is Granite 4.0 1b.
- Mellea side is our own validate + repair loop. Swap in Group 4's (#12/#13) once merged.

### Heads-up on grading

- q015, q020, q029 have no data in MovieLens small, so an empty result counts as right. +3 for every system, doesn't change baseline vs. Mellea.
- q012, q023, q028 depend on tie order, so a different DB build can grade them differently.
