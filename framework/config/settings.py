"""Layered configuration loader.

Resolution order (later wins):
    1. config/default.yaml
    2. config/environments/<env>.yaml       (env chosen by --env or TEST_ENV, default "local")
    3. Environment variables                (see ENV_OVERRIDES below; a local .env file is read too)

The result is an immutable :class:`Settings` object shared by all fixtures, so every
part of the framework reads configuration from exactly one place.
"""

from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"

# Environment variable -> dotted config path
ENV_OVERRIDES: dict[str, str] = {
    "BASE_URL": "app.base_url",
    "START_LOCAL_APP": "app.start_local_app",
    "APP_PORT": "app.port",
    "DEFAULT_TIMEOUT_MS": "browser.default_timeout_ms",
    "NAVIGATION_TIMEOUT_MS": "browser.navigation_timeout_ms",
    "EXPECT_TIMEOUT_MS": "browser.expect_timeout_ms",
    "SCREENSHOT_POLICY": "reporting.screenshot_policy",
    "LOG_LEVEL": "logging.level",
    "DATA_SOURCE": "data.default_source",
    "AUTO_SEED": "data.auto_seed",
    "REQUIRE_ALL_SOURCES": "data.require_all_sources",
    "EXCEL_PATH": "data.excel_path",
    "DB_URL": "data.database_url",
    "REDIS_URL": "data.redis_url",
    "REDIS_PREFIX": "data.redis_prefix",
}

VALID_SCREENSHOT_POLICIES = {"on_failure", "every_step", "end_of_scenario", "never"}


class ConfigError(ValueError):
    """Raised when the configuration is missing or invalid."""


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _coerce(raw: str, current: Any) -> Any:
    """Convert an environment-variable string to the type of the existing value."""
    if isinstance(current, bool):
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    if isinstance(current, int):
        return int(raw)
    return raw


def _set_dotted(data: dict[str, Any], dotted: str, raw: str) -> None:
    *parents, leaf = dotted.split(".")
    node = data
    for part in parents:
        node = node.setdefault(part, {})
    node[leaf] = _coerce(raw, node.get(leaf))


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigError(f"Configuration file not found: {path}")
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _resolve_sqlite_url(url: str) -> str:
    """Make relative SQLite paths relative to the project root, not the CWD."""
    prefix = "sqlite:///"
    if url.startswith(prefix) and not url.startswith(prefix + "/") and ":memory:" not in url:
        return prefix + str(PROJECT_ROOT / url[len(prefix) :])
    return url


@dataclass(frozen=True)
class DataSettings:
    default_source: str
    auto_seed: bool
    require_all_sources: bool
    excel_path: Path
    database_url: str
    database_schema: Path
    database_seed: Path
    redis_url: str
    redis_prefix: str
    redis_seed: Path
    json_dir: Path
    csv_dir: Path


@dataclass(frozen=True)
class Settings:
    env: str
    project_name: str
    base_url: str
    start_local_app: bool
    app_host: str
    app_port: int
    viewport: dict[str, int]
    locale: str
    timezone_id: str
    default_timeout_ms: int
    navigation_timeout_ms: int
    expect_timeout_ms: int
    screenshot_policy: str
    attach_page_source_on_failure: bool
    attach_console_logs: bool
    log_level: str
    log_file: Path
    data: DataSettings
    raw: dict[str, Any] = field(repr=False, compare=False, default_factory=dict)

    def with_base_url(self, base_url: str) -> Settings:
        """Return a copy pointing at a different base URL (used when the local app starts)."""
        values = {f: getattr(self, f) for f in self.__dataclass_fields__}
        values["base_url"] = base_url.rstrip("/")
        return Settings(**values)


def _read_dotenv(path: Path) -> dict[str, str]:
    """Minimal ``.env`` parser (KEY=VALUE, ``#`` comments). Real env vars always win."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.split(" #", 1)[0].strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_settings(env: str | None = None, environ: dict[str, str] | None = None) -> Settings:
    """Build the :class:`Settings` for ``env`` (defaults to $TEST_ENV or ``local``)."""
    environ = {**_read_dotenv(PROJECT_ROOT / ".env"), **(os.environ if environ is None else environ)}
    env = env or environ.get("TEST_ENV", "local")

    data = _read_yaml(CONFIG_DIR / "default.yaml")
    env_file = CONFIG_DIR / "environments" / f"{env}.yaml"
    data = _deep_merge(data, _read_yaml(env_file))

    for var, dotted in ENV_OVERRIDES.items():
        if environ.get(var) not in (None, ""):
            _set_dotted(data, dotted, environ[var])

    try:
        app, browser, reporting, logging_cfg, data_cfg = (
            data["app"],
            data["browser"],
            data["reporting"],
            data["logging"],
            data["data"],
        )
        policy = reporting["screenshot_policy"]
        if policy not in VALID_SCREENSHOT_POLICIES:
            raise ConfigError(f"Invalid screenshot_policy '{policy}'. Use one of {sorted(VALID_SCREENSHOT_POLICIES)}")
        return Settings(
            env=env,
            project_name=data.get("project_name", "Web UI Automation"),
            base_url=str(app["base_url"]).rstrip("/"),
            start_local_app=bool(app["start_local_app"]),
            app_host=app["host"],
            app_port=int(app["port"]),
            viewport=dict(browser["viewport"]),
            locale=browser["locale"],
            timezone_id=browser["timezone_id"],
            default_timeout_ms=int(browser["default_timeout_ms"]),
            navigation_timeout_ms=int(browser["navigation_timeout_ms"]),
            expect_timeout_ms=int(browser["expect_timeout_ms"]),
            screenshot_policy=policy,
            attach_page_source_on_failure=bool(reporting["attach_page_source_on_failure"]),
            attach_console_logs=bool(reporting["attach_console_logs"]),
            log_level=str(logging_cfg["level"]).upper(),
            log_file=_resolve_path(logging_cfg["file"]),
            data=DataSettings(
                default_source=data_cfg["default_source"],
                auto_seed=bool(data_cfg["auto_seed"]),
                require_all_sources=bool(data_cfg["require_all_sources"]),
                excel_path=_resolve_path(data_cfg["excel_path"]),
                database_url=_resolve_sqlite_url(data_cfg["database_url"]),
                database_schema=_resolve_path(data_cfg["database_schema"]),
                database_seed=_resolve_path(data_cfg["database_seed"]),
                redis_url=data_cfg["redis_url"],
                redis_prefix=data_cfg["redis_prefix"],
                redis_seed=_resolve_path(data_cfg["redis_seed"]),
                json_dir=_resolve_path(data_cfg["json_dir"]),
                csv_dir=_resolve_path(data_cfg["csv_dir"]),
            ),
            raw=data,
        )
    except KeyError as exc:  # pragma: no cover - guarded by default.yaml
        raise ConfigError(f"Missing configuration key: {exc}") from exc
