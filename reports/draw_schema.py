"""Draw the database schema picture reports/schema.png.

Run from the project folder:   python reports/draw_schema.py
Input:  nothing (the tables and columns are written below, the same as SCHEMA_SQL in the notebook).
Output: reports/schema.png
This script is only for the picture; the real database is created by rating_ladder.ipynb (section 4).
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = "reports/schema.png"

# Table name -> (x position, top y position, list of (column, type, key))
TABLES = {
    "players": (0.03, 0.55, [
        ("username", "TEXT", "PK"), ("is_selected", "INTEGER", ""), ("rating_group", "TEXT", ""),
        ("median_rating", "REAL", ""), ("main_time_class", "TEXT", ""),
    ]),
    "player_games": (0.40, 0.95, [
        ("game_id", "TEXT", "PK, FK"), ("username", "TEXT", "PK, FK"), ("color", "TEXT", ""),
        ("opponent", "TEXT", "FK"), ("rating_before", "REAL", ""), ("rating_after", "INTEGER", ""),
        ("opp_rating_before", "REAL", ""), ("opp_rating_after", "INTEGER", ""), ("result", "TEXT", ""),
        ("recent_win_rate", "REAL", ""), ("games_today_before", "INTEGER", ""),
    ]),
    "games": (0.40, 0.43, [
        ("game_id", "TEXT", "PK"), ("end_time", "TEXT", ""), ("month", "TEXT", ""), ("time_class", "TEXT", ""),
        ("base_time", "REAL", ""), ("increment", "REAL", ""), ("white", "TEXT", "FK"), ("black", "TEXT", "FK"),
        ("white_rating_after", "INTEGER", ""), ("black_rating_after", "INTEGER", ""),
        ("white_result", "TEXT", ""), ("termination", "TEXT", ""), ("n_moves", "INTEGER", ""),
        ("eco", "TEXT", ""), ("first_move", "TEXT", ""), ("opening_id", "INTEGER", "FK"),
        ("game_rating_group", "TEXT", ""),
    ]),
    "openings": (0.71, 0.3, [
        ("opening_id", "INTEGER", "PK"), ("eco", "TEXT", ""), ("name", "TEXT", ""),
        ("family", "TEXT", ""), ("pgn", "TEXT", ""),
    ]),
}
WIDTH = 0.26
ROW = 0.028
HEADER = 0.04

fig, ax = plt.subplots(figsize=(13, 9))
ax.set_xlim(0, 1)
ax.set_ylim(-0.12, 1)
ax.axis("off")

anchors = {}
for name, (x, top, columns) in TABLES.items():
    height = HEADER + ROW * len(columns)
    ax.add_patch(FancyBboxPatch((x, top - height), WIDTH, height, boxstyle="round,pad=0.004",
                                fc="white", ec="#333333", lw=1.2))
    ax.add_patch(FancyBboxPatch((x, top - HEADER), WIDTH, HEADER, boxstyle="round,pad=0.004",
                                fc="#3b5b7a", ec="#333333", lw=1.2))
    ax.text(x + 0.01, top - HEADER / 2, name, va="center", color="white", fontsize=12, weight="bold")
    for i, (col, typ, key) in enumerate(columns):
        y = top - HEADER - ROW * (i + 0.5)
        ax.text(x + 0.01, y, col, va="center", fontsize=9.5, weight="bold" if "PK" in key else "normal")
        ax.text(x + 0.15, y, typ, va="center", fontsize=8.5, color="#666666")
        ax.text(x + WIDTH - 0.01, y, key, va="center", ha="right", fontsize=8.5, color="#b04a2f")
        anchors[(name, col)] = (x, x + WIDTH, y)


def link(table_a, col_a, table_b, col_b, label, both_left=False):
    """Draw a line from a foreign key column to the referenced key column."""
    ax_left, ax_right, ay = anchors[(table_a, col_a)]
    bx_left, bx_right, by = anchors[(table_b, col_b)]
    if both_left:
        start, end = (ax_left, ay), (bx_left, by)
        ax.annotate("", xy=end, xytext=start,
                    arrowprops=dict(arrowstyle="-|>", color="#b04a2f", lw=1.2,
                                    connectionstyle="arc3,rad=0.35"))
        ax.text(min(start[0], end[0]) - 0.035, (start[1] + end[1]) / 2, label, fontsize=8, color="#b04a2f")
        return
    if ax_left > bx_right:
        start, end = (ax_left, ay), (bx_right, by)
    else:
        start, end = (ax_right, ay), (bx_left, by)
    ax.annotate("", xy=end, xytext=start,
                arrowprops=dict(arrowstyle="-|>", color="#b04a2f", lw=1.2,
                                connectionstyle="arc3,rad=0.15"))
    ax.text((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 0.01, label, fontsize=8, color="#b04a2f",
            ha="center")


link("player_games", "username", "players", "username", "N : 1")
link("player_games", "game_id", "games", "game_id", "N : 1", both_left=True)
link("games", "white", "players", "username", "white")
link("games", "black", "players", "username", "black")
link("games", "opening_id", "openings", "opening_id", "N : 1")

ax.text(0.71, 0.93, "Sources", fontsize=11, weight="bold")
ax.text(0.71, 0.89, "players, games, player_games:\n  chess.com Published-Data API (JSON + PGN)",
        fontsize=9, va="top")
ax.text(0.71, 0.82, "openings:\n  lichess-org/chess-openings (TSV)", fontsize=9, va="top")
ax.text(0.71, 0.75, "games.opening_id is found by matching\nthe game's moves with openings.pgn",
        fontsize=9, va="top", style="italic")
ax.set_title("Rating Ladder — database schema (SQLite, data/chess.db)", fontsize=14, weight="bold")
plt.tight_layout()
plt.savefig(OUT, dpi=130)
print("saved", OUT)
