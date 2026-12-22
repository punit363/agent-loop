"""Server-side credential loading for the model and sandbox clients."""
import os
from pathlib import Path
import tomllib

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


class ConfigurationError(RuntimeError):
    """A required server credential is missing or invalidly configured."""


def get_api_key(name: str) -> str:
    value = os.getenv(name)
    if value is None:
        value = dotenv_values(ROOT / ".env").get(name)
    if value is None:
        secrets_file = ROOT / ".streamlit" / "secrets.toml"
        if secrets_file.is_file():
            try:
                with secrets_file.open("rb") as file:
                    value = tomllib.load(file).get(name)
            except (OSError, tomllib.TOMLDecodeError) as error:
                raise ConfigurationError("Unable to read deployment secrets.") from error
    if not isinstance(value, str) or not value.strip():
        raise ConfigurationError(
            f"{name} is missing or empty. Configure it in the environment, .env, or deployment secrets."
        )
    return value.strip()


def validate_configuration() -> None:
    get_api_key("OPENROUTER_API_KEY")
    get_api_key("DAYTONA_API_KEY")
