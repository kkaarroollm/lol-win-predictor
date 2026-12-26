import polars as pl
import streamlit as st

from lol import (
    AWS,
    PATHS,
    TARGET,
    Level,
    Team,
    WinPredictor,
    build_features,
    cloud,
    load_report,
    load_rows,
    ui,
)
from lol.design import system_design
from lol.schemas import TrainingReport

st.set_page_config(page_title="lol win predictor", layout="centered")


@st.cache_data(ttl=3600)
def download_models() -> None:
    if AWS.models_uri:
        cloud.download(f"{AWS.models_uri}/latest", PATHS.models)


def model_version() -> float:
    download_models()
    return (PATHS.models / "metrics.json").stat().st_mtime


@st.cache_resource
def load_predictor(level: Level, version: float) -> WinPredictor:  # noqa: ARG001
    return WinPredictor.load(level)


@st.cache_data(ttl=3600)
def load_games() -> pl.DataFrame:
    raw = load_rows(PATHS.matches)
    return build_features(raw).with_columns(raw[TARGET])


@st.cache_data
def cached_report(version: float) -> TrainingReport:  # noqa: ARG001
    return load_report()


def load_random_game() -> None:
    game = load_games().sample(1).row(0, named=True)
    ui.show_real_game(game, Team.BLUE if game[TARGET] else Team.RED)


ui.style()
ui.banner()
download_models()
if not (PATHS.models / "metrics.json").exists():
    st.info("the model is not trained yet, come back after the next training run")
    st.stop()
predict, design = st.tabs(["predict", "how it works"])

with predict:
    picker, sample = st.columns([3, 1], vertical_alignment="bottom")
    with picker:
        level = ui.level_picker()
    if not load_games().is_empty():
        sample.button("load a real game", on_click=load_random_game, width="stretch")

    predictor = load_predictor(level, model_version())
    with st.container(border=True):
        st.markdown("### state of the game at 10:00")
        values = {stat.name: ui.stat_input(stat) for stat in predictor.stats}

    ui.tug_of_war(predictor.blue_chance(values))
    accuracy = cached_report(model_version()).levels[level].accuracy
    st.caption(f"this level is right in {accuracy:.0%} of games it has never seen")

    if len(predictor.stats) > 1:
        st.markdown("### what moved the prediction")
        ui.effect_chart(predictor.effects(values))

with design:
    system_design()
    st.markdown("### the model")
    report = cached_report(model_version())
    st.write(
        "logistic regression on the differences between the teams (blue minus red), "
        f"trained on {report.matches} ranked games from Diamond IV to Master on "
        f"EUW, patches {', '.join(report.patches)}, played between "
        f"{report.first_game} and {report.last_game}. "
        f"tested on {report.test_games} games it never saw during training."
    )
    levels = [{"level": k, **v.model_dump()} for k, v in report.levels.items()]
    models = [{"model": k, **v.model_dump()} for k, v in report.models.items()]
    st.dataframe(pl.DataFrame(levels), hide_index=True)
    st.write("all stats, other models for comparison:")
    st.dataframe(pl.DataFrame(models), hide_index=True)

st.divider()
st.caption(
    "data: Riot Games API, collected daily. images: Riot Games (Data Dragon, "
    "CommunityDragon). "
    "lol win predictor isn't endorsed by Riot Games and doesn't reflect the views "
    "or opinions of Riot Games or anyone officially involved in producing or "
    "managing Riot Games properties. Riot Games and all associated properties are "
    "trademarks or registered trademarks of Riot Games, Inc."
)
