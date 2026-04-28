"""
End-to-end pipeline evaluation for SoundScore.

Runs 8 predefined natural-language queries through the full system:
  free-text query → LLM extraction → scoring engine → top result

For each case it checks:
  - Genre match   did the LLM map to an acceptable genre?
  - Mood match    did the LLM map to an acceptable mood?
  - Confidence    is the LLM's self-reported certainty above the threshold?
  - Top score     does the #1 result clear the minimum score bar?
  - Top genre     does the #1 result belong to the expected genre group?

Prints a row-per-case table and a final summary.

Run with:
    python -m src.eval_pipeline
"""

import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

from .recommender import load_songs, recommend_songs
from .main import extract_preferences

_client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)

# ---------------------------------------------------------------------------
# Test cases
# Each case defines the free-text query and a set of acceptance criteria.
#
# expected_genres  list of genre strings considered a correct extraction
# expected_moods   list of mood strings considered a correct extraction
# min_confidence   LLM must report at least this certainty (0.0–1.0)
# min_top_score    top-ranked song must score at least this many points
# expected_top_genres  acceptable genres for the #1 result (None = any)
# ---------------------------------------------------------------------------

CASES = [
    {
        "label": "Study / lofi chill",
        "query": "something chill and quiet to study to",
        "expected_genres": ["lofi"],
        "expected_moods": ["chill", "focused"],
        "min_confidence": 0.75,
        "min_top_score": 5.0,
        "expected_top_genres": ["lofi"],
    },
    {
        "label": "Gym / high energy",
        "query": "intense pump-up music for the gym",
        "expected_genres": ["rock", "metal", "edm", "pop", "drum and bass", "hip-hop"],
        "expected_moods": ["intense", "energetic", "angry", "confident"],
        "min_confidence": 0.70,
        "min_top_score": 4.0,
        "expected_top_genres": ["rock", "metal", "edm", "pop", "drum and bass"],
    },
    {
        "label": "Sad / emotional",
        "query": "I'm feeling really sad and just want to feel understood",
        "expected_genres": ["soul", "pop", "indie pop", "folk", "lofi", "r&b", "classical"],
        "expected_moods": ["sad", "melancholic"],
        "min_confidence": 0.65,
        "min_top_score": 2.0,
        "expected_top_genres": None,
    },
    {
        "label": "Late night drive / synthwave",
        "query": "moody music for a late night drive through the city",
        "expected_genres": ["synthwave", "lofi", "ambient", "hip-hop", "r&b"],
        "expected_moods": ["moody", "chill", "melancholic", "nostalgic"],
        "min_confidence": 0.65,
        "min_top_score": 3.0,
        "expected_top_genres": ["synthwave", "lofi", "ambient"],
    },
    {
        "label": "Angry / metal",
        "query": "something aggressive and angry, I need to let off steam",
        "expected_genres": ["metal", "rock", "drum and bass"],
        "expected_moods": ["angry", "intense"],
        "min_confidence": 0.70,
        "min_top_score": 4.0,
        "expected_top_genres": ["metal", "rock", "drum and bass"],
    },
    {
        "label": "Acoustic folk / evening",
        "query": "acoustic folk music for a quiet evening at home",
        "expected_genres": ["folk", "country", "indie pop", "classical"],
        "expected_moods": ["relaxed", "chill", "melancholic", "nostalgic", "peaceful"],
        "min_confidence": 0.70,
        "min_top_score": 4.0,
        "expected_top_genres": ["folk", "country", "classical"],
    },
    {
        "label": "Party / dance",
        "query": "upbeat danceable music for a house party",
        "expected_genres": ["edm", "pop", "hip-hop", "reggae"],
        "expected_moods": ["energetic", "happy", "confident"],
        "min_confidence": 0.70,
        "min_top_score": 4.0,
        "expected_top_genres": ["edm", "pop", "hip-hop"],
    },
    {
        "label": "Vague / low confidence expected",
        "query": "something that sounds like a Tuesday",
        "expected_genres": [],   # any genre is fine — query is intentionally vague
        "expected_moods": [],    # any mood is fine
        "min_confidence": 0.0,   # confidence should be low; we only check it's reported
        "min_top_score": 0.0,    # any result is acceptable
        "expected_top_genres": None,
    },
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

PASS = "PASS"
FAIL = "FAIL"
SKIP = "----"


def _check(value, accepted: list) -> str:
    if not accepted:
        return SKIP
    return PASS if value in accepted else FAIL


def _score_icon(score: float, threshold: float) -> str:
    return PASS if score >= threshold else FAIL


def run_case(case: dict, songs: list) -> dict:
    """Run one test case and return a results dict."""
    query = case["query"]
    result = {"label": case["label"], "query": query, "error": None}

    try:
        prefs = extract_preferences(query)
    except Exception as exc:
        result["error"] = str(exc)
        return result

    confidence = prefs.pop("confidence", None)
    genre_extracted = prefs.get("genre", "")
    mood_extracted = prefs.get("mood", "")

    recommendations = recommend_songs(prefs, songs, k=5)
    top_song, top_score, _ = recommendations[0]

    result["genre_extracted"] = genre_extracted
    result["mood_extracted"] = mood_extracted
    result["confidence"] = confidence
    result["top_title"] = top_song["title"]
    result["top_genre"] = top_song["genre"]
    result["top_score"] = top_score

    result["genre_check"] = _check(genre_extracted, case["expected_genres"])
    result["mood_check"] = _check(mood_extracted, case["expected_moods"])
    result["confidence_check"] = (
        PASS if (confidence is not None and confidence >= case["min_confidence"])
        else FAIL if confidence is not None
        else FAIL
    )
    result["score_check"] = _score_icon(top_score, case["min_top_score"])
    result["top_genre_check"] = (
        SKIP if case["expected_top_genres"] is None
        else _check(top_song["genre"], case["expected_top_genres"])
    )

    checks = [v for v in [
        result["genre_check"],
        result["mood_check"],
        result["confidence_check"],
        result["score_check"],
        result["top_genre_check"],
    ] if v != SKIP]

    result["overall"] = PASS if all(c == PASS for c in checks) else FAIL
    return result


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------

def _bar(confidence) -> str:
    if confidence is None:
        return "N/A      "
    filled = round(confidence * 8)
    return "█" * filled + "░" * (8 - filled) + f" {confidence:.0%}"


def _icon(status: str) -> str:
    return {"PASS": "✓", "FAIL": "✗", "----": "·"}[status]


def print_results(results: list) -> None:
    W = 72
    print("\n" + "=" * W)
    print("  SoundScore — Pipeline Evaluation Summary")
    print("=" * W)
    print(f"  {'#':<3}  {'Label':<30}  {'Genre':<6} {'Mood':<6} {'Conf':<6} {'Score':<6} {'Top G':<6}  {'Result'}")
    print("  " + "-" * (W - 2))

    total = passed = 0
    confidences = []

    for i, r in enumerate(results, 1):
        if r.get("error"):
            print(f"  {i:<3}  {r['label']:<30}  ERROR: {r['error']}")
            total += 1
            continue

        conf_str = f"{r['confidence']:.2f}" if r["confidence"] is not None else " N/A"
        if r["confidence"] is not None:
            confidences.append(r["confidence"])

        icon = _icon(r["overall"])
        g = _icon(r["genre_check"])
        m = _icon(r["mood_check"])
        c = _icon(r["confidence_check"])
        s = _icon(r["score_check"])
        t = _icon(r["top_genre_check"])

        print(
            f"  {i:<3}  {r['label']:<30}  "
            f"{g:<6} {m:<6} {c:<6} {s:<6} {t:<6}  {icon}  "
            f"({r['genre_extracted']}/{r['mood_extracted']}, conf={conf_str})"
        )
        total += 1
        if r["overall"] == PASS:
            passed += 1

    print("  " + "-" * (W - 2))
    avg_conf = sum(confidences) / len(confidences) if confidences else 0.0
    print(f"\n  Passed   : {passed} / {total}")
    print(f"  Failed   : {total - passed} / {total}")
    print(f"  Avg conf : {_bar(avg_conf)}")

    print("\n  Column key:")
    print("  Genre  — extracted genre in acceptable set")
    print("  Mood   — extracted mood in acceptable set")
    print("  Conf   — LLM confidence >= case threshold")
    print("  Score  — top result score >= case threshold")
    print("  Top G  — top result genre in expected group  (· = not checked)")
    print("=" * W + "\n")

    print("  Top picks per case:")
    print("  " + "-" * (W - 2))
    for i, r in enumerate(results, 1):
        if r.get("error"):
            continue
        icon = _icon(r["overall"])
        print(f"  {icon} {i}. {r['label']}")
        print(f"       → #{1}: {r['top_title']} ({r['top_genre']})  score={r['top_score']:.2f}")
    print("=" * W + "\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    if not os.environ.get("GROQ_API_KEY"):
        print("Error: GROQ_API_KEY not set.")
        return

    songs = load_songs("data/songs.csv")
    print(f"\nLoaded {len(songs)} songs. Running {len(CASES)} test cases...\n")

    results = []
    for i, case in enumerate(CASES, 1):
        print(f"  [{i}/{len(CASES)}] {case['label']}...")
        results.append(run_case(case, songs))

    print_results(results)


if __name__ == "__main__":
    main()
