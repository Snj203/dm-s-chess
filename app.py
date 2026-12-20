"""Rating Ladder dashboard.

Run:    streamlit run app.py

Input:  data/chess.db and models/outcome_model.joblib, created by rating_ladder.ipynb.
        The dashboard does not train anything; it only reads the database and the saved models.
Tabs:   Ladder overview, Predict a game, Player style, Opening explorer.
"""
import sqlite3
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

DB_PATH = Path("data") / "chess.db"
MODEL_PATH = Path("models") / "outcome_model.joblib"

# Same groups as in the notebook (section 1)
RATING_GROUPS = [
    ("Beginner", 0, 800),
    ("Novice", 800, 1200),
    ("Intermediate", 1200, 1600),
    ("Advanced", 1600, 2000),
    ("Expert", 2000, 2400),
    ("Master", 2400, 10000),
]
GROUP_NAMES = [name for name, low, high in RATING_GROUPS]
TIME_CLASSES = ["bullet", "blitz", "rapid"]
STYLE_FEATURES = ["win_rate", "draw_rate", "wins_by_mate", "losses_on_time", "losses_by_resign",
                  "avg_moves", "e4_share"]
DRAW_CODES = ["agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient"]
BAR_ROW_HEIGHT = 0.22  # inches per bar in horizontal charts

# Common time controls on chess.com: label -> (time class, base seconds, increment seconds)
TIME_CONTROLS = {
    "Bullet 1 min": ("bullet", 60, 0),
    "Bullet 1|1": ("bullet", 60, 1),
    "Bullet 2|1": ("bullet", 120, 1),
    "Blitz 3 min": ("blitz", 180, 0),
    "Blitz 3|2": ("blitz", 180, 2),
    "Blitz 5 min": ("blitz", 300, 0),
    "Rapid 10 min": ("rapid", 600, 0),
    "Rapid 15|10": ("rapid", 900, 10),
    "Rapid 30 min": ("rapid", 1800, 0),
}


@st.cache_data
def run_sql(query):
    """Run a SQL query on the project database and return a DataFrame (results are cached)."""
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query(query, connection)


@st.cache_resource
def load_models():
    """Load the prediction models saved by the notebook."""
    return joblib.load(MODEL_PATH)


def rating_group(rating):
    """Return the rating group name for a rating number."""
    for name, low, high in RATING_GROUPS:
        if low <= rating < high:
            return name
    return GROUP_NAMES[-1]


def bar_figure(data, title, ylabel="", stacked=False, horizontal=False):
    """Make a simple pandas bar chart and return the matplotlib figure."""
    height = 3.5
    if horizontal:
        # one row per bar: a fixed height makes long label lists overlap
        height = max(height, BAR_ROW_HEIGHT * len(data))
    fig, ax = plt.subplots(figsize=(8, height))
    kind = "barh" if horizontal else "bar"
    data.plot(kind=kind, stacked=stacked, ax=ax)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.set_xlabel("")
    if not horizontal:
        ax.tick_params(axis="x", labelrotation=0)
    if isinstance(data, pd.DataFrame):
        ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left")
    fig.tight_layout()
    return fig


st.set_page_config(page_title="Rating Ladder", page_icon="♟", layout="wide")
st.title("♟ Rating Ladder: Chess Games from Beginner to Master")

if not DB_PATH.exists() or not MODEL_PATH.exists():
    st.error("Data not found. Run the notebook rating_ladder.ipynb first (see README).")
    st.stop()

tab_overview, tab_predict, tab_style, tab_openings = st.tabs(
    ["Ladder overview", "Predict a game", "Player style", "Opening explorer"])


