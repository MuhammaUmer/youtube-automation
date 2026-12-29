"""Config loading: YAML file + .env overrides. No secrets in code."""
from __future__ import annotations
import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


@dataclass
class Config:
    channel_name: str = "Deep Curiosity History"
    timezone: str = "Asia/Karachi"
    long_times: list[str] = field(default_factory=lambda: ["17:00", "23:00"])
    short_times: list[str] = field(
        default_factory=lambda: ["04:00", "08:00", "12:00", "16:00", "20:00", "00:00"])
    daily_upload_limit: int = 8
    audience_countries: list[str] = field(default_factory=lambda: ["UK", "DE", "US", "CA"])
    language: str = "en"
    data_dir: str = "data"
    token_file: str = "data/youtube-token.json"
    client_secret_file: str = "data/client_secret.json"
    llm_api_key: str = ""             # from env LLM_API_KEY only
    llm_model: str = "gpt-4o-mini"
    # Hardware: 8GB RAM, no GPU. CPU-only, one render at a time.
    render_preset: str = "veryfast"
    render_threads: int = 2
    max_parallel_renders: int = 1
    memory_limit_mb: int = 4096
    long_resolution: str = "1280x720"
    short_resolution: str = "720x1280"

    @classmethod
    def load(cls, path: str | Path = "config.yaml") -> "Config":
        cfg = cls()
        p = Path(path)
        if p.exists() and yaml is not None:
            raw = yaml.safe_load(p.read_text()) or {}
            ch = raw.get("channel", {})
            sch = raw.get("schedule", {})
            lim = raw.get("limits", {})
            aud = raw.get("audience", {})
            paths = raw.get("paths", {})
            cfg.channel_name = ch.get("name", cfg.channel_name)
            cfg.timezone = sch.get("timezone", cfg.timezone)
            cfg.long_times = sch.get("long_times", cfg.long_times)
            cfg.short_times = sch.get("short_times", cfg.short_times)
            cfg.daily_upload_limit = int(lim.get("daily_uploads", cfg.daily_upload_limit))
            cfg.audience_countries = aud.get("countries", cfg.audience_countries)
            cfg.language = aud.get("language", cfg.language)
            cfg.data_dir = paths.get("data_dir", cfg.data_dir)
            cfg.token_file = paths.get("token_file", cfg.token_file)
            cfg.client_secret_file = paths.get("client_secret_file", cfg.client_secret_file)
            hw = raw.get("hardware", {})
            cfg.render_preset = hw.get("render_preset", cfg.render_preset)
            cfg.render_threads = int(hw.get("render_threads", cfg.render_threads))
            cfg.max_parallel_renders = int(hw.get("max_parallel_renders", 1))
            cfg.memory_limit_mb = int(hw.get("memory_limit_mb", cfg.memory_limit_mb))
            cfg.long_resolution = hw.get("long_resolution", cfg.long_resolution)
            cfg.short_resolution = hw.get("short_resolution", cfg.short_resolution)
        # .env (simple KEY=VALUE, no dependency) + real environment wins
        env_file = Path(".env")
        if env_file.exists():
            for line in env_file.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())
        cfg.llm_api_key = os.environ.get("LLM_API_KEY", "")
        cfg.llm_model = os.environ.get("LLM_MODEL", cfg.llm_model)
        return cfg
