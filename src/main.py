"""
SoundScore — AI Music Recommendation System

Agentic workflow (two LLM API calls per run):
  1. Preference Extractor — parses free-text input into a structured UserProfile dict.
  2. Explanation Generator — narrates the top results in plain language.

Between those two calls the deterministic scoring engine ranks every song in the
catalog and returns the top-K results with per-feature score breakdowns.

Provider: Groq (OpenAI-compatible). Set GROQ_API_KEY in your environment.
To switch to Anthropic, replace the client and model with the commented lines below.
"""

import json
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

from .recommender import load_songs, recommend_songs

_client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)
_MODEL = "llama-3.3-70b-versatile"

# Anthropic alternative (pip install anthropic, set ANTHROPIC_API_KEY):
# import anthropic
# _client = anthropic.Anthropic()
# _MODEL = "claude-opus-4-7"

_EXTRACTION_SYSTEM = """\
You extract music preference fields from a user's free-text query.
Respond with a JSON object only — no explanation, no markdown fences.

Available genres: pop, lofi, rock, ambient, jazz, synthwave, indie pop, hip-hop,
r&b, classical, metal, country, edm, folk, reggae, soul, drum and bass.
Available moods: happy, chill, intense, sad, focused, moody, confident, energetic,
anxious, angry, nostalgic, relaxed, melancholic.

Rules:
- Map the user's intent to the closest available option.
- energy: float 0.0 (very calm) to 1.0 (very intense). Always include.
- valence: float 0.0 (negative/sad) to 1.0 (positive/upbeat). Include only if implied.
- likes_acoustic: boolean. Include only if clearly implied.
- confidence: float 0.0 to 1.0 — how certain you are about the genre and mood mapping.
  Use 0.9–1.0 for clear, literal requests; 0.5–0.8 for vague or metaphorical language;
  below 0.5 if the query is ambiguous or uses terms not in the available lists.
- Always include genre, mood, energy, and confidence.\
"""

_EXPLANATION_SYSTEM = """\
You explain music recommendations in 2-3 warm, conversational sentences.
Reference the user's original phrasing, name the top pick specifically, and
mention the key reason it was chosen (matching genre, mood, or energy level).

Here are examples of the tone and structure to follow:

User: "something chill to study to"
Top pick: Library Rain by Paper Lanterns (lofi, chill, energy=0.35)
Output: Since you're looking for something chill to study to, Library Rain by Paper Lanterns is exactly what you need — it's a soft lofi track with a calm energy that won't pull your focus away. The mellow tempo and low intensity make it ideal background music for staying in the zone.

User: "pump up music for the gym"
Top pick: Gym Hero by Max Pulse (pop, intense, energy=0.93)
Output: You asked for something to power through the gym, and Gym Hero by Max Pulse delivers — it's a high-energy pop track built for exactly that kind of intensity. The fast tempo and driving beat should keep your adrenaline up from the first set to the last.

User: "moody late night vibes"
Top pick: Night Drive Loop by Neon Echo (synthwave, moody, energy=0.75)
Output: For your late-night mood, Night Drive Loop by Neon Echo is the obvious pick — its synthwave atmosphere and brooding energy perfectly match that after-midnight feeling. The mid-high energy keeps it from being sleepy while still staying in that contemplative, moody headspace.\
"""


def extract_preferences(query: str) -> dict:
    """Call the LLM to parse a free-text query into a structured UserProfile dict."""
    response = _client.chat.completions.create(
        model=_MODEL,
        max_tokens=256,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": _EXTRACTION_SYSTEM},
            {"role": "user",   "content": query},
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("LLM returned empty content for preference extraction.")
    return json.loads(content)


def generate_explanation(query: str, results: list) -> str:
    """Call the LLM to narrate the top recommendations in plain language."""
    top3 = results[:3]
    picks = "\n".join(
        f"  #{rank}: {song['title']} by {song['artist']} "
        f"(genre={song['genre']}, mood={song['mood']}, "
        f"energy={float(song['energy']):.2f}, score={score:.2f}/9.50) — {exp}"
        for rank, (song, score, exp) in enumerate(top3, 1)
    )
    response = _client.chat.completions.create(
        model=_MODEL,
        max_tokens=256,
        messages=[
            {"role": "system", "content": _EXPLANATION_SYSTEM},
            {
                "role": "user",
                "content": f'User asked for: "{query}"\n\nTop picks:\n{picks}',
            },
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("LLM returned empty content for explanation.")
    return content.strip()


def main() -> None:
    if not os.environ.get("GROQ_API_KEY"):
        print("Error: GROQ_API_KEY environment variable is not set.")
        print("  export GROQ_API_KEY=your_key_here")
        return

    songs = load_songs("data/songs.csv")

    print("\nSoundScore — AI Music Recommendation System")
    print("=" * 44)
    query = input("What are you in the mood for? ").strip()
    if not query:
        print("No input provided.")
        return

    print("\nExtracting preferences...")
    try:
        prefs = extract_preferences(query)
    except Exception as exc:
        print(f"LLM error during extraction: {exc}")
        return

    confidence = prefs.pop("confidence", None)
    label = ", ".join(f"{k}={v}" for k, v in prefs.items())
    print(f"  → {label}")
    if confidence is not None:
        bar = "█" * round(confidence * 10) + "░" * (10 - round(confidence * 10))
        print(f"  Confidence: {bar} {confidence:.0%}\n")
    else:
        print()

    results = recommend_songs(prefs, songs, k=5)

    print("=" * 40)
    print(f"  Top {len(results)} Recommendations")
    print("=" * 40)

    for rank, (song, score, explanation) in enumerate(results, start=1):
        print(f"\n#{rank}  {song['title']} by {song['artist']}")
        print(f"    Score : {score:.2f} / 9.50")
        print(f"    Genre : {song['genre']}  |  Mood: {song['mood']}")
        print(f"    Why   : {explanation}")

    print("\n" + "=" * 40)

    try:
        note = generate_explanation(query, results)
        print(f"\nAI says: {note}\n")
    except Exception as exc:
        print(f"\n(Explanation unavailable: {exc})\n")


if __name__ == "__main__":
    main()
