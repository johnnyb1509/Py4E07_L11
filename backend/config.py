"""Read settings from environment variables (optionally loaded from .env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def load_config():
    # Variables already set by the operating system win over the .env file.
    load_dotenv(ENV_FILE)
    return {
        "PORT": int(os.getenv("PORT", "5000")),
        "TEAM_NAME": os.getenv("TEAM_NAME", "Bài 11"),
        "SECRET_KEY": os.getenv("SECRET_KEY", ""),
    }
