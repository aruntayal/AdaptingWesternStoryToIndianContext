from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())


class Scene(_Base):
    scene_id: str
    text: str


class Story(_Base):
    id: str
    title: str
    text: str
    source_culture: str
    scenes: list[Scene] = Field(default_factory=list)


class CulturalProfile(_Base):
    """The target setting. The same profile goes to the generator, the judge and the raters."""
    country: str = "India"
    sub_region: str = "hindi-belt"
    setting: str | None = None   # "urban", "rural", or None for a kingdom / folk setting
    era: str = "present-day"     # "present-day" or "folk-tale"
    language: str = "indian_english_standard"
    state: str | None = None
    setting_id: str | None = None  # S1-S9 from configs/setting_map.yaml
    target: str | None = None      # the target setting in plain words


class AdaptationResult(_Base):
    story_id: str
    profile: CulturalProfile
    system: str
    adapted_title: str = ""
    adapted_text: str
    metrics: dict[str, float] = Field(default_factory=dict)
    cost: float = 0.0
    latency: float = 0.0
    model_ids: dict[str, str] = Field(default_factory=dict)
    prompt_hashes: dict[str, str] = Field(default_factory=dict)
    seed: int | None = None
