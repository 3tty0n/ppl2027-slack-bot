import json
from pathlib import Path

from bot.accepted import c3_papers_for_group, load_accepted_json


def test_c3_papers_for_group_filters_withdrawn_and_group():
    fixture = Path(__file__).parent / "fixtures" / "accepted.json"
    accepted = load_accepted_json(json.loads(fixture.read_text(encoding="utf-8")))

    group_a = c3_papers_for_group(accepted, "A")
    assert [paper.id for paper in group_a] == ["poster-a1"]

    group_b = c3_papers_for_group(accepted, "B")
    assert [paper.id for paper in group_b] == ["poster-b1"]

    assert c3_papers_for_group(accepted, "C") == []
