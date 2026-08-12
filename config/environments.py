import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


@dataclass(frozen=True)
class EnvConfig:
    name: str
    base_url: str
    admin_username: str
    admin_password: str
    headless: bool


def _build_registry() -> dict[str, EnvConfig]:
    # Only one real environment exists (OrangeHRM's public demo) -- this is still
    # structured as a registry keyed by TEST_ENV, not a bare set of module-level
    # constants, so adding a real second environment later is a one-line addition
    # here rather than a refactor.
    return {
        "demo": EnvConfig(
            name="demo",
            base_url=os.environ.get("ORANGEHRM_BASE_URL", "https://opensource-demo.orangehrmlive.com"),
            admin_username=os.environ.get("ORANGEHRM_ADMIN_USER", "Admin"),
            admin_password=os.environ.get("ORANGEHRM_ADMIN_PASSWORD", "admin123"),
            headless=os.environ.get("HEADLESS", "true").lower() == "true",
        ),
    }


def get_env_config() -> EnvConfig:
    env_name = os.environ.get("TEST_ENV", "demo")
    registry = _build_registry()
    config = registry.get(env_name)
    if config is None:
        available = ", ".join(registry.keys())
        raise ValueError(f"Unknown TEST_ENV '{env_name}'. Available environments: {available}")
    return config