# ---------------------------------------------------------------- Ladder overview
with tab_overview:
    totals = run_sql("""
        SELECT (SELECT COUNT(*) FROM games) AS n_games,
               (SELECT COUNT(*) FROM players WHERE is_selected = 1) AS n_players,
               (SELECT MIN(month) FROM games) AS first_month,
               (SELECT MAX(month) FROM games) AS last_month
    """).iloc[0]
    col1, col2, col3 = st.columns(3)
    col1.metric("Games", f"{totals['n_games']:,}")
    col2.metric("Selected players", totals["n_players"])
    col3.metric("Period", f"{totals['first_month']} … {totals['last_month']}")

    # time_class comes from a fixed list, so it is safe to put it into the SQL text
    time_class = st.radio("Time class", TIME_CLASSES, index=1, horizontal=True, key="overview_class")

    results = run_sql(f"""
        SELECT game_rating_group AS rating_group,
               AVG(white_result = 'win') * 100  AS "White wins",
               AVG(white_result = 'draw') * 100 AS "Draw",
               AVG(white_result = 'loss') * 100 AS "Black wins"
        FROM games WHERE time_class = '{time_class}'
        GROUP BY game_rating_group
    """).set_index("rating_group").reindex(GROUP_NAMES)

    endings = run_sql(f"""
        SELECT game_rating_group AS rating_group, termination, COUNT(*) AS n_games
        FROM games WHERE time_class = '{time_class}'
        GROUP BY game_rating_group, termination
    """)
    endings["ending"] = endings["termination"].replace({code: "draw" for code in DRAW_CODES})
    endings = endings.pivot_table(index="rating_group", columns="ending", values="n_games", aggfunc="sum")
    endings = (endings.div(endings.sum(axis=1), axis=0) * 100).reindex(GROUP_NAMES)

    length = run_sql("""
        SELECT game_rating_group AS rating_group, time_class, AVG(n_moves) AS avg_moves
        FROM games GROUP BY game_rating_group, time_class
    """).pivot(index="rating_group", columns="time_class", values="avg_moves").reindex(GROUP_NAMES)

    left, right = st.columns(2)
    left.pyplot(bar_figure(results, f"Game results by rating group, {time_class} (%)", "% of games", stacked=True))
    right.pyplot(bar_figure(endings, f"How games end, {time_class} (%)", "% of games", stacked=True))
    left.pyplot(bar_figure(length, "Average game length (moves), all time classes", "moves"))

    sicilian = run_sql("""
        SELECT g.game_rating_group AS rating_group,
               AVG(o.family = 'Sicilian Defense') * 100 AS "Sicilian Defense",
               AVG(o.family = 'King''s Pawn Game') * 100 AS "King's Pawn Game (rare replies to 1.e4)"
        FROM games AS g JOIN openings AS o ON o.opening_id = g.opening_id
        GROUP BY g.game_rating_group
    """).set_index("rating_group").reindex(GROUP_NAMES)
    right.pyplot(bar_figure(sicilian, "Share of games with these openings, all time classes (%)", "% of games"))


# ---------------------------------------------------------------- Predict a game
with tab_predict:
    saved = load_models()
    st.write("Enter what is known **before** the game. The model gives the chances of each result "
             "for *you*. Ratings are chess.com ratings for the chosen time class.")

    col1, col2, col3 = st.columns(3)
    my_rating = col1.number_input("Your rating", min_value=100, max_value=3500, value=1200, step=10)
    opponent_rating = col2.number_input("Opponent rating", min_value=100, max_value=3500, value=1250, step=10)
    color = col3.radio("Your color", ["white", "black"], horizontal=True)

    col1, col2, col3 = st.columns(3)
    time_control = col1.selectbox("Time control", list(TIME_CONTROLS), index=3)
    recent_win_rate = col2.slider("Your wins in the last 10 games", 0, 10, 5) / 10
    games_today_before = col3.number_input("Games you already played today", 0, 100, 0)

    family_options = ["Not known yet (before the game)"] + saved["opening_families"]
    opening = st.selectbox("Opening (optional — after the first moves)", family_options)

    time_class, base_time, increment = TIME_CONTROLS[time_control]
    game = pd.DataFrame([{
        "rating_before": my_rating,
        "opp_rating_before": opponent_rating,
        "rating_diff": my_rating - opponent_rating,
        "base_time": base_time,
        "increment": increment,
        "recent_win_rate": recent_win_rate,
        "games_today_before": games_today_before,
        "color": color,
        "time_class": time_class,
        "opening_family": opening,
    }])

    # One model per time class; experiment B (with the opening) only if an opening is chosen
    experiment = "A" if opening == family_options[0] else "B"
    model = saved["models"][(time_class, experiment)]
    model_label = f"{saved['model_names'][(time_class, experiment)]}, {time_class}, experiment {experiment}"

    probabilities = pd.Series(model.predict_proba(game)[0], index=model.classes_)
    probabilities = probabilities.reindex(["win", "draw", "loss"]) * 100

    col1, col2, col3 = st.columns(3)
    col1.metric("Win", f"{probabilities['win']:.0f}%")
    col2.metric("Draw", f"{probabilities['draw']:.0f}%")
    col3.metric("Loss", f"{probabilities['loss']:.0f}%")

    baseline = "win" if my_rating > opponent_rating else "loss"
    st.write(f"**Model** ({model_label}) predicts: **{probabilities.idxmax()}**.  "
             f"**Baseline** \"higher rating wins\" predicts: **{baseline}**.  "
             f"Game level: **{rating_group((my_rating + opponent_rating) / 2)}**.")

    st.subheader("How good is the model? (test month, never seen in training)")
    st.dataframe(run_sql(f"SELECT * FROM model_results WHERE time_class = '{time_class}'"),
                 hide_index=True, width="stretch")
    st.caption("chess.com pairs players of almost the same rating, so most games are close to 50/50. "
               "The model is only a little better than the baselines — this is an honest result, not a bug.")


