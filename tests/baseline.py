"""Plain LLM -> SQL baseline (no validation, no repair). Calls local Ollama.
Swap this out later for the Mellea version: just keep generate_sql()'s signature.
"""
import json
import os
import re
import urllib.request

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
MODEL = os.environ.get("OLLAMA_MODEL", "granite3.3:8b")  # set to whatever `ollama list` shows

SCHEMA = """SQLite database (MovieLens 25M) with these tables:
movies(movieId INTEGER PRIMARY KEY, title TEXT, genres TEXT)   -- genres is pipe-separated, e.g. 'Action|Comedy'
ratings(userId INTEGER, movieId INTEGER, rating REAL, timestamp INTEGER)  -- timestamp is unix seconds
tags(userId INTEGER, movieId INTEGER, tag TEXT, timestamp INTEGER)
links(movieId INTEGER PRIMARY KEY, imdbId TEXT, tmdbId INTEGER)
"""

PROMPT = """You write SQLite queries.
{schema}
Rules:
- Reply with exactly one SQL query inside a ```sql code block and nothing else.
- If the question cannot be answered from these tables, reply with exactly: UNANSWERABLE

Question: {question}
"""


def generate_sql(question: str) -> str | None:
    """Return a SQL string, or None if the system says the question is unanswerable."""
    body = json.dumps({
        "model": MODEL,
        "prompt": PROMPT.format(schema=SCHEMA, question=question),
        "stream": False,
        "keep_alive": "30m",
        "options": {"temperature": 0, "num_predict": 400},
    }).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=body, headers={"Content-Type": "application/json"})

    last_err = None
    for _ in range(2):
        try:
            with urllib.request.urlopen(req, timeout=600) as resp:
                text = json.loads(resp.read())["response"]
            break
        except Exception as e:
            last_err = e
    else:
        raise last_err

    if "UNANSWERABLE" in text.upper() and "SELECT" not in text.upper():
        return None
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    return (m.group(1) if m else text).strip()