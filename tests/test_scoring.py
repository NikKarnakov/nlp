from itertools import product

import pytest
from pydantic import ValidationError

from app.poetry.scoring import Input, compare


@pytest.mark.parametrize("method", ["stress-v2", "levenshtein-v1"])
def test_properties(method):
    samples = [["а", *s] for n in range(4) for s in product("тас", repeat=n)]
    for left, right in product(samples, repeat=2):
        r = compare(Input(left=left, right=right, method=method))
        assert (
            r.accuracy_score
            == compare(Input(left=right, right=left, method=method)).accuracy_score
        )
        assert (r.accuracy_score == 1) == (left == right)
        assert [x.left for x in r.alignment if x.left] == left
        assert [x.right for x in r.alignment if x.right] == right


def test_stressed_vowel():
    d = {
        "left": list("марозы"),
        "left_stress": 1,
        "right": list("слазы"),
        "right_stress": 0,
    }
    assert compare(Input(**d)).accuracy_percent == 66.67
    r = compare(Input(**d, method="stress-v2"))
    assert not r.stress_match and r.accuracy_percent == 50
    assert r.left_ending == list("озы")


def test_soft():
    assert compare(Input(left=[" О ", "Н'"], right=["о", "нʲ"])).accuracy_score == 1


@pytest.mark.parametrize(
    "params",
    [
        {"left": ["морозы"]},
        {"left": ["к", "т"]},
        {"left_stress": 1},
        {"left_stress": True},
        {"left": ["е"]},
        {"method": "v3"},
        {"other": 1},
    ],
)
def test_bad_input(params):
    with pytest.raises(ValidationError):
        Input(**({"left": ["а"], "right": ["а"]} | params))
