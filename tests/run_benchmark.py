"""Run every benchmark question through the system and print an accuracy score.
Run from the repo root:  py tests/run_benchmark.py
Options: --only q001,q002   --timeout 120
"""
import argparse
import json
import sqlite3
import time
from collections import defaultdict
from pathlib import Path

from baseline import generate_sql  # swap for the Mellea system later

DB_PATH = Path("data/ml-25m.db")
QUESTIONS_PATH = Path("tests/questions.json")
RESULTS_PATH = Path("tests/results.json")


def norm_row(row):
    return tuple(round(v, 4) if isinstance(v, float) else v for v in row)


def run_sql(conn, sql, timeout_s):
    deadline = time.monotonic() + timeout_s
    conn.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 100_000)
    try:
        return [norm_row(r) for r in conn.execute(sql).fetchall()]
    finally:
        conn.set_progress_handler(None, 0)


def rows_match(predicted, expected, ordered):
    exp = [norm_row(r) for r in expected]
    if ordered:
        return predicted == exp
    return sorted(map(repr, predicted)) == sorted(map(repr, exp))


def score_question(conn, q, timeout_s):
    """Return (passed, detail)."""
    try:
        sql = generate_sql(q["question"])
    except Exception as e:
        return False, f"generator error: {e}"

    if q["category"] == "unanswerable-schema":
        return (sql is None), ("refused" if sql is None else f"should have refused, got: {sql[:80]}")

    if sql is None:
        return False, "refused an answerable question"
    if not sql.lstrip().upper().startswith(("SELECT", "WITH")):
        return False, f"not a SELECT: {sql[:80]}"
    try:
        predicted = run_sql(conn, sql, timeout_s)
    except Exception as e:
        return False, f"SQL error: {e}"

    ordered = "ORDER BY" in q["gold_sql"].upper()
    if rows_match(predicted, q["expected_rows"], ordered):
        return True, "match"
    return False, f"wrong result ({len(predicted)} rows vs {len(q['expected_rows'])} expected)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated question ids")
    ap.add_argument("--timeout", type=int, default=120, help="seconds per query")
    args = ap.parse_args()

    if not DB_PATH.exists():
        raise SystemExit(f"Database not found at {DB_PATH}. Run data/_load.py first.")
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    if args.only:
        wanted = set(args.only.split(","))
        questions = [q for q in questions if q["id"] in wanted]

    missing = [q["id"] for q in questions
               if q["category"] != "unanswerable-schema" and not q.get("gold_sql")]
    if missing:
        raise SystemExit(f"No gold_sql for {missing}. Finish issue #10 first.")

    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    results, by_cat = [], defaultdict(lambda: [0, 0])
    try:
        for q in questions:
            passed, detail = score_question(conn, q, args.timeout)
            by_cat[q["category"]][0] += passed
            by_cat[q["category"]][1] += 1
            results.append({"id": q["id"], "category": q["category"], "passed": passed, "detail": detail})
            print(f"[{q['id']}] {'PASS' if passed else 'FAIL'}  {detail}")
    finally:
        conn.close()

    print("\nBy category:")
    for cat, (ok, total) in by_cat.items():
        print(f"  {cat:22s} {ok}/{total}")
    ok = sum(r["passed"] for r in results)
    print(f"\nAccuracy: {ok}/{len(results)} = {100 * ok / len(results):.1f}%")

    RESULTS_PATH.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()