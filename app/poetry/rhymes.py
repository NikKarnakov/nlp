from math import isfinite
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from psycopg.rows import dict_row

from ..db import db_conn
from .scoring import Accuracy, Comparison, Input, compare

router = APIRouter(tags=["6.2.2 · Точность рифмы"])


class MatchAccuracy(Accuracy):
    rhyme_match_id: UUID
    word_1: str
    word_2: str
    has_score: bool


@router.get(
    "/rhymes/{rhyme_match_id}/accuracy", summary="6.2.2 · Точность сохранённой рифмы"
)
def match_accuracy(rhyme_match_id: UUID, conn=Depends(db_conn)) -> MatchAccuracy:
    with conn.cursor(row_factory=dict_row) as cur:
        row = cur.execute(
            """
            SELECT rm.id AS rhyme_match_id, a.text AS word_1, b.text AS word_2,
                   rm.accuracy_score
            FROM rhyme_matches rm
            JOIN dictionary_words a ON a.id = rm.word_form_1_id
            JOIN dictionary_words b ON b.id = rm.word_form_2_id
            WHERE rm.id = %s
        """,
            (rhyme_match_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Рифма не найдена")
    raw = row.pop("accuracy_score")
    known = raw is not None and isfinite(raw)
    score = max(0.0, min(1.0, raw)) if known else 0.0
    return MatchAccuracy(
        **row,
        has_score=known,
        accuracy_score=score,
        accuracy_percent=round(100 * score, 2),
    )


@router.post("/rhymes/accuracy", summary="Сопоставить две транскрипции")
def compute_accuracy(data: Input) -> Comparison:
    """Без номера ударения передавайте окончание от ударной гласной. С номером — транскрипцию целиком."""
    return compare(data)
