"""Детерминированное сопоставление русских фонетических окончаний."""

import re
import unicodedata
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

VOWELS = "аэыоуи"
CONSONANTS = "бвгджзйклмнпрстфхцчшщ"
SOUND = re.compile(f"[{VOWELS}]|[{CONSONANTS}]ʲ?")
Ending = Annotated[list[str], Field(min_length=1, max_length=128)]


def normalize(sounds: list[str]) -> list[str]:
    tokens = [
        unicodedata.normalize("NFC", x.strip().lower()).replace("'", "ʲ")
        for x in sounds
    ]
    if not all(SOUND.fullmatch(t) for t in tokens):
        raise ValueError("Нужны отдельные звуки русской транскрипции, например о з ы")
    return tokens


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")
    left: Ending = Field(examples=[["о", "з", "ы"]])
    right: Ending = Field(examples=[["о", "с", "ы"]])
    left_stress: int | None = Field(
        None, ge=0, strict=True, description="Номер ударной гласной с нуля"
    )
    right_stress: int | None = Field(
        None, ge=0, strict=True, description="Номер ударной гласной с нуля"
    )
    method: Literal["levenshtein-v1", "stress-v2"] = "levenshtein-v1"

    @model_validator(mode="after")
    def validate_sounds(self):
        for sounds, stress in [
            (self.left, self.left_stress),
            (self.right, self.right_stress),
        ]:
            ending(sounds, stress)
        return self


def ending(sounds, stress):
    tokens = normalize(sounds)
    if stress is None:
        if tokens[0] not in VOWELS:
            raise ValueError("Начните с ударной гласной или укажите её номер")
        return tokens
    indices = [i for i, t in enumerate(tokens) if t in VOWELS]
    if stress >= len(indices):
        raise ValueError("Такой гласной в транскрипции нет")
    return tokens[indices[stress] :]


class Accuracy(BaseModel):
    accuracy_score: float = Field(ge=0, le=1)
    accuracy_percent: float = Field(ge=0, le=100)


class Step(BaseModel):
    left: str | None
    right: str | None
    operation: Literal["match", "replace", "insert", "delete"]


class Comparison(Accuracy):
    method: str
    left_ending: list[str]
    right_ending: list[str]
    stress_match: bool
    edit_distance: int
    normalization: int
    alignment: list[Step]


def pair(a, b):
    return Step(left=a, right=b, operation="match" if a == b else "replace")


def align(a, b):
    """Единичные цены. При равенстве предпочитаем диагональ."""
    n, m = len(a), len(b)
    d = [list(range(m + 1))] + [[i] + [0] * m for i in range(1, n + 1)]
    for i, x in enumerate(a, 1):
        for j, y in enumerate(b, 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (x != y))
    path = []
    i, j = n, m
    while i or j:
        if i and j and d[i][j] == d[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            path.append(pair(a[i - 1], b[j - 1]))
            i -= 1
            j -= 1
        elif i and d[i][j] == d[i - 1][j] + 1:
            path.append(Step(left=a[i - 1], right=None, operation="delete"))
            i -= 1
        else:
            path.append(Step(left=None, right=b[j - 1], operation="insert"))
            j -= 1
    return d[n][m], path[::-1]


def compare(data: Input) -> Comparison:
    a, b = ending(data.left, data.left_stress), ending(data.right, data.right_stress)
    same = a[0] == b[0]
    if data.method == "stress-v2":
        # Ударные ядра привязаны друг к другу. Вес каждого равен двум.
        cost, path = align(a[1:], b[1:])
        path.insert(0, pair(a[0], b[0]))
        cost += 2 * int(not same)
        norm = max(len(a), len(b)) + 1
    else:
        cost, path = align(a, b)
        norm = max(len(a), len(b))
    score = (norm - cost) / norm
    return Comparison(
        method=data.method,
        accuracy_score=score,
        accuracy_percent=round(100 * score, 2),
        left_ending=a,
        right_ending=b,
        stress_match=same,
        edit_distance=cost,
        normalization=norm,
        alignment=path,
    )
