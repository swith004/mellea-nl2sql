# mellea-nl2sql
FIU Student Mellea Project: Ask-Your-Database

Ask questions about a database in plain English and get answers back. Mellea generates SQL, checks that the query runs against the database, and retries invalid queries.

## Setup

Python 3.11+

Install the project dependencies:

```bash
python -m pip install -r requirements.txt
```

Configure a Mellea-supported model backend, such as Ollama running an IBM Granite model locally or a hosted Granite endpoint.

Build the MovieLens SQLite database from the CSV files in `samples/`:

```bash
python db_setup.py
```

This creates `movielens.db` in the repository root.

## Run and test the query-generation example

Run the example from the repository root:

```bash
python query_gen_test.py
```

The script asks for the MovieLens movie with the highest average rating. Mellea requires the generated query to parse and execute against the database; invalid queries are rejected and retried. The script then validates the query before executing it and prints the SQL, validation status, and result.

## How to contribute

Fork this repo, pick an open issue, and open a pull request. The interface (CLI, notebook, or web app) is your team's choice.
