# Rating Ladder: Chess Games from Beginner to Master — Report

Course: Data Mining and Storage. All code is in `rating_ladder.ipynb`; the dashboard is `app.py`.

## 1. Problem

Online chess players are rated from about 100 (beginners) to over 3000 (top masters).
We ask two questions:

1. **Can we predict the result of a game** (win / draw / loss) using only what is known before it starts?
2. **How does chess change from beginner to master**, and are there playing styles beyond the rating level?

Bullet, blitz and rapid are analysed separately, because a rating means a different level in each.

## 2. Data

| Source | Format | Content |
|---|---|---|
| chess.com Published-Data API | JSON, with PGN text inside | players and all their games, September–November 2026 |
| lichess-org/chess-openings (GitHub, CC0) | TSV | 3 865 named opening lines with their moves |

**Sampling.** The API has no list of random players, and its country lists are sorted alphabetically and cut
at 10 000 names (almost only beginners). So we used **snowball sampling**: start from a few seed players
(country lists and titled-player lists), download their games, and take opponents from the least-filled
rating group as the next candidates. Result: **600 players, exactly 100 in each of 6 rating groups**
(Beginner < 800, Novice, Intermediate, Advanced, Expert, Master ≥ 2400). About 1 850 API calls; every answer
is cached in `data/raw/`.

**Joining the two sources.** Each game gets the longest opening line from the TSV that its moves start with.
The ECO code alone was not enough (one code can contain very different openings). 187 of 209 216 games
had no match.

## 3. Cleaning (pandas)

| Step | Rows left |
|---|---|
| All downloaded games (one row per selected player per game) | 624 998 |
| Rated standard chess, bullet / blitz / rapid | 616 734 |
| Without aborted games | 616 081 |
| Only games inside the study period | 614 369 |
| Without the first game of a player in a time class (no rating before) | 613 060 |
| Without rating jumps > 50 points | 612 178 |
| Cap: at most 150 random games per player per month | 209 216 |

Main cleaning decisions:
- **Rating before the game.** The API gives the rating *after* the game. We rebuild the rating before the game
  from the player's previous game; the opponent's rating before the game is estimated as
  `opponent after + our player's change` (checked: mean error 1.04 points).
- **Player form** (wins in the last 10 games, games already played that day), computed only from earlier games.
- **Duplicates:** 1 311 games were downloaded from both players; for prediction we keep one row per game.
- **Cap** of 150 games per player per month, so a few very active players do not dominate.

## 4. Storage

**SQLite** (`data/chess.db`): one file, no server, built into Python. The data is relational: a game has two
players and one opening; a selected player has many games. Schema: `reports/schema.png`.

- `players` (156 156 rows), `openings` (3 865), `games` (208 999), `player_games` (209 216, the link table
  between selected players and games, primary key `(game_id, username)`).
- Seven SQL queries in the notebook answer concrete questions (results by group, how games end, game length,
  top-3 openings per group with a window function, how often the higher-rated player wins, ...).

## 5. Exploration (main findings)

- In blitz, draws double from beginners (4.2 %) to masters (8.2 %).
- In blitz, checkmate ends 37 % of beginner games but only 17 % of master games; resignation grows from 28 % to 53 %;
  abandoned games fall from 11 % to 2 %.
- Blitz games get longer: about 29 moves (beginners) to about 38 (experts).
- Among games between players of similar rating (difference ≤ 100), the Sicilian Defense grows from 3.7 % to 18.4 %
  of games; rare replies to 1.e4 ("King's Pawn Game") fall from 9.4 % to 0.3 %.
- Opening *results* differ much less than opening *popularity*: most differences from the group average are
  within ±3 percentage points.
- In 65 % of games the rating difference is 25 points or less; there the higher-rated player wins only 49 %.

## 6. Mining task 1: predicting the result (classification)

- Target: result of the selected player (win / draw / loss). One model per time class.
- Features known before the game: both ratings before the game, their difference, color, clock, player form.
- Split **by time**: train September–October, test November.
- Models: Logistic Regression and Random Forest, in a scikit-learn `Pipeline` (scaling and encoding fitted on train only).

| Accuracy on November | bullet | blitz | rapid |
|---|---|---|---|
| Baseline: most frequent class | 49.6 % | 48.6 % | 48.9 % |
| Baseline: higher rating wins | 51.1 % | 50.7 % | 51.3 % |
| Best model (before the game) | **52.0 %** | **51.4 %** | **51.5 %** |

The models beat both baselines, but only by 0.2–0.9 points. Adding the opening (experiment B) does not help.
The reason is the pairing system: most games are between equal players and are close to a coin flip.
This is the main honest result of task 1.

### Data leakage checks

| Check | Result |
|---|---|
| Ratings after the game instead of before | accuracy 72–78 % instead of 51–52 % → would be leakage; not used |
| `termination` added as a feature | accuracy rises to 56–57 % → known only after the game; not used |
| Error of the estimated opponent rating | mean 1.04 points (434 games where both players are in the sample) |
| Same game in train and test | 0 games |
| Time order | last train game 31 Oct 23:59, first test game 1 Nov 00:00 |

## 7. Mining task 2: player styles (clustering)

- One profile = one player in one time class with at least 30 games (866 profiles).
- Features: win and draw rate, share of wins by checkmate, share of losses on time and by resignation,
  average game length, share of 1.e4 as white. Standardised **within each time class**; rating is not a feature.
- KMeans, k chosen with the elbow and silhouette: k = 4 (k = 2 scores a bit higher but only splits by first move).

| Grouping | Silhouette |
|---|---|
| KMeans, 4 clusters | **0.157** |
| Baseline: rating groups | −0.025 |
| Random groups | −0.014 |

| Cluster | Description | Level |
|---|---|---|
| Fight to the end | many checkmates and losses on time, rarely resign, short games | 51 % beginners |
| Long games, many draws | longest games, twice as many draws | 73 % Expert or Master |
| 1.e4 players who resign | almost always 1.e4, resign more often | mixed |
| 1.d4 and flank openings | almost never 1.e4 | mixed |

How a player *finishes* games is linked to the level; the first move is a personal style at every level.

## 8. Application

`streamlit run app.py` — four tabs: **Ladder overview** (charts by group and time class), **Predict a game**
(win / draw / loss chances next to the baseline), **Player style** (style cluster of a selected player in each
time class),
**Opening explorer** (opening results vs group average for white or black). The dashboard only reads the
database and the saved models.

## 9. Limitations and mistakes

**Limitations**
- Snowball sampling is not fully random: active players are found more easily as opponents.
- The opponent's rating before the game is an estimate (small error, measured).
- Rating groups are our own; chess.com ratings are not FIDE ratings.
- Three months of one website; rapid has very few Advanced and Master players (8 profiles each).
- Opening score differences are small and partly noise; we did not run significance tests.

**Mistakes we found and fixed** (details in `AI_LOG.md`)
- Using the API rating as "rating before the game" (leakage) — found by checking rating changes against results.
- Naming openings by ECO code ("Amar Opening" looked like the most popular beginner opening) — fixed by matching moves.
- One model object reused in two experiments — fixed with `clone()`.
- Fractional time controls (`60+0.1`) and games outside the study period — fixed in cleaning.
- Opening names printed on top of each other in the dashboard chart — found on a screenshot, fixed in `app.py`.
