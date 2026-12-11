"""Issue #15: Plain-prompt SQL generator (no validation).

The "before" version: ask the model once, return whatever SQL it writes.
No checks, no retries.

It reuses Group 4's merged code in query_generation.py (#12): the same
database path, the same schema text and the same prompt (generate_sql_query).
The only difference from the Mellea version is that we pass no requirements
and no strategy, so Mellea makes one call and checks nothing.
"""
import re
import sqlite3

import mellea

from query_generation import (
    DEFAULT_DATABASE_PATH,
    generate_sql_query,
    get_database_schema,
    unwrap_generated_sql,
)

MODEL_ID = "granite4.1:3b"

m = mellea.start_session(backend_name="ollama", model_id=MODEL_ID)


def load_schema() -> str:
    """Read the table definitions from data/movielens.db (read-only)."""
    if not DEFAULT_DATABASE_PATH.exists():
        raise SystemExit("data/movielens.db not found. Run: python load_movielens.py")
    con = sqlite3.connect(f"{DEFAULT_DATABASE_PATH.as_uri()}?mode=ro", uri=True)
    try:
        return get_database_schema(con)
    finally:
        con.close()


SCHEMA = load_schema()


def generate_sql(question: str) -> str | None:
    """Return the model's SQL for the question, from a single call.

    The return type allows None (a refusal), which is the shape Group 2's
    scorer (#11) expects. This baseline never refuses on its own: its prompt
    is Group 4's, which has no refusal option.
    """
    # No requirements and no strategy: one call, nothing checked or retried.
    answer = generate_sql_query(m=m, topic=question, schema=SCHEMA)
    return strip_code_fences(unwrap_generated_sql(str(answer)))


def strip_code_fences(text: str) -> str:
    """Remove Markdown ```sql ... ``` wrappers if the model added them.

    This is cleanup, not validation: the SQL itself is never checked or changed.
    """
    match = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    return (match.group(1) if match else text).strip()


if __name__ == "__main__":
    print(generate_sql("What is the average rating of 'Toy Story (1995)'?"))
