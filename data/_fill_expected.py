import json
import sqlite3
from pathlib import Path

DB_PATH = Path("data/ml-25m.db")
QUESTIONS_PATH = Path("tests/questions.json")


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at {DB_PATH}. Run data/_load.py first.")
    if not QUESTIONS_PATH.exists():
        raise FileNotFoundError(f"Questions file not found at {QUESTIONS_PATH}.")

    items = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        for item in items:
            qid = item["id"]
            sql = item.get("gold_sql")
            if not sql:
                item["expected_rows"] = []
                print(f"[{qid}] Skipped execution (no gold_sql); expected_rows = []")
                continue

            cur.execute(sql)
            rows = [list(row) for row in cur.fetchall()]
            item["expected_rows"] = rows
            print(f"[{qid}] Populated {len(rows)} row(s)")
    finally:
        conn.close()

    QUESTIONS_PATH.write_text(
        json.dumps(items, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote expected_rows to {QUESTIONS_PATH}.")


if __name__ == "__main__":
    main()
