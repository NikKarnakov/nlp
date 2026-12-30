import os
from secrets import compare_digest
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..db import db_conn

bearer = HTTPBearer(auto_error=False)


def require_moderator(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    conn=Depends(db_conn),
):
    """Автономный режим для одного оператора. В общем API подключить блок 2."""
    token = os.getenv("MODERATOR_TOKEN")
    try:
        user_id = UUID(os.getenv("MODERATOR_USER_ID", ""))
    except ValueError:
        raise HTTPException(503, "Не настроен пользователь модерации") from None
    if not token:
        raise HTTPException(503, "Доступ модератора не настроен")
    if not credentials:
        raise HTTPException(
            401, "Требуется авторизация", headers={"WWW-Authenticate": "Bearer"}
        )
    if not compare_digest(credentials.credentials.encode(), token.encode()):
        raise HTTPException(403, "Доступ запрещён")
    role = os.getenv("MODERATOR_ROLE", "moderator")
    allowed = conn.execute(
        """
        SELECT 1 FROM users u JOIN roles r ON r.id=u.role_id
        WHERE u.id=%s AND r.name=%s AND (u.banned_to IS NULL OR u.banned_to<=now())
    """,
        (user_id, role),
    ).fetchone()
    if not allowed:
        raise HTTPException(403, "Доступ запрещён")
    return user_id
