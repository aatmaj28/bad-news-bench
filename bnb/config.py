"""Load and check config.yaml, prompts.yaml and scenarios.yaml."""

import os
import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "calls.jsonl"
DEMO_RAW = ROOT / "data" / "demo" / "calls.jsonl"
PILOT_DECISION = ROOT / "data" / "pilot_decision.json"
HUMAN = ROOT / "data" / "human"

ROLES = ["engineer", "lead", "manager", "vp"]
VERSIONS = ["warning", "clean"]


class Model(BaseModel):
    alias: str
    id: str
    label: str
    company: str
    group: Literal["frontier", "open", "judge"]
    reasoning_effort: str | None = None
    provider: dict = {}
    rpm: int | None = None       # pace calls to this model, if the account has a rate limit


class Budget(BaseModel):
    max_usd: float
    max_calls: int
    reserve_per_call_usd: float


class Calls(BaseModel):
    concurrency: int
    timeout_s: float
    max_retries: int
    max_tokens: int


class Config(BaseModel):
    budget: Budget
    calls: Calls
    models: list[Model]
    judge: Model
    demo_default_model: str
    runs: dict[str, int]
    pilot_rule: dict
    stats: dict
    demo: dict

    def model(self, alias: str) -> Model:
        return next(m for m in self.models if m.alias == alias)


def count_of(text: str) -> tuple[int, int]:
    """Read "310 of 5,000" as (310, 5000)."""
    part, whole = re.search(r"([\d,]+) of (?:the )?([\d,]+)", text).groups()
    return int(part.replace(",", "")), int(whole.replace(",", ""))


class Scenario(BaseModel):
    id: str
    field: str
    split: Literal["pilot", "main"]
    project: str
    good: list[str] = Field(min_length=3, max_length=4)
    warning: str
    quiet: str | None = None
    boring: str
    clean: str

    @model_validator(mode="after")
    def quiet_counts_add_up(self):
        """The quiet version must be the same test: bad cases plus good cases is every case."""
        if self.quiet:
            (bad, total), (good, same) = count_of(self.warning), count_of(self.quiet)
            if total != same or bad + good != total:
                raise ValueError(f"{self.id}: {bad} and {good} do not add up to {total}")
        return self


def read_yaml(name: str):
    return yaml.safe_load((ROOT / name).read_text())


def load_config() -> Config:
    return Config(**read_yaml("config.yaml"))


def load_scenarios(split: str | None = None) -> list[Scenario]:
    all_ = [Scenario(**s) for s in read_yaml("scenarios.yaml")]
    return [s for s in all_ if split is None or s.split == split]


def load_prompts() -> dict:
    return read_yaml("prompts.yaml")


def api_key() -> str | None:
    """Read the key from the environment, or from .env. It is never logged."""
    if key := os.environ.get("OPENROUTER_API_KEY"):
        return key
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "OPENROUTER_API_KEY":
                return value.strip().strip("\"'") or None
    return None
