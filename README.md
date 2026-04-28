# SoundScore — AI Music Recommendation System

**SoundScore** is a content-based music recommender that scores songs against a listener's taste profile and returns ranked picks with plain-language explanations. The system was built to explore how real recommendation engines work under the hood — translating subjective preferences like "moody" or "chill" into measurable feature comparisons — and to expose where those systems fail through adversarial evaluation. A natural language interface using the Claude API is currently being added so users can describe what they want in plain English rather than filling out structured fields.

---

## System Architecture

```mermaid
flowchart TD
    subgraph INPUT["INPUT"]
        A([User\nFree-text query\ne.g. 'moody late night drive'])
    end

    subgraph AGENT["CLAUDE AGENT"]
        B[Preference Extractor\nParse intent into structured fields\ngenre · mood · energy · valence · likes_acoustic]
        F[Explanation Generator\nNarrate results in plain language\nreferencing the original query]
    end

    subgraph ENGINE["SCORING ENGINE"]
        C[(Song Catalog\nsongs.csv — 100 songs)]
        D[Score each song\nweighted rules per feature]
        E[Sort descending\nSlice top K]
        C --> D --> E
    end

    subgraph OUTPUT["OUTPUT"]
        G([Ranked Recommendations\nscores + conversational explanation])
    end

    subgraph TESTING["HUMAN / TESTING"]
        H[Adversarial Eval Suite\n5 edge-case profiles\nsrc/eval.py]
        I[Human Review\nDo results match the original intent?]
    end

    A -->|free-text| B
    B -->|structured UserProfile| D
    E -->|top K songs + scores| F
    F --> G
    G -->|review output| I
    E -->|scores + rankings| H
    H -->|flags bias or unexpected results| I
```

The system has four main layers. **Input** is a free-text query from the user. The **Claude Agent** has two jobs: first it extracts a structured `UserProfile` from the query (genre, mood, energy, valence, acoustic preference); then after scoring it generates a conversational explanation of the results. The **Scoring Engine** is deterministic — it compares every song in the CSV catalog against the extracted profile using a weighted rule table and sorts by total score. The **Testing** layer runs five adversarial profiles through the same pipeline and flags where results diverge from expected behavior, giving a human reviewer a clear signal of where bias or data gaps exist.

---

## Getting Started

### Prerequisites

