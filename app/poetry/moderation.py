from uuid import UUID

from fastapi import APIRouter, Depends, Query
from psycopg.rows import dict_row
from pydantic import BaseModel

from ..db import db_conn
from .access import require_moderator

router = APIRouter(tags=["8.4 · Модерация"])


class Priority(BaseModel):
    config_id: UUID
    task_type: str
    priority: int | None
    pending_count: int
    in_progress_count: int


class Priorities(BaseModel):
    items: list[Priority]
    total: int


@router.get(
    "/moderation/priorities",
    dependencies=[Depends(require_moderator)],
    summary="8.4 · Приоритеты типов сообщений",
)
def priorities(
    only_active: bool = False,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    conn=Depends(db_conn),
) -> Priorities:
    with conn.cursor(row_factory=dict_row) as cur:
        rows = cur.execute(
            """
            WITH counts AS (
                SELECT c.id AS config_id, c.task_type, c.priority,
                       count(t.id) FILTER (WHERE t.status = 1) AS pending_count,
                       count(t.id) FILTER (WHERE t.status = 2) AS in_progress_count
                FROM moderation_config c
                LEFT JOIN moderation_tasks t ON t.config_id = c.id AND t.status IN (1, 2)
                GROUP BY c.id, c.task_type, c.priority
                HAVING NOT %s OR count(t.id) > 0
            )
            SELECT totals.total, page.*
            FROM (SELECT count(*) AS total FROM counts) totals
            LEFT JOIN (
                SELECT * FROM counts
                ORDER BY priority DESC NULLS LAST, task_type, config_id
                LIMIT %s OFFSET %s
            ) page ON TRUE
            ORDER BY priority DESC NULLS LAST, task_type, config_id
        """,
            (only_active, limit, offset),
        ).fetchall()
    return Priorities(
        total=rows[0]["total"],
        items=[Priority(**r) for r in rows if r["config_id"] is not None],
    )
