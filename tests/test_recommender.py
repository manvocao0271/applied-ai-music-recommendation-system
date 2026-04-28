"""
Unit tests for the scoring engine (score_song, recommend_songs, load_songs).
These test the deterministic layer only — no LLM calls, no network.

Run with:  pytest
"""

import pytest
from src.recommender import score_song, recommend_songs, load_songs

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

POP_HAPPY = {
    "title": "Test Pop", "artist": "A", "genre": "pop", "mood": "happy",
    "energy": 0.8, "tempo_bpm": 120, "valence": 0.9, "danceability": 0.8, "acousticness": 0.2,
}
LOFI_CHILL = {
    "title": "Lofi Chill", "artist": "B", "genre": "lofi", "mood": "chill",
    "energy": 0.4, "tempo_bpm": 80, "valence": 0.6, "danceability": 0.5, "acousticness": 0.9,
}
FOLK_ACOUSTIC = {
    "title": "Folk Song", "artist": "C", "genre": "folk", "mood": "relaxed",
    "energy": 0.3, "tempo_bpm": 70, "valence": 0.65, "danceability": 0.4, "acousticness": 0.95,
}

# ---------------------------------------------------------------------------
# score_song — categorical matching
# ---------------------------------------------------------------------------

def test_genre_match_adds_3():
    score, reasons = score_song({"genre": "pop", "energy": 0.8}, POP_HAPPY)
    assert "genre match (+3.0)" in reasons
    assert score >= 3.0

def test_mood_match_adds_2():
    score, reasons = score_song({"mood": "happy", "energy": 0.8}, POP_HAPPY)
    assert "mood match (+2.0)" in reasons
    assert score >= 2.0

def test_no_genre_match_gives_no_genre_points():
    score, reasons = score_song({"genre": "metal", "energy": 0.8}, POP_HAPPY)
    assert "genre match (+3.0)" not in reasons
    assert score < 3.0

def test_perfect_match_scores_near_max():
    # genre(3.0) + mood(2.0) + energy exact(1.5) = 6.5
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8}
    score, _ = score_song(prefs, POP_HAPPY)
    assert score == pytest.approx(6.5, abs=0.01)

# ---------------------------------------------------------------------------
# score_song — numeric proximity
# ---------------------------------------------------------------------------

def test_exact_energy_match_gives_full_1_5():
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8}
    score, reasons = score_song(prefs, POP_HAPPY)
    assert any("energy similarity (+1.50)" in r for r in reasons)

def test_distant_energy_gives_less_points():
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.0}
    score_close, _ = score_song({"genre": "pop", "mood": "happy", "energy": 0.8}, POP_HAPPY)
    score_far, _   = score_song(prefs, POP_HAPPY)
    assert score_close > score_far

def test_valence_proximity_added_when_provided():
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8, "valence": 0.9}
    score, reasons = score_song(prefs, POP_HAPPY)
    assert any("valence similarity" in r for r in reasons)

def test_valence_absent_when_not_in_prefs():
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8}
    _, reasons = score_song(prefs, POP_HAPPY)
    assert not any("valence similarity" in r for r in reasons)

# ---------------------------------------------------------------------------
# score_song — acoustic bonus
# ---------------------------------------------------------------------------

def test_acoustic_bonus_fires_for_high_acousticness():
    prefs = {"genre": "folk", "mood": "relaxed", "energy": 0.3, "likes_acoustic": True}
    _, reasons = score_song(prefs, FOLK_ACOUSTIC)  # acousticness=0.95
    assert "acoustic feel (+1.0)" in reasons

def test_acoustic_bonus_skipped_for_low_acousticness():
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": True}
    _, reasons = score_song(prefs, POP_HAPPY)  # acousticness=0.2
    assert "acoustic feel (+1.0)" not in reasons

def test_acoustic_bonus_skipped_when_not_requested():
    prefs = {"genre": "folk", "mood": "relaxed", "energy": 0.3}
    _, reasons = score_song(prefs, FOLK_ACOUSTIC)
    assert "acoustic feel (+1.0)" not in reasons

# ---------------------------------------------------------------------------
# recommend_songs — ordering and slicing
# ---------------------------------------------------------------------------

def test_results_sorted_descending_by_score():
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8}
    results = recommend_songs(prefs, [LOFI_CHILL, POP_HAPPY], k=2)
    scores = [s for _, s, _ in results]
    assert scores == sorted(scores, reverse=True)

def test_top_result_is_best_match():
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8}
    results = recommend_songs(prefs, [POP_HAPPY, LOFI_CHILL], k=2)
    assert results[0][0]["genre"] == "pop"

def test_k_limits_result_count():
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8}
    results = recommend_songs(prefs, [POP_HAPPY, LOFI_CHILL, FOLK_ACOUSTIC], k=2)
    assert len(results) == 2

def test_k_larger_than_catalog_returns_all():
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8}
    results = recommend_songs(prefs, [POP_HAPPY, LOFI_CHILL], k=10)
    assert len(results) == 2

def test_no_match_still_returns_results():
    prefs = {"genre": "latin", "mood": "reggaeton", "energy": 0.7}
    results = recommend_songs(prefs, [POP_HAPPY, LOFI_CHILL], k=2)
    assert len(results) == 2

# ---------------------------------------------------------------------------
# load_songs — CSV integrity
# ---------------------------------------------------------------------------

def test_load_songs_returns_100_entries():
    songs = load_songs("data/songs.csv")
    assert len(songs) == 100

def test_load_songs_numeric_fields_are_floats():
    songs = load_songs("data/songs.csv")
    for song in songs:
        assert isinstance(song["energy"], float)
        assert isinstance(song["valence"], float)
        assert isinstance(song["acousticness"], float)

def test_load_songs_energy_in_valid_range():
    songs = load_songs("data/songs.csv")
    for song in songs:
        assert 0.0 <= song["energy"] <= 1.0, f"{song['title']} has energy={song['energy']}"

def test_load_songs_all_required_fields_present():
    required = {"id", "title", "artist", "genre", "mood", "energy",
                "tempo_bpm", "valence", "danceability", "acousticness"}
    songs = load_songs("data/songs.csv")
    for song in songs:
        assert required.issubset(song.keys()), f"Missing fields in: {song}"
