# AI Log

Required by the project rules: tool, question, what we changed or rejected,
and at least 3 cases where the AI was wrong.

**Tool:** Claude Code (Claude Opus 5.5), used in the IDE.

| # | Date | Question / task | Result | What we changed or rejected |
|---|---|---|---|---|
| 1 | 2026-12-19 | Suggest project topics that fit the requirements | List of topics with data sources | First list had air quality and earthquakes, which other teams had already taken. We chose chess. |
| 2 | 2026-12-19 | Plan the chess project | PLAN.md | We changed "players from one country" to grouping by rating level; we asked for more players (600 instead of 300); we asked for one notebook instead of many scripts. |
| 3 | 2026-12-19 | Write the data collection code | Snowball sampling through opponents | The first plan (random names from country lists) did not work, see case A below. |
| 4 | 2026-12-19 | Write cleaning, database, models, dashboard | Notebook sections 3–9, `app.py` | Tested on part of the data before the full run; several bugs found (cases B–E). |
| 5 | 2026-12-20 | Check the report and make the presentation slides | Fixed report text, `presentation/rating_ladder.pptx` | We asked to check every number in the report against the notebook output; some sentences were made more exact (blitz only, games between equal players). The screenshots for the slides showed a bug in the dashboard (case G). |

## Cases where the AI was wrong

**A. Wrong idea about the country lists.**
The AI planned to take random players from chess.com country lists. A test showed that these lists are
sorted alphabetically and cut at 10 000 names (only names starting with "0"–"3"), and almost all active
players in them are beginners. Very large countries (US, IN) return an error. The plan was changed to
snowball sampling through opponents.

**B. Rating in the API is the rating after the game.**
The first plan used the rating from the game JSON as a feature. A check on real games showed that this
is the rating *after* the game (the change matched the result in 276 of 285 games). Using it gives
72–78 % accuracy instead of 51–52 % — pure data leakage. We rebuild the rating before the game (notebook 3.2)
and show both numbers in section 6.3.

**C. Wrong opening names.**
The AI first named each ECO code by the shortest opening name in the TSV. But one ECO code can contain
very different openings: `A00` became "Amar Opening" and `B00` became "Borg Defense", so "Amar Opening"
looked like the most popular opening for beginners — which is false. We changed it to match the
**moves** of each game with the moves in the TSV (longest match).

**D. One model object used for two experiments.**
The same model object was trained in experiment A and then again in experiment B, so the saved
"experiment A" model was really the experiment B model and gave an error on A's features.
Fixed with `sklearn.base.clone()`.

**E. Time control format.**
The code expected time controls like `180+2` with whole numbers, but chess.com also has `60+0.1`.
The notebook crashed in the first test run; fixed by reading the numbers as decimals.

**F. Games outside the study period.**
The November archive contained some games that ended on 1 December (time zones). They were silently
dropped from the test set. We added an explicit filter for the study period in cleaning.

**G. Unreadable chart in the dashboard.**
The Opening explorer tab drew all opening families (about 50 bars) in a chart of fixed height, so
the opening names were printed on top of each other. The AI did not notice it in the headless tests
(they check for errors, not for how the page looks); we saw it on a screenshot of the tab. Fixed by
making horizontal charts taller when they have more bars (`BAR_ROW_HEIGHT` in `app.py`).