- Python 3.8 or higher
- An [Anthropic API key](https://console.anthropic.com/) (for the Claude natural language layer)

### Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/your-username/applied-ai-music-recommendation-system.git
   cd applied-ai-music-recommendation-system
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Set your Anthropic API key:

   ```bash
   export ANTHROPIC_API_KEY=your_key_here   # Mac or Linux
   set ANTHROPIC_API_KEY=your_key_here      # Windows
   ```

### Run the Recommender

```bash
python -m src.main
```

### Run the Adversarial Evaluation Suite

```bash
python -m src.eval
```

### Run Unit Tests

```bash
pytest
```

### Run the Pipeline Evaluation Harness

```bash
python -m src.eval_pipeline
```

### Run the Few-Shot Comparison Demo

```bash
python -m src.demo_few_shot
```

### DEMO INPUTS/ WALKTHROUGH
```
python -m src.main
============================================
What are you in the mood for? morning energy 

Extracting preferences...
  → genre=lofi, mood=chill, energy=0.6
  Confidence: ███████░░░ 70%

========================================
  Top 5 Recommendations
========================================

#1  Midnight Coding by LoRoom
    Score : 6.23 / 9.50
    Genre : lofi  |  Mood: chill
    Why   : genre match (+3.0), mood match (+2.0), energy similarity (+1.23)

#2  Library Rain by Paper Lanterns
    Score : 6.12 / 9.50
    Genre : lofi  |  Mood: chill
    Why   : genre match (+3.0), mood match (+2.0), energy similarity (+1.12)

#3  Tension Haze by LoRoom
    Score : 4.32 / 9.50
    Genre : lofi  |  Mood: anxious
    Why   : genre match (+3.0), energy similarity (+1.32)

#4  Focus Flow by LoRoom
    Score : 4.20 / 9.50
    Genre : lofi  |  Mood: focused
    Why   : genre match (+3.0), energy similarity (+1.20)

#5  Morning Signal by LoRoom
    Score : 4.17 / 9.50
    Genre : lofi  |  Mood: focused
    Why   : genre match (+3.0), energy similarity (+1.17)

========================================

AI says: Since you're looking for morning energy, Midnight Coding by LoRoom is a great pick — it's a gentle lofi track with a moderate energy level that should help ease you into the day without being too overwhelming. The chill mood and laid-back tempo make it perfect for a morning boost that won't shock your system, but instead, will keep you moving at a steady pace.
```

```
python -m src.main
============================================
What are you in the mood for? late night vibes

Extracting preferences...
  → genre=lofi, mood=chill, energy=0.3, valence=0.6
  Confidence: ███████░░░ 70%

========================================
  Top 5 Recommendations
========================================

#1  Library Rain by Paper Lanterns
    Score : 7.42 / 9.50
    Genre : lofi  |  Mood: chill
    Why   : genre match (+3.0), mood match (+2.0), energy similarity (+1.42), valence similarity (+1.00)

#2  Midnight Coding by LoRoom
    Score : 7.28 / 9.50
    Genre : lofi  |  Mood: chill
    Why   : genre match (+3.0), mood match (+2.0), energy similarity (+1.32), valence similarity (+0.96)

#3  Afternoon Haze by Paper Lanterns
    Score : 5.38 / 9.50
    Genre : lofi  |  Mood: relaxed
    Why   : genre match (+3.0), energy similarity (+1.50), valence similarity (+0.88)

#4  Focus Flow by LoRoom
    Score : 5.34 / 9.50
    Genre : lofi  |  Mood: focused
    Why   : genre match (+3.0), energy similarity (+1.35), valence similarity (+0.99)

#5  Morning Signal by LoRoom
    Score : 5.33 / 9.50
    Genre : lofi  |  Mood: focused
    Why   : genre match (+3.0), energy similarity (+1.38), valence similarity (+0.95)

========================================

AI says: Since you're looking for late night vibes, Library Rain by Paper Lanterns is the perfect fit — it's a lofi track with a chill mood that matches your request, and its low energy level will help you unwind during those quiet hours. The calming atmosphere and gentle soundscapes make it ideal for a relaxing late-night experience.
```

```
python -m src.demo_few_shot.py
Query: "something melancholic for a rainy afternoon"
Prefs: {'genre': 'lofi', 'mood': 'melancholic', 'energy': 0.32}

Top 3 picks fed to all three prompts:
  #1: Rain on Tape by Paper Lanterns (genre=lofi, mood=melancholic, energy=0.32, score=6.50)
  #2: Afternoon Haze by Paper Lanterns (genre=lofi, mood=relaxed, energy=0.30, score=4.47)
  #3: Library Rain by Paper Lanterns (genre=lofi, mood=chill, energy=0.35, score=4.46)

────────────────────────────────────────────────────────────
  BASELINE  (no examples, minimal instruction)
────────────────────────────────────────────────────────────
For a rainy afternoon, I recommend "Rain on Tape" by Paper Lanterns, a melancholic lofi track that perfectly captures the somber mood of the day. With its low energy and high score, it's the ideal companion for a relaxing and introspective afternoon. If you'd like to explore more, "Afternoon Haze" and "Library Rain" are also great options, offering a relaxed and chill atmosphere to match the gloomy weather.

────────────────────────────────────────────────────────────
  FEW-SHOT  (3 labelled examples, warm tone)
────────────────────────────────────────────────────────────
Since you're looking for something melancholic for a rainy afternoon, Rain on Tape by Paper Lanterns is the perfect fit — it's a lofi track with a melancholic mood that captures the somber, introspective feeling of a rainy day. The low energy and calming tempo make it ideal for creating a cozy, contemplative atmosphere, allowing you to fully immerse in the music and let the rainy afternoon vibes wash over you.

────────────────────────────────────────────────────────────
  CONSTRAINED TONE  (3 examples, hype DJ voice)
────────────────────────────────────────────────────────────
WHO'S READY TO VIBE WITH THE RAIN?! For a melancholic rainy afternoon, we've got the PERFECT match: Rain on Tape by Paper Lanterns — this lofi masterpiece is tailor-made for days like today! With a mood that's straight-up melancholic and an energy level that's just as laid-back as the rain outside, this track is gonna be your new best friend on a gloomy day like today, so GRAB A CUP OF COFFEE AND LET'S GET LOST IN THE SOUND!

────────────────────────────────────────────────────────────
  What to observe:
  - Baseline: generic phrasing, may not reference the query at all
  - Few-shot: mirrors example structure — opens with the query,
              names the top pick, gives a concrete reason
  - Constrained tone: same facts, radically different register
────────────────────────────────────────────────────────────
```

```
python -m src.demo_few_shot
Loaded 100 songs. Running 8 test cases...

  [1/8] Study / lofi chill...
  [2/8] Gym / high energy...
  [3/8] Sad / emotional...
  [4/8] Late night drive / synthwave...
  [5/8] Angry / metal...
  [6/8] Acoustic folk / evening...
  [7/8] Party / dance...
  [8/8] Vague / low confidence expected...

========================================================================
  SoundScore — Pipeline Evaluation Summary
========================================================================
  #    Label                           Genre  Mood   Conf   Score  Top G   Result
  ----------------------------------------------------------------------
  1    Study / lofi chill              ✓      ✓      ✓      ✓      ✓       ✓  (lofi/chill, conf=0.90)
  2    Gym / high energy               ✓      ✓      ✓      ✓      ✓       ✓  (edm/energetic, conf=0.95)
  3    Sad / emotional                 ✗      ✓      ✓      ✓      ·       ✗  (sad/sad, conf=0.70)
  4    Late night drive / synthwave    ✓      ✓      ✓      ✓      ✓       ✓  (synthwave/moody, conf=0.70)
  5    Angry / metal                   ✓      ✓      ✓      ✓      ✓       ✓  (metal/angry, conf=0.90)
  6    Acoustic folk / evening         ✓      ✓      ✓      ✓      ✓       ✓  (folk/chill, conf=0.95)
  7    Party / dance                   ✓      ✓      ✓      ✓      ✓       ✓  (edm/energetic, conf=0.95)
  8    Vague / low confidence expected  ·      ·      ✓      ✓      ·       ✓  (lofi/chill, conf=0.60)
  ----------------------------------------------------------------------

  Passed   : 7 / 8
  Failed   : 1 / 8
  Avg conf : ███████░ 83%

  Column key:
  Genre  — extracted genre in acceptable set
  Mood   — extracted mood in acceptable set
  Conf   — LLM confidence >= case threshold
  Score  — top result score >= case threshold
  Top G  — top result genre in expected group  (· = not checked)
========================================================================

  Top picks per case:
  ----------------------------------------------------------------------
  ✓ 1. Study / lofi chill
       → #1: Library Rain (lofi)  score=8.28
  ✓ 2. Gym / high energy
       → #1: Pulse Override (edm)  score=7.33
  ✗ 3. Sad / emotional
       → #1: Elegy for November (classical)  score=4.27
  ✓ 4. Late night drive / synthwave
       → #1: Neon Mirage (synthwave)  score=7.34
  ✓ 5. Angry / metal
       → #1: Iron Descent (metal)  score=7.24
  ✓ 6. Acoustic folk / evening
       → #1: Wildwood Walking (folk)  score=6.25
  ✓ 7. Party / dance
       → #1: Pulse Override (edm)  score=7.33
  ✓ 8. Vague / low confidence expected
       → #1: Midnight Coding (lofi)  score=6.47
========================================================================
```
---

## Few-Shot Prompting: Baseline vs. Specialized Behavior

`src/demo_few_shot.py` sends the same query and top-3 picks to three different system prompts and prints all three outputs so the differences are immediately visible.

| Prompt variant | What changes | What you observe |
|---|---|---|
| **Baseline** | One-line instruction — "Recommend the top picks in a few sentences" | Generic phrasing; may not mention the user's words at all; structure varies run to run |
| **Few-shot** | Same instruction + 3 labelled input/output examples showing the exact structure to follow | Consistently opens by echoing the query, names the top pick by title and artist, ends with a concrete reason tied to a specific feature |
| **Constrained tone** | Few-shot examples rewritten in a hype DJ voice | Same factual content as few-shot but exclamation-heavy, all-caps emphasis, and a radically different register — proves the format and the style can be independently controlled |

### Example output — query: `"something melancholic for a rainy afternoon"`

**Baseline**
```
Here are the top music picks for you: Rain on Tape by Paper Lanterns is a
lofi track that matches your mood. Fading Lamplight by The Wren Sisters is
a folk track with a melancholic feel. Hollow Echo by Orbit Bloom is an
ambient track with a melancholic atmosphere.
```

**Few-shot**
```
For a melancholic rainy afternoon, Rain on Tape by Paper Lanterns is your
perfect companion — its lofi texture and low energy (0.32) create exactly
the kind of quiet, reflective mood you're after. The soft tempo and
introspective feel make it ideal for watching the rain without feeling
overwhelmed by it.
```

**Constrained tone (hype DJ)**
```
YO, for the RAINY DAY FEELS we are going DEEP with Rain on Tape by Paper
Lanterns — this lofi MASTERPIECE hits different when the clouds roll in!
Low energy, pure melancholy, and Paper Lanterns absolutely NAILED the vibe
you're chasing. Grab a blanket and FEEL every note!
```

The few-shot version is measurably more specific: it references the query phrase, includes the energy value as evidence, and builds to a concrete use-case image. The baseline produces a list with no narrative arc. The constrained tone version proves the content and the register are separate levers — the facts are identical to the few-shot version but the voice is completely different.

---

## Design Decisions and Trade-offs

| Decision | Why | Trade-off |
|---|---|---|
| Weighted rule scoring over ML | Fully transparent — every score is traceable to a specific feature match | Cannot learn from user history or generalize beyond hard-coded weights |
| Genre carries the highest weight (+3.0) | Genre is the strongest identity signal; a pop listener rarely wants metal | Dominates the score so heavily that a genre match almost guarantees a top-5 result |
| Claude API for input parsing | Allows natural language queries instead of structured form fields | Adds latency, cost, and a potential failure point if Claude hallucinates genre values not in the catalog |
| Adversarial profiles over random testing | Designed to find structural contradictions, not just verify the happy path | Tests only five fixed profiles — does not cover random or real user behavior |
| Small CSV catalog (20 songs) | Easy to inspect, audit, and reason about | Most genre buckets contain only one song, so niche users get poor coverage |

---

## What Worked and What Didn't

**What worked:**
- The weighted scoring formula is highly transparent. Every recommendation comes with an exact breakdown of which features contributed, which makes it easy to debug unexpected results.
- Adversarial evaluation caught a real structural contradiction in the dataset: no song is simultaneously angry and acoustic. No amount of weight tuning fixes this — the gap is in the data, not the algorithm.
- The Ghost Genre fallback behaves correctly. When genre matching fails entirely, mood and numeric similarity still return reasonable results instead of collapsing.

**What didn't work as expected:**
- Genre weight dominance means the system is closer to a genre filter with bonuses than a true multi-feature recommender. Lowering the genre weight to 1.0 produces more tonally interesting results but feels less "correct" to a user who strongly identifies with a genre.
- Energy distribution in the catalog is skewed low. Only about 2 of 20 songs fall in the 0.5–0.7 moderate-energy range, so moderate-energy users consistently get recommendations that are either too calm or too intense regardless of how accurate their profile is.
- Mood labels are rigid strings. "Melancholic" and "sad" score zero overlap in the current system even though they occupy the same emotional space for most listeners.

---

## What This Project Teaches About AI and Problem-Solving

**Rule-based AI is still AI.** Recommendation systems at Spotify and YouTube are far more complex, but the underlying structure is the same pattern this project uses. Building it from scratch makes that structure visible in a way that using a library would not.

**Data quality matters more than algorithm quality.** The scoring logic is sound, but a skewed catalog caps what it can deliver. This mirrors a real problem in production ML systems: model improvements plateau quickly when the training distribution doesn't match user needs.

**Evaluation design is a first-class engineering task.** The five adversarial profiles were more useful than a test suite would have been, because they were designed to probe known failure modes rather than just verify existing behavior. Writing evaluations that can actually catch bias requires thinking about *where* the system should fail before running it.

**Separating concerns makes AI systems debuggable.** Splitting input parsing (Claude), scoring (deterministic rules), and explanation generation (Claude again) into distinct layers means each can be tested and replaced independently. A future version could swap in embedding-based similarity for the scoring layer without changing how Claude handles the natural language interface.

---

## Limitations

- Catalog is limited to 100 synthetic songs — real-world utility requires thousands at minimum
- Genre and mood matching is case-sensitive exact-string comparison with no semantic grouping
- LLM extraction can hallucinate attribute values not present in the catalog
- No personalization over time — user history and feedback are not stored or used

---

## Responsible AI Reflection

See [model_card.md](model_card.md) — section 10 covers limitations and bias, potential misuse, reliability testing surprises, and AI collaboration notes.
