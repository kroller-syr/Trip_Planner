from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


def get_env(key: str, required: bool = True) -> Optional[str]:
    value = os.getenv(key)
    if required and not value:
        raise EnvironmentError(f"Missing required environment variable: {key}")
    return value


OPENAI_API_KEY = get_env("OPENAI_API_KEY", required=False)
SERPAPI_KEY = get_env("SERPAPI_KEY", required=False)
GOOGLE_PLACES_API_KEY = get_env("GOOGLE_PLACES_API_KEY", required=False)
