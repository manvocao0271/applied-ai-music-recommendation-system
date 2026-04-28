"""
Few-shot demonstration for SoundScore.

Runs the same query and top-3 picks through three explanation prompts:
  1. Baseline   — one-line instruction, no examples
  2. Few-shot   — same instruction plus three labelled input/output examples
  3. Constrained tone — few-shot examples rewritten in a hype DJ voice

The output shows how the same underlying facts are narrated differently,
demonstrating that few-shot examples measurably shift model behaviour.

Run with:
    python -m src.demo_few_shot
"""

import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

from .recommender import load_songs, recommend_songs, score_song

_client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)
_MODEL = "llama-3.3-70b-versatile"

# ---------------------------------------------------------------------------
# Three system prompts — same task, different specification
# ---------------------------------------------------------------------------

BASELINE = """\
Recommend the top music picks in a few sentences.\
"""

FEW_SHOT = """\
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

CONSTRAINED_HYPE = """\
You are an enthusiastic club DJ hyping up the crowd between sets.
Explain the top picks in 2-3 sentences using high-energy, exclamation-heavy language.
Drop the song name and artist loudly, shout out the genre or vibe, and make the
listener feel like they NEED to hear this track right now.

Here are examples of the tone:

User: "something chill to study to"
Top pick: Library Rain by Paper Lanterns (lofi, chill, energy=0.35)
Output: YO, for the study grind we are DIALING IT BACK with Library Rain by Paper Lanterns — this lofi gem is smooth, hazy, and absolutely built for locking in! The low energy and chill mood mean your brain stays sharp while the beat keeps you company. This one's a VIBE, trust!

User: "pump up music for the gym"
Top pick: Gym Hero by Max Pulse (pop, intense, energy=0.93)
Output: LISTEN UP — if you want to DEMOLISH your workout, Gym Hero by Max Pulse is your WEAPON! This high-energy pop banger hits at 0.93 intensity so you WILL NOT slow down! Max Pulse built this track for one reason: making you a beast in the gym — NOW LET'S GO!

User: "moody late night vibes"
Top pick: Night Drive Loop by Neon Echo (synthwave, moody, energy=0.75)
Output: Okay okay, we're taking it to the DARK SIDE — Night Drive Loop by Neon Echo is that late-night synthwave MASTERPIECE you didn't know you needed! Moody, brooding, mid-high energy — this track slaps different at 2am, and Neon Echo KNOWS what they're doing. Windows down, volume UP!\
"""

# ---------------------------------------------------------------------------
# Fixed demo scenario — same picks fed to all three prompts
# ---------------------------------------------------------------------------

DEMO_QUERY = "something melancholic for a rainy afternoon"
DEMO_PREFS = {"genre": "lofi", "mood": "melancholic", "energy": 0.32}


def _call(system: str, query: str, picks_text: str) -> str:
    response = _client.chat.completions.create(
        model=_MODEL,
        max_tokens=256,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": f'User asked for: "{query}"\n\nTop picks:\n{picks_text}'},
        ],
    )
    content = response.choices[0].message.content
    return content.strip() if content else "(no response)"


def main() -> None:
    if not os.environ.get("GROQ_API_KEY"):
        print("Error: GROQ_API_KEY not set.")
        return

    songs = load_songs("data/songs.csv")
    results = recommend_songs(DEMO_PREFS, songs, k=3)

    picks_text = "\n".join(
        f"  #{rank}: {song['title']} by {song['artist']} "
        f"(genre={song['genre']}, mood={song['mood']}, energy={song['energy']:.2f}, score={score:.2f})"
        for rank, (song, score, _) in enumerate(results, 1)
    )

    divider = "─" * 60

    print(f"\nQuery: \"{DEMO_QUERY}\"")
    print(f"Prefs: {DEMO_PREFS}")
    print(f"\nTop 3 picks fed to all three prompts:")
    print(picks_text)

    variants = [
        ("BASELINE  (no examples, minimal instruction)", BASELINE),
        ("FEW-SHOT  (3 labelled examples, warm tone)", FEW_SHOT),
        ("CONSTRAINED TONE  (3 examples, hype DJ voice)", CONSTRAINED_HYPE),
    ]

    for label, system in variants:
        print(f"\n{divider}")
        print(f"  {label}")
        print(divider)
        output = _call(system, DEMO_QUERY, picks_text)
        print(output)

    print(f"\n{divider}")
    print("  What to observe:")
    print("  - Baseline: generic phrasing, may not reference the query at all")
    print("  - Few-shot: mirrors example structure — opens with the query,")
    print("              names the top pick, gives a concrete reason")
    print("  - Constrained tone: same facts, radically different register")
    print(divider + "\n")


if __name__ == "__main__":
    main()
