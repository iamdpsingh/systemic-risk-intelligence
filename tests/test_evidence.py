import copy

import pytest

from platform_systemic.evidence import identified, references, sources


def test_unique_complete_named_objects():
    assert identified([], 2, empty=True) == {}
    for value in [[1], [{}], [{"id": "x"}, {"id": "x"}]]:
        with pytest.raises(ValueError):
            identified(value, 2)


def test_availability_and_references(example):
    _, evidence = sources(example)
    assert references(["synthetic"], evidence) is None
    for refs in [[], ["unknown"], ["synthetic", "synthetic"]]:
        with pytest.raises(ValueError):
            references(refs, evidence)
    bad = copy.deepcopy(example)
    bad["sources"][0]["available_at"] = "2030-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        sources(bad)
