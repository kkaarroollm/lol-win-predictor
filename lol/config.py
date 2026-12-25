from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
BLUE_COLOR = "#1e6fd9"
RED_COLOR = "#d13447"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LOL_", env_file=ROOT / ".env", extra="ignore"
    )


class PathSettings(Settings):
    matches: str = str(ROOT / "data" / "matches")
    reports: str = str(ROOT / "data" / "reports")
    models: Path = ROOT / "models"


class TrainingSettings(Settings):
    seed: int = 42
    test_share: float = 0.2
    min_matches: int = 500
    tolerance: float = 0.01


class AwsSettings(Settings):
    models_uri: str = ""
    riot_key_parameter: str = "/lol/riot-api-key"
    collect_minutes: float = 13


class RiotSettings(Settings):
    model_config = SettingsConfigDict(
        env_prefix="RIOT_", env_file=ROOT / ".env", extra="ignore"
    )

    api_key: SecretStr | None = None


PATHS = PathSettings()
TRAINING = TrainingSettings()
AWS = AwsSettings()
