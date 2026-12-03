import os


class ConfigError(Exception):
    pass


def get_key(name: str) -> str:
    """Return the environment variable's value, or raise if it is missing or blank."""
    value = os.getenv(name, "").strip()
    if not value:
        raise ConfigError(f"{name} is not set. Add it to .env")
    return value
