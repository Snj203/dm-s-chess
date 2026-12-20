# Rating Ladder: Chess Games from Beginner to Master

Final project for the course **Data Mining and Storage**.

We collect real chess games from chess.com, clean them, store them in a SQLite database,
and use data mining to answer two questions:

1. **Can we predict the result of a game** (win / draw / loss) from what is known before it starts?
2. **How does chess change from beginner to master?** What are the typical playing styles?

## Data sources

| Source | Format | What we take |
|---|---|---|
| [chess.com Published-Data API](https://www.chess.com/news/view/published-data-api) | JSON (with PGN text inside) | 600 players (100 per rating group) and all their games, Sep–Nov 2026 |
| [lichess-org/chess-openings](https://github.com/lichess-org/chess-openings) (CC0 license) | TSV | 3 865 named opening lines (ECO code, name, moves) |
 
The two sources are joined by the **moves**: each game gets the longest opening line it starts with.

## Project structure

```
final-project/
├── rating_ladder.ipynb   # the whole project: collect → clean → database → EDA → mining → save
├── app.py                # Streamlit dashboard (reads the database and the saved models)
├── requirements.txt
├── README.md
├── AI_LOG.md             # how we used AI, and where it was wrong
├── DECISIONS.md          # main decisions and why
├── z/                    # team guides (in Russian): run, present, explain every cell, move to another PC
├── data/
│   ├── raw/              # cached API answers and TSV files (created by the notebook)
│   └── chess.db          # SQLite database (created by the notebook)
├── models/               # saved prediction models (created by the notebook)
├── presentation/         # slides for the defence (rating_ladder.pptx) and the fonts they use
└── reports/
    ├── schema.png        # database schema
    ├── draw_schema.py    # script that draws schema.png
    ├── report.md         # project report
    └── figures/          # charts saved by the notebook
```

## How to run

Requirements: Python 3.12 or newer (tested with 3.14) and an internet connection (for the first run).
Library versions are fixed in `requirements.txt`; the saved model needs exactly scikit-learn 1.10.0.

```bash
# 1. Create a virtual environment and install the libraries
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt

# 2. Run the notebook from top to bottom (Jupyter, VS Code, or the command line)
jupyter nbconvert --to notebook --execute --inplace rating_ladder.ipynb --ExecutePreprocessor.timeout=-1

# 3. Start the dashboard
streamlit run app.py
```

**About the first run:** the notebook downloads about 1 900 files from the chess.com API.
The API allows only one request at a time, so this takes **about 1 hour**.
Every answer is saved in `data/raw/`, so all later runs read from disk and take only a few minutes.
If `data/raw/` is copied from another computer, the notebook does not download anything.

**Quick start from the archives** (no download, no waiting): the data and the model are too big for
the repository, so they are shared as archives on Google Drive. Download them and unpack them so that
you get `data/raw/`, `data/chess.db` and `models/outcome_model.joblib`:

| Archive | Size | Unpack into | You get |
|---|---|---|---|
| [raw.rar](https://drive.google.com/file/d/1a0dNqhtM4q25lHQtHOa8-337JIoIgyZ_/view?usp=sharing) | 430 MB | `data/` | `data/raw/` (API answers and opening TSV files) |
| [chess.rar](https://drive.google.com/file/d/1nIdLU70HJCzTj2XV_ONB3wy4Y3tACqLa/view?usp=sharing) | 23 MB | `data/` | `data/chess.db` |
| [models.rar](https://drive.google.com/file/d/1guxrifgpso_wkbe6bScJY3U3F3N34mk7/view?usp=sharing) | 5 MB | the project folder | `models/outcome_model.joblib` |

With `data/chess.db` and `models/` in place, step 3 (`streamlit run app.py`) works right away.
With `data/raw/` in place, step 2 runs in about 10 minutes.

## Database

SQLite, one file: `data/chess.db`. Schema picture: [reports/schema.png](reports/schema.png).

| Table | Rows are | Key |
|---|---|---|
| `players` | selected players and all their opponents | `username` |
| `openings` | opening lines from the TSV | `opening_id` |
| `games` | one row per game | `game_id`, FK to `players` (white, black) and `openings` |
| `player_games` | one row per game per selected player (rating before/after, result for this player) | (`game_id`, `username`) |

The notebook also writes **result tables** for the dashboard: `model_results`, `player_styles`,
`cluster_profiles`, `opening_stats`.

## Data mining

Bullet, blitz and rapid are analysed **separately** (a rating of 1500 means a different level in each).

| | Goal 1: game result | Goal 2: player styles |
|---|---|---|
| Task | classification (win / draw / loss), one model per time class | clustering (KMeans) of profiles "player × time class" |
| Baseline | most frequent class; "higher rating wins" | grouping profiles by rating group |
| Metrics | accuracy, macro F1, log loss | silhouette score |
| Evaluation | split by time: train Sep–Oct, test Nov | silhouette vs baseline and random groups |

**Data leakage checks** (notebook section 6.3): ratings *after* the game, fields known only after the game,
error of the estimated opponent rating, the same game in train and test, time order of train and test.

## Dashboard

`streamlit run app.py` opens four tabs:
- **Ladder overview** — key charts by rating group;
- **Predict a game** — chances of win / draw / loss for given ratings and time control, next to the baseline;
- **Player style** — the style cluster of a selected player in each time class and how it differs from others;
- **Opening explorer** — which openings score better or worse than average at each level, for white or black.

## Team

- **Minbaev S. — Goal 1:** game data (JSON/PGN), cleaning, rating rebuild, classification, leakage checks, *Predict* tab.
- **Menishov M. — Goal 2:** sampling by rating group, openings source, EDA, clustering, openings analysis,
  *Overview / Player style / Opening explorer* tabs.
- **Both:** database design, SQL queries, report.
