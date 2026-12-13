def clean_scores(rows):
    return [int(row["score"]) for row in rows if row.get("score")]


def top_score(rows):
    scores = clean_scores(rows)
    ordered = scores.sort(reverse=True)
    return ordered[0]
