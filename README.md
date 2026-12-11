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

It calls Group 4's `generate_sql_query` from `query_generation.py`, with the same schema and the same prompt wording as the Mellea version, but with no requirements and no repair strategy. So the only difference between the baseline and the Mellea version is Mellea's validate-and-repair.

| File | What it does |
|---|---|
| `baseline.py` | `generate_sql(question)` asks Granite for SQL once, with no validation and no retries |
| `run_baseline.py` | Runs every question in `tests/questions.json` and saves the SQL, and whether it ran, to `results/baseline_sql.json` |
| `tests/questions.json` | Group 2's 32 questions (#9), with `gold_sql` + `expected_rows` filled in by `tests/gold_sql.py` |

### Run it

Follow **Setup** and **Database setup** above (`python load_movielens.py` builds `data/movielens.db`), make sure Ollama is running, then:

```bash
ollama pull granite4.1:3b
python run_baseline.py       # about 2-3 minutes
```

### Latest result

Dec 11, 2026, `granite4.1:3b`, after switching to Group 4's prompt:

- SQL produced for **32/32** questions
- **29** ran, **3** crashed (q029, q030, q031)
- Some queries that ran are still wrong. For example, q032 asks for box-office revenue, which the database doesn't have; the model summed ratings instead.

"Ran" doesn't mean "correct": a query can run and still return the wrong answer. Accuracy is measured in #16.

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

### Result (Dec 11, 2026, granite4.1:3b)

Database built with `load_movielens.py`; baseline uses Group 4's prompt, one try, no checks.

| Metric | Baseline |
|---|---|
| **Accuracy** | **16/32 (50.0%)** |
| **Failure rate** (query crashed) | **3/32 (9.4%)** |

- Wrong: q007, q014, q015, q017, q020, q021, q022, q023, q024, q025, q027, q028, q032. Crashed: q029, q030, q031.
- The baseline wrote a query for all 3 trick questions (a made-up `users` table, a made-up `director` column, summed ratings as "revenue") instead of saying it can't answer.
- On Nov 28, with our own shorter prompt, the same model scored 23/32. Switching to Group 4's prompt (so the baseline and Mellea see the same prompt) lowered it to 16/32.
- Heads-up: the questions were written for the big MovieLens, but this is the small one. q015, q020 and q029 have no matching data here, so their right answer is "no rows", and a query that finds nothing gets credit.

## Group 3: Benchmark (issue #14)

Baseline vs. Mellea, 2 Granite sizes, same 32 questions, same database.

- **baseline**: Group 4's prompt (`generate_sql_query`, #12), one try, no checks
- **mellea**: the same prompt, but the SQL has to run. If it crashes, the SQLite error goes back to the model, up to 3 tries (`RepairTemplateStrategy`)

Both systems see the exact same prompt: the "SQL must run" rule is written into it either way, but only checked on the Mellea side. So the only difference is Mellea's checking and retrying.

```bash
python load_movielens.py                              # once (see Database setup)
python benchmark.py --models granite4.1:3b granite4:1b
python benchmark.py --limit 3   # quick test
python benchmark.py --regrade   # re-grade saved results, no models
```

Writes `results/benchmark.json` + `results/benchmark.md`.

### Results (Dec 11, 2026, temp 0, database from `load_movielens.py`)

| Model | System | Ran | Crashed | Accuracy | Avg tries | Avg sec |
|---|---|---|---|---|---|---|
| granite4.1:3b | baseline | 28/32 | 4 | 19/32 (59%) | 1.0 | 1.0 |
| granite4.1:3b | mellea | **29/32** | **3** | 19/32 (59%) | 1.22 | 1.0 |
| granite4:1b | baseline | 29/32 | 3 | 21/32 (66%) | 1.0 | 1.6 |
| granite4:1b | mellea | 29/32 | 3 | 21/32 (66%) | 1.19 | 1.4 |

Graded with `scorer.py` + the #16 answer key. Reproducible: rebuilding the database with `load_movielens.py` and running `--regrade` gives this exact table.

### What Mellea did (and didn't do)

- **Crashes:** 3b went from 4 crashes to 3. On q032 the repair loop turned a crashing query into one that runs, but it's still wrong (the database has no revenue data). 1b had no change.
- **Accuracy:** no change on either model. Mellea's check only asks "does the SQL run?", and most of the baseline's wrong answers already ran (9 of 13 on 3b). Mellea can't catch SQL that runs but answers the wrong question.
- **Where the retries went:** almost all extra tries were spent on questions the database can't answer (q029-q032) or on a query the model couldn't fix (1b q016). Retrying can't fix a missing table.
- **No harm:** Mellea never turned a right answer into a wrong one.
- **Next step:** checks that look at meaning, not just "does it run", e.g. "use only columns in the schema" or a refusal option for unanswerable questions (open question in #22).

### Notes

- granite4.1:8b ran out of memory on a student laptop, so the second size is Granite 4.0 1b.
- The 3b baseline here (19/32) differs from #16 (16/32) because the benchmark runs at temperature 0 and its prompt includes the "SQL must run" rule line; #16 grades `run_baseline.py`'s output.
- q015, q020, q029 have no data in MovieLens small, so an empty result counts as right. Same for every system, so it doesn't change baseline vs. Mellea.
- q012, q023, q028 depend on tie order; the table above was checked on a fresh `load_movielens.py` build.
