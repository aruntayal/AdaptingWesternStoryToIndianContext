import pytest
from pydantic import ValidationError

import schemas as s


def test_extra_fields_are_rejected():
    with pytest.raises(ValidationError):
        s.Scene(scene_id="a", text="x", surprise=1)


def test_profile_defaults_and_result_roundtrip():
    p = s.CulturalProfile(setting_id="S5", target="a Hindi-belt city", era="present-day")
    r = s.AdaptationResult(story_id="x", profile=p, system="zero_shot", adapted_text="t")
    assert s.AdaptationResult.model_validate(r.model_dump(mode="json")) == r
