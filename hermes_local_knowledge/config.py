"""Configuration models and the single resolver for local knowledge."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from contextvars import ContextVar
from dataclasses import dataclass, field
from importlib import import_module
from pathlib import Path
from typing import Any

__all__ = [
    "Config",
    "ImplicitFeedbackSettings",
    "IndexSettings",
    "OKFSettings",
    "VerifiedRoutingSettings",
    "resolve_config",
]

_CONFIG_SECTION = "local_knowledge"
_ROOT_ENV = "LOCAL_KNOWLEDGE_ROOT"
_STATE_ENV = "LOCAL_KNOWLEDGE_STATE_DIR"
_HERMES_HOME_ENV = "HERMES_HOME"
_DEFAULT_KNOWN_ENTITIES = ("Hermes", "GitHub", "MCP", "Cron")


@dataclass(frozen=True)
class IndexSettings:
    """Configurable source layout and scanner hints."""

    custom_skill_dirs: tuple[str, ...] = ("custom_skills",)
    script_dirs: tuple[str, ...] = ("scripts", "hermes_home/scripts")
    memory_dirs: tuple[str, ...] = ("memory",)
    runbook_dirs: tuple[str, ...] = ("docs",)
    known_entities: tuple[str, ...] = _DEFAULT_KNOWN_ENTITIES
    include_markdown_docs: bool = True
    exclude_dir_names: tuple[str, ...] = ()


@dataclass(frozen=True)
class OKFSettings:
    """Settings for opportunistic tool-OKF generation."""

    enabled: bool = True
    auto_generate: bool = True
    max_candidates_per_session: int = 2
    max_generation_seconds: int = 120
    min_use_count: int = 1

    @property
    def max_worker_seconds(self) -> int:
        """Return the legacy name for the generation timeout."""

        return self.max_generation_seconds


@dataclass(frozen=True)
class ImplicitFeedbackSettings:
    """Settings for learning from consumed search results."""

    enabled: bool = True
    min_confirmations: int = 2
    max_generic_queries: int = 5


@dataclass(frozen=True)
class VerifiedRoutingSettings:
    """Off-by-default private shadow reviews or cached explicit-promotion vetoes."""

    mode: str = "off"
    max_cases_per_worker: int = 1
    max_model_calls_per_case: int = 12
    max_worker_seconds: int = 300
    max_age_days: int = 30


@dataclass(frozen=True)
class Config:
    """Fully resolved local-knowledge configuration."""

    source_root: Path
    hermes_home: Path
    state_dir: Path
    index_settings: IndexSettings
    okf: OKFSettings = field(default_factory=OKFSettings)
    implicit_feedback: ImplicitFeedbackSettings = field(default_factory=ImplicitFeedbackSettings)
    source_root_source: str = "default"
    state_dir_source: str = "default"
    include_markdown_docs_source: str = "default"
    warnings: tuple[str, ...] = ()
    router_skill_path: Path | None = None
    router_skill_path_source: str = "default"
    verified_routing: VerifiedRoutingSettings = field(default_factory=VerifiedRoutingSettings)
    index_max_age_seconds: int = 3600


_OBSERVER_CONFIG: ContextVar[Config | None] = ContextVar("lk_observer_config", default=None)


def _present(value: Any) -> bool:
    return value not in (None, "")


def _first_value(section: Mapping[str, Any], *keys: str, default: Any = None) -> Any:
    for key in keys:
        value = section.get(key)
        if _present(value):
            return value
    return default


def _coerce_bool(value: Any, *, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"1", "true", "yes", "on"}:
            return True
        if lowered in {"0", "false", "no", "off"}:
            return False
    return default


def _coerce_int(value: Any, *, default: int, minimum: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _coerce_tuple(value: Any, default: tuple[str, ...]) -> tuple[str, ...]:
    if not _present(value):
        return default
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("[") and text.endswith("]"):
            text = text[1:-1]
        items = tuple(
            item.strip().strip("'\"")
            for item in text.split(",")
            if item.strip().strip("'\"")
        )
        return items or default
    if isinstance(value, (list, tuple)):
        items = tuple(str(item).strip() for item in value if str(item).strip())
        return items or default
    return default


def _resolve_path(value: Any, default: Path) -> Path:
    selected = default if not _present(value) else Path(str(value))
    return selected.expanduser().resolve()


def _resolve_profile_path(value: Any, *, hermes_home: Path, default: Path) -> Path:
    """Resolve a profile path without dereferencing its final symlink."""

    selected = default if not _present(value) else Path(str(value)).expanduser()
    if not selected.is_absolute():
        selected = hermes_home / selected
    return Path(os.path.abspath(selected))


def _strip_yaml_comment(value: str) -> str:
    quote: str | None = None
    escaped = False
    scalar_start = 0
    for index, char in enumerate(value):
        if escaped:
            escaped = False
        elif quote == '"' and char == "\\":
            escaped = True
        elif quote is not None:
            if char == quote:
                if quote == "'" and value[index + 1:index + 2] == "'":
                    escaped = True
                else:
                    quote = None
        elif char in {"'", '"'} and not value[scalar_start:index].strip():
            quote = char
        elif char == "#" and (index == 0 or value[index - 1].isspace()):
            return value[:index].rstrip()
        elif char in "[{,:" or (
            char == "-" and not value[:index].strip()
            and value[index + 1:index + 2].isspace()
        ):
            # Flow delimiters and a block-list marker begin the next scalar.
            scalar_start = index + 1
    return value.rstrip()


def _split_yaml_flow_entries(text: str) -> list[str]:
    """Split an inline collection without splitting quoted or nested commas."""
    entries: list[str] = []
    start = 1
    depth = 0
    quote: str | None = None
    escaped = False
    scalar_start = 1
    for index in range(1, len(text) - 1):
        char = text[index]
        if escaped:
            escaped = False
        elif quote == '"' and char == "\\":
            escaped = True
        elif quote is not None:
            if char == quote:
                if quote == "'" and text[index + 1] == "'":
                    escaped = True
                else:
                    quote = None
        elif char in {"'", '"'} and not text[scalar_start:index].strip():
            quote = char
        else:
            if char in "[{":
                depth += 1
            elif char in "]}":
                depth -= 1
            elif char == "," and depth == 0:
                entries.append(text[start:index])
                start = index + 1
            if char in "[{,:":
                scalar_start = index + 1
    if quote is not None or depth != 0:
        raise ValueError("unclosed inline collection in local_knowledge config")
    entries.append(text[start:-1])
    return [entry for entry in entries if entry.strip()]


def _parse_yaml_flow_mapping(text: str) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for entry in _split_yaml_flow_entries(text):
        key, value = _mapping_entry(entry)
        result[key] = _parse_yaml_scalar(value)
    return result


def _parse_yaml_scalar(value: str) -> Any:
    text = value.strip()
    if not text:
        return None
    if text.startswith("{") and text.endswith("}"):
        return _parse_yaml_flow_mapping(text)
    if text.startswith("[") and text.endswith("]"):
        return [_parse_yaml_scalar(entry) for entry in _split_yaml_flow_entries(text)]
    if text.startswith('"') and text.endswith('"'):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text[1:-1]
    if text.startswith("'") and text.endswith("'"):
        return text[1:-1].replace("''", "'")
    lowered = text.lower()
    if lowered in {"null", "~"}:
        return None
    if lowered in {"true", "yes", "on"}:
        return True
    if lowered in {"false", "no", "off"}:
        return False
    if re.fullmatch(r"[-+]?\d+", text):
        return int(text)
    if re.fullmatch(r"[-+]?(?:\d+\.\d*|\d*\.\d+)(?:[eE][-+]?\d+)?", text):
        return float(text)
    return text


def _mapping_entry(value: str) -> tuple[str, str]:
    key, separator, raw_value = value.partition(":")
    if not separator:
        raise ValueError("mapping entry has no colon")
    return key.strip().strip("'\""), raw_value.strip()


def _parse_local_section(text: str) -> dict[str, Any]:
    """Parse the small YAML subset used by ``local_knowledge`` settings."""

    raw_lines = text.splitlines()
    section_start: int | None = None
    for index, raw_line in enumerate(raw_lines):
        if not raw_line.strip() or raw_line.lstrip().startswith("#") or raw_line[:1].isspace():
            continue
        try:
            key, inline_value = _mapping_entry(_strip_yaml_comment(raw_line))
        except ValueError:
            continue
        if key != _CONFIG_SECTION:
            continue
        if inline_value:
            parsed = _parse_yaml_scalar(inline_value)
            return parsed if isinstance(parsed, dict) else {}
        section_start = index + 1
        break
    if section_start is None:
        return {}

    section: dict[str, Any] = {}
    section_indent: int | None = None
    pending_key: str | None = None
    for raw_line in raw_lines[section_start:]:
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if indent == 0:
            break
        content = _strip_yaml_comment(raw_line.strip())
        if not content:
            continue
        if section_indent is None:
            section_indent = indent
        # YAML permits sequence items at the same indentation as their key;
        # PyYAML/Hermes emit this form when saving configuration.
        is_sequence_item = content == "-" or content.startswith("- ")
        if indent == section_indent and not is_sequence_item:
            key, raw_value = _mapping_entry(content)
            if raw_value:
                section[key] = _parse_yaml_scalar(raw_value)
                pending_key = None
            else:
                section[key] = None
                pending_key = key
            continue
        if section_indent is None or indent < section_indent or pending_key is None:
            raise ValueError("unexpected indentation in local_knowledge config")
        if content == "-" or content.startswith("- "):
            values = section.get(pending_key)
            if values is None:
                values = []
                section[pending_key] = values
            if not isinstance(values, list):
                raise ValueError("mixed YAML collection in local_knowledge config")
            values.append(_parse_yaml_scalar(content[1:].strip()))
            continue
        child_key, child_value = _mapping_entry(content)
        nested = section.get(pending_key)
        if nested is None:
            nested = {}
            section[pending_key] = nested
        if not isinstance(nested, dict):
            raise ValueError("mixed YAML collection in local_knowledge config")
        nested[child_key] = _parse_yaml_scalar(child_value)
    return section


def _saved_section(text: str) -> dict[str, Any]:
    # Reuse the host parser when available, without the host loader's config
    # backups or profile state. A standalone installation needs no YAML dependency.
    for module in ("hermes_yaml", "yaml"):
        try:
            yaml = import_module(module)
        except ImportError:
            continue
        try:
            document = yaml.safe_load(text)
        except yaml.YAMLError:
            return {}
        section = document.get(_CONFIG_SECTION) if isinstance(document, Mapping) else None
        return dict(section) if isinstance(section, Mapping) else {}
    return _parse_local_section(text)


def _section_from_file(hermes_home: Path) -> dict[str, Any]:
    try:
        text = (hermes_home / "config.yaml").read_text(encoding="utf-8")
        section = _saved_section(text)
    except (OSError, UnicodeError, ValueError):
        return {}
    # The host expands path refs on normal loads. Match that for saved configs
    # using only the current environment, without loading another profile's .env.
    for key in ("hermes_home", "source_root", "root", "state_dir", "index_dir", "router_skill_path"):
        value = section.get(key)
        if isinstance(value, str):
            section[key] = re.sub(
                r"\$\{\s*(?:env:\s*)?([a-zA-Z_][a-zA-Z0-9_]*)\s*\}",
                lambda match: os.environ.get(match[1], match[0]),
                value,
            )
    return section


def _load_section(hermes_home: Path, *, explicit_home: bool) -> dict[str, Any]:
    if not explicit_home:
        try:
            from hermes_cli.config import load_config  # type: ignore[import-not-found,import-untyped]

            loaded = load_config()
        except Exception:
            pass
        else:
            if isinstance(loaded, Mapping):
                section = loaded.get(_CONFIG_SECTION, {})
                return dict(section) if isinstance(section, Mapping) else {}
    return _section_from_file(hermes_home)


def _base_hermes_home(override: Path | str | None) -> Path:
    if _present(override):
        return Path(str(override)).expanduser().resolve()
    try:
        from hermes_constants import get_hermes_home  # type: ignore[import-not-found,import-untyped]

        return Path(get_hermes_home()).expanduser().resolve()
    except Exception:
        env_home = os.environ.get(_HERMES_HOME_ENV)
        if _present(env_home):
            return Path(str(env_home)).expanduser().resolve()
        return (Path.home() / ".hermes").resolve()


def _resolve_okf_settings(section: Mapping[str, Any]) -> OKFSettings:
    defaults = OKFSettings()
    nested = section.get("okf", {})
    okf_section = nested if isinstance(nested, Mapping) else {}

    def value(name: str, *, default: Any) -> Any:
        return _first_value(
            okf_section,
            name,
            default=_first_value(section, f"okf_{name}", default=default),
        )

    max_generation_seconds = value(
        "max_generation_seconds",
        default=value("max_worker_seconds", default=defaults.max_generation_seconds),
    )
    return OKFSettings(
        enabled=_coerce_bool(value("enabled", default=defaults.enabled), default=defaults.enabled),
        auto_generate=_coerce_bool(
            value("auto_generate", default=defaults.auto_generate),
            default=defaults.auto_generate,
        ),
        max_candidates_per_session=_coerce_int(
            value("max_candidates_per_session", default=defaults.max_candidates_per_session),
            default=defaults.max_candidates_per_session,
            minimum=1,
            maximum=10,
        ),
        max_generation_seconds=_coerce_int(
            max_generation_seconds,
            default=defaults.max_generation_seconds,
            minimum=10,
            maximum=3600,
        ),
        min_use_count=_coerce_int(
            value("min_use_count", default=defaults.min_use_count),
            default=defaults.min_use_count,
            minimum=1,
            maximum=1000,
        ),
    )


def _resolve_implicit_feedback_settings(
    section: Mapping[str, Any],
) -> ImplicitFeedbackSettings:
    nested = section.get("implicit_feedback", {})
    values = nested if isinstance(nested, Mapping) else {}
    defaults = ImplicitFeedbackSettings()
    return ImplicitFeedbackSettings(
        enabled=_coerce_bool(values.get("enabled"), default=defaults.enabled),
        min_confirmations=_coerce_int(
            values.get("min_confirmations"),
            default=defaults.min_confirmations,
            minimum=1,
            maximum=10,
        ),
        max_generic_queries=_coerce_int(
            values.get("max_generic_queries"),
            default=defaults.max_generic_queries,
            minimum=1,
            maximum=100,
        ),
    )


def _resolve_verified_routing_settings(section: Mapping[str, Any]) -> VerifiedRoutingSettings:
    nested = section.get("verified_routing", {})
    values = nested if isinstance(nested, Mapping) else {}
    # Unknown values (including YAML booleans) cannot enable private capture.
    mode = values.get("mode")
    return VerifiedRoutingSettings(
        mode=mode if mode in ("shadow", "veto") else "off",
        max_cases_per_worker=_coerce_int(
            values.get("max_cases_per_worker"), default=1, minimum=1, maximum=2,
        ),
        max_model_calls_per_case=_coerce_int(
            values.get("max_model_calls_per_case"), default=12, minimum=4, maximum=24,
        ),
        max_worker_seconds=_coerce_int(
            values.get("max_worker_seconds"), default=300, minimum=30, maximum=1200,
        ),
        max_age_days=_coerce_int(
            values.get("max_age_days"), default=30, minimum=1, maximum=90,
        ),
    )


def _warnings(source_root_source: str, hermes_home: Path) -> tuple[str, ...]:
    if source_root_source != "default" or not (hermes_home / "hermes-agent").exists():
        return ()
    return (
        "local_knowledge.source_root is unset; defaulting to HERMES_HOME "
        f"({hermes_home}). Because HERMES_HOME/hermes-agent exists, indexing "
        "may be noisy. Prefer setting local_knowledge.source_root to a "
        "high-signal docs/customizations repo; runtime skills, cron jobs, "
        "and MCP config are still indexed from HERMES_HOME.",
    )


def _state_dir(section: Mapping[str, Any], data_home: Path) -> tuple[Path, str]:
    env = os.environ.get(_STATE_ENV)
    configured = _first_value(section, "state_dir", "index_dir")
    default = data_home / "local_knowledge"
    if _present(env):
        return _resolve_path(env, default), "env"
    if _present(configured):
        return _resolve_path(configured, default), "config"
    return default.resolve(), "default"


def profiles_sharing_state(cfg: Config, *, hermes_home: Path | str | None = None) -> list[str]:
    """Compare saved configs under the selected profile's root, not its data home."""
    home = _base_hermes_home(hermes_home)
    profiles_dir = home.parent if home.parent.name == "profiles" else home / "profiles"
    try:
        peer_homes = [profiles_dir.parent, *sorted(profiles_dir.iterdir())]
    except OSError:
        peer_homes = [profiles_dir.parent]
    matches = []
    for peer in peer_homes:
        label = "default" if peer == profiles_dir.parent else peer.name
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", label):
            continue
        try:
            if peer.resolve() == home or not (peer / "config.yaml").is_file():
                continue
            section = _section_from_file(peer)
            data_home = _resolve_path(_first_value(section, "hermes_home"), peer)
            if _state_dir(section, data_home)[0] == cfg.state_dir:
                matches.append(label)
        except (OSError, RuntimeError, ValueError):
            continue
    return matches


