# mellea-nl2sql
FIU Student Mellea Project: Ask-Your-Database

Ask a real database questions in plain English and get real answers back — built with Mellea so the generated SQL is validated and automatically repaired if it's wrong.

## Setup
Python 3.11+
pip install mellea
A backend: Ollama running an IBM Granite model locally, or a hosted Granite endpoint
Pick a database

## How to contribute
Fork this repo, pick an open issue, and open a pull request. The interface (CLI, notebook, or web app) is your team's choice

## Running the benchmark
Measures how accurate the system is on the 32 questions in `tests/questions.json`.

1. Build the database: `py data/_load.py`
2. Start Ollama and pull a model, e.g. `ollama pull granite3.3:8b`
3. set the model: `Export OLLAMA_MODEL=granite3.3:8b`
4. From the repo root run: `py tests/run_benchmark.py`

It prints PASS/FAIL per question, accuracy per category, and a final line like
`Accuracy: 21/32 = 65.6%`. Per-question results are saved to `tests/results.json`.
A question passes if the system's SQL returns the same rows as the gold SQL
(row order only matters when the gold SQL has an ORDER BY). Unanswerable
questions pass if the system refuses.