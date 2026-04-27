# Music Recommendation System

## Project Summary

This project builds a content-based music recommender with a natural language interface powered by Claude. Instead of filling out structured fields, a user types something like *"I want something moody for a late night drive"* and Claude extracts the structured preferences, runs the scoring logic against a song catalog, and returns a conversational explanation of the top picks.

The AI layer handles two steps: interpreting free-text intent into a `UserProfile`, and narrating the final recommendations in plain language. The underlying scoring engine is deterministic rule-based logic that runs the same way every time.

---

## Advanced AI Feature: Agentic Workflow

The system uses Claude as an agent with two distinct responsibilities:

1. **Plan** — parse the user's natural language input and extract structured fields (`genre`, `mood`, `energy`, `valence`, `likes_acoustic`)
2. **Act** — pass those fields to the scoring engine and collect the top-K results
3. **Check** — generate a conversational explanation of why each song was chosen, referencing the user's original phrasing

This satisfies the agentic criterion because Claude is not just generating text — it is producing structured output that changes what the system does next. A different input phrase produces a different `UserProfile`, which produces different recommendations.

---

## How The System Works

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

### Scoring Logic

Each song is scored against the extracted `UserProfile` using a weighted rule table:

| Feature | Scoring Rule | Max Points |
|---|---|---|
| Genre | +3.0 if exact match | 3.0 |
| Mood | +2.0 if exact match | 2.0 |
| Energy | (1 − \|song − target\|) × 1.5 | 1.5 |
| Valence | (1 − \|song − target\|) × 1.0 | 1.0 |
| Acousticness | +1.0 if likes_acoustic and acousticness > 0.6 | 1.0 |
| **Total** | | **9.5** |

Songs are sorted by total score (descending) and the top K are passed to Claude for explanation.

---

## Getting Started

### Setup

1. Clone the repository and navigate into it.

2. Create a virtual environment (optional but recommended):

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

### Running the Recommender

```bash
python -m src.main
```

The program prompts for free-text input, calls Claude to extract preferences, runs the scoring engine, and prints ranked recommendations with a natural language explanation.

### Running the Evaluation Suite

```bash
python -m src.eval
```

Runs five adversarial profiles through the full pipeline (including the Claude extraction step) to check that the system handles conflicting preferences, missing genres, and skewed data distributions.

### Running Tests

```bash
pytest
```

Executes unit tests in `tests/test_recommender.py` that verify scoring logic, sort order, and explanation output.

---

## Example Interaction

```
You: I want something moody for a late night drive

Extracting preferences...
  genre=synthwave, mood=moody, energy=0.55, valence=0.35

Top 5 Recommendations:
========================================

#1  Night Drive Loop by Neon Echo
    Score : 7.12 / 9.50
    Genre : synthwave  |  Mood: moody
    Why   : genre match (+3.0), mood match (+2.0), energy similarity (+1.42), valence similarity (+0.70)

#2  ...

Claude says: "Night Drive Loop fits your late-night mood perfectly — the synthwave genre
and moody atmosphere line up directly with what you described, and the mid-low energy
keeps it from feeling too intense for a drive."
```

---

## Experiments

- **Ambiguous input**: Phrases like "something upbeat but not too intense" correctly map to moderate energy (0.6–0.7) rather than high energy, showing Claude interprets relative language rather than just keywords.
- **Conflicting input**: "angry acoustic folk" exposes a dataset gap — no song is both angry and acoustic — so Claude's explanation acknowledges the tradeoff rather than pretending the top pick is a perfect match.
- **Ghost genre**: Asking for "Latin pop" returns reasonable results based on energy and valence fallback, since no Latin songs exist in the catalog.

---

## Limitations and Risks

- The catalog has only 20 songs across 17 genres, leaving most genre buckets with a single entry.
- Energy distribution is skewed low (most songs fall below 0.5), so users targeting moderate energy get poor matches regardless of how well Claude parses the input.
- Genre match (+3.0) dominates the score; one genre hit outweighs nearly all numeric similarity gains combined.
- Claude's extraction can hallucinate genre or mood values not present in the catalog, causing the genre bonus to never fire.

---

## Reflection

See [model_card.md](model_card.md) for a full analysis of strengths, limitations, bias, and evaluation results.

The most important lesson from this project is that natural language understanding and recommendation quality are separate problems. Claude reliably converts intent into structure, but if the catalog is too small or skewed, good parsing still produces mediocre recommendations. The two layers — AI interpretation and deterministic scoring — have to be evaluated independently.