def resolve_config(hermes_home: Path | str | None = None) -> Config:
    """Resolve local-knowledge settings from one Hermes profile and the environment."""

    captured = _OBSERVER_CONFIG.get()
    if hermes_home is None and captured is not None:
        return captured
    explicit_home = _present(hermes_home)
    base_hermes_home = _base_hermes_home(hermes_home)
    section = _load_section(base_hermes_home, explicit_home=explicit_home)

    configured_hermes_home = _first_value(section, "hermes_home")
    resolved_hermes_home = (
        base_hermes_home
        if explicit_home
        else _resolve_path(configured_hermes_home, base_hermes_home)
    )

    env_root = os.environ.get(_ROOT_ENV)
    config_root = _first_value(section, "source_root", "root")
    if _present(env_root):
        configured_root = env_root
        source_root_source = "env"
    elif _present(config_root):
        configured_root = config_root
        source_root_source = "config"
    else:
        configured_root = None
        source_root_source = "default"
    source_root = _resolve_path(configured_root, resolved_hermes_home)

    state_dir, state_dir_source = _state_dir(section, resolved_hermes_home)

    configured_router_skill_path = _first_value(section, "router_skill_path")
    router_skill_path_source = "config" if _present(configured_router_skill_path) else "default"
    router_skill_path = (
        _resolve_profile_path(
            configured_router_skill_path,
            hermes_home=resolved_hermes_home,
            default=resolved_hermes_home / "skills" / "local-knowledge-router" / "SKILL.md",
        )
        if router_skill_path_source == "config"
        else None
    )
    defaults = IndexSettings()
    include_markdown_docs_value = _first_value(section, "include_markdown_docs")
    include_markdown_docs_source = (
        "config" if _present(include_markdown_docs_value) else "default"
    )
    index_settings = IndexSettings(
        custom_skill_dirs=_coerce_tuple(
            _first_value(section, "custom_skill_dirs"),
            defaults.custom_skill_dirs,
        ),
        script_dirs=_coerce_tuple(
            _first_value(section, "script_dirs"),
            defaults.script_dirs,
        ),
        memory_dirs=_coerce_tuple(
            _first_value(section, "memory_dirs"),
            defaults.memory_dirs,
        ),
        runbook_dirs=_coerce_tuple(
            _first_value(section, "runbook_dirs"),
            defaults.runbook_dirs,
        ),
        known_entities=_coerce_tuple(
            _first_value(section, "known_entities", "entities"),
            defaults.known_entities,
        ),
        include_markdown_docs=_coerce_bool(
            include_markdown_docs_value,
            default=_present(configured_root),
        ),
        exclude_dir_names=_coerce_tuple(
            _first_value(section, "exclude_dir_names"),
            defaults.exclude_dir_names,
        ),
    )

    return Config(
        source_root=source_root,
        hermes_home=resolved_hermes_home,
        state_dir=state_dir,
        index_settings=index_settings,
        router_skill_path=router_skill_path,
        router_skill_path_source=router_skill_path_source,
        okf=_resolve_okf_settings(section),
        implicit_feedback=_resolve_implicit_feedback_settings(section),
        verified_routing=_resolve_verified_routing_settings(section),
        index_max_age_seconds=_coerce_int(
            section.get("index_max_age_seconds"), default=3600, minimum=0, maximum=604800,
        ),
        source_root_source=source_root_source,
        state_dir_source=state_dir_source,
        include_markdown_docs_source=include_markdown_docs_source,
        warnings=_warnings(source_root_source, resolved_hermes_home),
    )
