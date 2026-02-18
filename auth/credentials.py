"""Generate access token for Guppy/GraphQL API (Gen3)."""

import os
import logging

logger = logging.getLogger(__name__)


def generate_access_token() -> str:
    """Return Gen3 access token using credentials.json. Raises on failure."""
    try:
        from gen3.auth import Gen3Auth
    except ImportError:
        raise RuntimeError("gen3 package is required for generate_access_token")
    base_url = "https://portal-dev.pedscommons.org"
    credentials_file = "./credentials.json"
    if not os.path.exists(credentials_file):
        raise FileNotFoundError(f"Credentials file not found at {credentials_file}")
    auth = Gen3Auth(endpoint=base_url, refresh_file=credentials_file)
    token = auth.get_access_token()
    logger.info("Successfully generated new access token")
    return token
