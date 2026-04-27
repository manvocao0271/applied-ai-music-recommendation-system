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
        C[(Song Catalog\nsongs.csv — 20 songs)]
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

---

## Examples

### Example 1 — Aligned preferences (pop / happy / high energy)

**Input profile:** `genre=pop, mood=happy, energy=0.8`

```
========================================
  Top 5 Recommendations
========================================

#1  Sunrise City by Neon Echo
    Score : 6.47 / 9.50
    Genre : pop  |  Mood: happy
    Why   : genre match (+3.0), mood match (+2.0), energy similarity (+1.47)

#2  Gym Hero by Max Pulse
    Score : 4.30 / 9.50
    Genre : pop  |  Mood: intense
    Why   : genre match (+3.0), energy similarity (+1.30)

#3  Rooftop Lights by Indigo Parade
    Score : 3.44 / 9.50
    Genre : indie pop  |  Mood: happy
    Why   : mood match (+2.0), energy similarity (+1.44)

#4  Crown Moves by Street Cipher
    Score : 1.47 / 9.50
    Genre : hip-hop  |  Mood: confident
    Why   : energy similarity (+1.47)

#5  Night Drive Loop by Neon Echo
    Score : 1.42 / 9.50
    Genre : synthwave  |  Mood: moody
    Why   : energy similarity (+1.42)

========================================
```

The top result scores 6.47 / 9.50 because all three preference fields align. Ranks 4 and 5 score well below 2.0 — only energy proximity keeps them on the list at all. This shows the scoring logic working as intended.

---

### Example 2 — Fully aligned baseline (lofi / chill)

**Input profile:** `genre=lofi, mood=chill, energy=0.35, valence=0.58`

```
#1  Library Rain by Paper Lanterns
    Score : 7.48 / 9.50
    Genre : lofi  |  Mood: chill
    Why   : genre match (+3.0), mood match (+2.0), energy similarity (+1.50), valence similarity (+0.98)

#2  Midnight Coding by LoRoom
    Score : 7.38 / 9.50
    Genre : lofi  |  Mood: chill
    Why   : genre match (+3.0), mood match (+2.0), energy similarity (+1.40), valence similarity (+0.98)

#3  Focus Flow by LoRoom
    Score : 5.42 / 9.50
    Genre : lofi  |  Mood: focused
    Why   : genre match (+3.0), energy similarity (+1.42), valence similarity (+0.99)
```

The top two songs score near-maximum because every feature aligns. This profile serves as the control baseline — it confirms the scoring formula behaves correctly before testing adversarial cases.

---

### Example 3 — Ghost genre fallback (latin / happy / high energy)

**Input profile:** `genre=latin, mood=happy, energy=0.80, valence=0.90`

```
#1  Sunrise City by Neon Echo
    Score : 4.41 / 9.50
    Genre : pop  |  Mood: happy
    Why   : mood match (+2.0), energy similarity (+1.47), valence similarity (+0.94)

#2  Rooftop Lights by Indigo Parade
    Score : 4.35 / 9.50
    Genre : indie pop  |  Mood: happy
    Why   : mood match (+2.0), energy similarity (+1.44), valence similarity (+0.91)

#3  Crown Moves by Street Cipher
    Score : 2.29 / 9.50
    Genre : hip-hop  |  Mood: confident
    Why   : energy similarity (+1.47), valence similarity (+0.82)
```

No Latin songs exist in the catalog, so the +3.0 genre bonus never fires and the maximum possible score drops to 6.5. The system degrades gracefully — mood and numeric similarity carry the ranking rather than returning nothing. This is an intentional design behavior, but it also highlights that the system cannot surface what isn't in the dataset.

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

**Rule-based AI is still AI.** Recommendation systems at Spotify and YouTube are far more complex, but the underlying structure — represent user preferences, represent items, compute similarity, rank results — is the same pattern this project uses. Building it from scratch makes that structure visible in a way that using a library would not.

**Data quality matters more than algorithm quality.** The scoring logic is sound, but a skewed 20-song catalog caps what it can deliver. This mirrors a real problem in production ML systems: model improvements plateau quickly when the training distribution doesn't match user needs.

**Evaluation design is a first-class engineering task.** The five adversarial profiles were more useful than a test suite would have been, because they were designed to probe known failure modes rather than just verify existing behavior. Writing evaluations that can actually catch bias requires thinking about *where* the system should fail before running it.

**Separating concerns makes AI systems debuggable.** Splitting input parsing (Claude), scoring (deterministic rules), and explanation generation (Claude again) into distinct layers means each can be tested and replaced independently. A future version could swap in embedding-based similarity for the scoring layer without changing how Claude handles the natural language interface.

---

## Limitations

- Catalog is limited to 20 songs — real-world utility requires hundreds at minimum
- Genre and mood matching is case-sensitive exact-string comparison with no semantic grouping
- Claude API extraction can hallucinate attribute values not present in the catalog
- No personalization over time — user history and feedback are not stored or used

---

## Reflection

See [model_card.md](model_card.md) for a detailed analysis of strengths, bias, evaluation methodology, and future directions.
