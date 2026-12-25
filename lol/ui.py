import altair as alt
import polars as pl
import streamlit as st

from lol.config import ASSETS, BLUE_COLOR, RED_COLOR
from lol.stats import LEVELS, STATS, Level, Stat, Team
from lol.templates import data_uri, read, render

OWNER = {1: Team.BLUE, 0: "nobody", -1: Team.RED}
REAL_WINNER = "real_winner"


def style() -> None:
    st.html(f"<style>{read('style.css')}</style>")


def banner() -> None:
    st.html(
        render(
            "banner.html",
            background=data_uri(ASSETS / "banner.jpg"),
            diamond=data_uri(ASSETS / "rank_diamond.png"),
            master=data_uri(ASSETS / "rank_master.png"),
        )
    )


def forget_real_game() -> None:
    st.session_state.pop(REAL_WINNER, None)


def show_real_game(values: dict[str, float], winner: Team) -> None:
    for stat in STATS:
        value = int(values[stat.name])
        st.session_state[stat.name] = max(-stat.limit, min(stat.limit, value))
    st.session_state[REAL_WINNER] = winner


def level_picker() -> Level:
    st.session_state.setdefault("level", Level.STANDARD)
    level = st.segmented_control(
        "how much do you know about the game?",
        list(Level),
        key="level",
        format_func=lambda lv: f"{lv} ({len(LEVELS[Level(lv)])} to fill)",
    )
    return Level(level or Level.STANDARD)


def stat_input(stat: Stat) -> float:
    st.session_state.setdefault(stat.name, 0)
    icon, widget = st.columns([1, 11], vertical_alignment="center")
    icon.image(str(ASSETS / f"{stat.name}.png"), width=44)
    if stat.objective:
        return (
            widget.segmented_control(
                f"who took the {stat.label}",
                [1, 0, -1],
                format_func=lambda value: str(OWNER[value]),
                key=stat.name,
                on_change=forget_real_game,
            )
            or 0
        )
    return widget.slider(
        f"{stat.label}  (left: red ahead, right: blue ahead)",
        -stat.limit,
        stat.limit,
        step=stat.step,
        key=stat.name,
        on_change=forget_real_game,
    )


def tug_of_war(blue_chance: float) -> None:
    blue = round(blue_chance * 100)
    if abs(blue - 50) <= 5:
        verdict, tone = "even game", "gold"
    elif blue > 50:
        verdict, tone = "blue favoured", "blue"
    else:
        verdict, tone = "red favoured", "red"
    st.html(
        render(
            "result.html",
            blue=blue,
            verdict=verdict,
            tone=tone,
            blue_nexus=data_uri(ASSETS / "nexus_blue.png"),
            red_nexus=data_uri(ASSETS / "nexus_red.png"),
        )
    )
    if REAL_WINNER in st.session_state:
        winner = st.session_state[REAL_WINNER]
        st.markdown(f"in the real game the **:{winner}[{winner} team]** won")


def effect_chart(effects: dict[str, float]) -> None:
    frame = pl.DataFrame(
        {"stat": list(effects), "effect": list(effects.values())}
    ).with_columns(
        helps=pl.when(pl.col("effect") >= 0)
        .then(pl.lit(Team.BLUE.value))
        .otherwise(pl.lit(Team.RED.value))
    )
    colors = alt.Scale(domain=list(Team), range=[BLUE_COLOR, RED_COLOR])
    chart = alt.Chart(frame, mark=alt.MarkDef(type="bar", cornerRadius=4)).encode(
        x=alt.X("effect:Q", title="pushes towards red  <-  ->  pushes towards blue"),
        y=alt.Y("stat:N", sort="-x", title=None),
        color=alt.Color("helps:N", scale=colors, legend=None),
    )
    st.altair_chart(chart, width="stretch")