# ---------------------------------------------------------------- Player style
with tab_style:
    styles = run_sql("SELECT * FROM player_styles")
    clusters = run_sql("SELECT * FROM cluster_profiles")

    st.write("A **style profile** is one player in one time class (at least 30 games). "
             "Profiles are grouped into style clusters with KMeans (notebook section 7).")
    col1, col2 = st.columns(2)
    username = col1.selectbox("Player", sorted(styles["username"].unique()))
    player_profiles = styles[styles["username"] == username]
    style_class = col2.radio("Time class", list(player_profiles["time_class"]), horizontal=True)
    player = player_profiles[player_profiles["time_class"] == style_class].iloc[0]

    col1, col2, col3 = st.columns(3)
    col1.metric("Style", player["cluster_name"])
    col2.metric("Rating group", player["rating_group"])
    col3.metric(f"Median {style_class} rating", f"{player['rating']:.0f}")

    same_class = styles[styles["time_class"] == style_class]
    same_cluster = same_class[same_class["cluster"] == player["cluster"]]
    comparison = pd.DataFrame({
        "this player": player[STYLE_FEATURES].astype(float),
        f"cluster average ({style_class})": same_cluster[STYLE_FEATURES].mean(),
        f"all players ({style_class})": same_class[STYLE_FEATURES].mean(),
    })
    st.dataframe(comparison.round(2), width="stretch")

    st.subheader("All clusters")
    st.dataframe(clusters.set_index("cluster_name").round(2), width="stretch")
    left, right = st.columns(2)
    mix = pd.crosstab(styles["cluster_name"], styles["rating_group"], normalize="index") * 100
    mix = mix.reindex(columns=[g for g in GROUP_NAMES if g in mix.columns])
    left.pyplot(bar_figure(mix, "Rating groups inside each cluster (%)", "% of profiles", stacked=True))
    class_mix = pd.crosstab(styles["cluster_name"], styles["time_class"], normalize="index") * 100
    right.pyplot(bar_figure(class_mix, "Time classes inside each cluster (%)", "% of profiles", stacked=True))


# ---------------------------------------------------------------- Opening explorer
with tab_openings:
    st.write("How do opening families score at each level? Only games where the ratings differ by at most "
             "100 points, and only openings with at least 50 games in the group. "
             "Difference = score of the chosen color minus the average score of that color in the group.")

    col1, col2 = st.columns(2)
    group = col1.selectbox("Rating group", GROUP_NAMES, index=2)
    side = col2.radio("Color", ["White", "Black"], horizontal=True)

    stats = run_sql("SELECT * FROM opening_stats")
    stats = stats[stats["game_rating_group"] == group].copy()
    if side == "White":
        stats["score_pct"] = stats["white_score"] * 100
        stats["difference_pp"] = stats["difference_pp"]
    else:
        stats["score_pct"] = (1 - stats["white_score"]) * 100
        stats["difference_pp"] = -stats["difference_pp"]

    stats = stats.sort_values("difference_pp")
    if stats.empty:
        st.info("Not enough games for this group.")
    else:
        chart = stats.set_index("family")["difference_pp"]
        st.pyplot(bar_figure(chart, f"{side}: score vs group average (percentage points), {group}",
                             horizontal=True))
        table = stats[["family", "n_games", "score_pct", "difference_pp"]]
        st.dataframe(table.sort_values("n_games", ascending=False).round(1), hide_index=True,
                     width="stretch")
