import json
from pathlib import Path

QUESTIONS_PATH = Path("tests/questions.json")

GOLD_SQL: dict[str, str | None] = {
    "q001": "SELECT COUNT(*) FROM movies;",
    "q002": "SELECT COUNT(*) FROM ratings WHERE userId = 42;",
    "q003": "SELECT title FROM movies WHERE movieId = 318;",
    "q004": "SELECT DISTINCT genres FROM movies;",
    "q005": "SELECT COUNT(DISTINCT userId) FROM ratings;",
    "q006": "SELECT MAX(rating) FROM ratings;",
    "q007": "SELECT COUNT(*) FROM movies WHERE genres = 'Comedy';",
    "q008": "SELECT COUNT(*) FROM ratings WHERE rating = 5.0;",
    "q009": "SELECT tmdbId FROM links WHERE movieId = 1;",
    "q010": "SELECT COUNT(DISTINCT tag) FROM tags;",
    "q011": (
        "SELECT AVG(r.rating) "
        "FROM movies m "
        "JOIN ratings r ON m.movieId = r.movieId "
        "WHERE m.title = 'Toy Story (1995)';"
    ),
    "q012": (
        "SELECT m.movieId, m.title, COUNT(r.rating) AS rating_count "
        "FROM movies m "
        "JOIN ratings r ON m.movieId = r.movieId "
        "GROUP BY m.movieId, m.title "
        "ORDER BY rating_count DESC, m.movieId ASC "
        "LIMIT 10;"
    ),
    "q013": (
        "SELECT m.genres, AVG(r.rating) AS avg_rating "
        "FROM movies m "
        "JOIN ratings r ON m.movieId = r.movieId "
        "GROUP BY m.genres;"
    ),
    "q014": (
        "SELECT COUNT(*) FROM ("
        "    SELECT movieId "
        "    FROM ratings "
        "    GROUP BY movieId "
        "    HAVING COUNT(*) >= 100"
        ");"
    ),
    "q015": (
        "SELECT m.movieId, m.title, AVG(r.rating) AS avg_rating "
        "FROM movies m "
        "JOIN ratings r ON m.movieId = r.movieId "
        "GROUP BY m.movieId, m.title "
        "HAVING COUNT(r.rating) >= 1000 "
        "ORDER BY avg_rating DESC, m.movieId ASC "
        "LIMIT 5;"
    ),
    "q016": (
        "SELECT COUNT(*) "
        "FROM movies "
        "WHERE TRIM(SUBSTR(TRIM(title), -6)) GLOB '([0-9][0-9][0-9][0-9])' "
        "AND SUBSTR(TRIM(title), -5, 4) = '1995';"
    ),
    "q017": (
        "SELECT t.tag, COUNT(*) AS tag_count "
        "FROM tags t "
        "JOIN movies m ON t.movieId = m.movieId "
        "WHERE m.title = 'Matrix, The (1999)' "
        "GROUP BY t.tag "
        "ORDER BY tag_count DESC, t.tag ASC "
        "LIMIT 3;"
    ),
    "q018": "SELECT COUNT(DISTINCT movieId) FROM tags WHERE userId = 123;",
    "q019": (
        "SELECT COUNT(*) "
        "FROM movies "
        "WHERE ('|' || genres || '|') LIKE '%|Horror|%';"
    ),
    "q020": (
        "SELECT m.movieId, m.title, AVG(r.rating) AS avg_rating "
        "FROM movies m "
        "JOIN ratings r ON m.movieId = r.movieId "
        "WHERE ('|' || m.genres || '|') LIKE '%|Action|%' "
        "AND ('|' || m.genres || '|') LIKE '%|Comedy|%' "
        "GROUP BY m.movieId, m.title "
        "HAVING COUNT(r.rating) >= 500 "
        "ORDER BY avg_rating DESC, m.movieId ASC "
        "LIMIT 1;"
    ),
    "q021": "SELECT COUNT(*) FROM movies WHERE genres = '(no genres listed)';",
    "q022": (
        "SELECT COUNT(*) "
        "FROM ratings "
        "WHERE strftime('%Y', timestamp, 'unixepoch') = '2015';"
    ),
    "q023": (
        "SELECT r.timestamp, m.movieId, m.title, r.userId, r.rating "
        "FROM ratings r "
        "JOIN movies m ON r.movieId = m.movieId "
        "WHERE r.timestamp = (SELECT MIN(timestamp) FROM ratings);"
    ),
    "q024": (
        "SELECT strftime('%Y', timestamp, 'unixepoch') AS year, COUNT(*) AS rating_count "
        "FROM ratings "
        "WHERE CAST(strftime('%Y', timestamp, 'unixepoch') AS INTEGER) BETWEEN 2000 AND 2010 "
        "GROUP BY year "
        "ORDER BY year ASC;"
    ),
    "q025": (
        "WITH single_rated AS ("
        "    SELECT r.movieId, AVG(r.rating) AS avg_rating "
        "    FROM ratings r "
        "    GROUP BY r.movieId "
        "    HAVING COUNT(*) = 1"
        ") "
        "SELECT m.movieId, m.title, s.avg_rating "
        "FROM single_rated s "
        "JOIN movies m ON s.movieId = m.movieId "
        "WHERE s.avg_rating = (SELECT MAX(avg_rating) FROM single_rated) "
        "ORDER BY m.movieId ASC;"
    ),
    "q026": (
        "SELECT m.movieId, m.title "
        "FROM movies m "
        "LEFT JOIN tags t ON m.movieId = t.movieId "
        "WHERE t.movieId IS NULL "
        "ORDER BY m.movieId ASC;"
    ),
    "q027": (
        "WITH five_star_counts AS ("
        "    SELECT userId, COUNT(*) AS five_star_count "
        "    FROM ratings "
        "    WHERE rating = 5.0 "
        "    GROUP BY userId"
        ") "
        "SELECT userId, five_star_count "
        "FROM five_star_counts "
        "WHERE five_star_count = (SELECT MAX(five_star_count) FROM five_star_counts) "
        "ORDER BY userId ASC;"
    ),
    "q028": (
        "SELECT m.movieId, m.title, "
        "(SUM(CASE WHEN r.rating = 5.0 THEN 1.0 ELSE 0.0 END) / COUNT(r.rating)) * 100.0 AS pct_five_star "
        "FROM movies m "
        "JOIN ratings r ON m.movieId = r.movieId "
        "GROUP BY m.movieId, m.title "
        "HAVING COUNT(r.rating) >= 50 "
        "ORDER BY pct_five_star DESC, m.movieId ASC "
        "LIMIT 5;"
    ),
    "q029": (
        "WITH toy_story_movies AS ("
        "    SELECT movieId "
        "    FROM movies "
        "    WHERE title IN ("
        "        'Toy Story (1995)', "
        "        'Toy Story 2 (1999)', "
        "        'Toy Story 3 (2010)', "
        "        'Toy Story 4 (2019)'"
        "    )"
        "), "
        "target_count AS ("
        "    SELECT COUNT(*) AS cnt FROM toy_story_movies"
        ") "
        "SELECT r.userId "
        "FROM ratings r "
        "JOIN toy_story_movies ts ON r.movieId = ts.movieId "
        "GROUP BY r.userId "
        "HAVING COUNT(DISTINCT r.movieId) = (SELECT cnt FROM target_count) "
        "AND (SELECT cnt FROM target_count) > 0 "
        "ORDER BY r.userId ASC;"
    ),
    "q030": None,
    "q031": None,
    "q032": None,
}


def main() -> None:
    if not QUESTIONS_PATH.exists():
        raise FileNotFoundError(f"Missing {QUESTIONS_PATH}. Run tests/_build_questions.py first.")

    items = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    for item in items:
        qid = item["id"]
        if qid not in GOLD_SQL:
            raise KeyError(f"No gold SQL mapping defined for question id: {qid}")
        item["gold_sql"] = GOLD_SQL[qid]

    QUESTIONS_PATH.write_text(
        json.dumps(items, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Updated gold_sql for {len(items)} questions in {QUESTIONS_PATH}.")


if __name__ == "__main__":
    main()
