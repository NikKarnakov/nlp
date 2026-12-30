import os

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.db import db_conn
from app.main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("MODERATOR_TOKEN", "test-token")
    monkeypatch.setenv("MODERATOR_USER_ID", "10000000-0000-0000-0000-000000000001")
    monkeypatch.setenv("MODERATOR_ROLE", "moderator")
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("""
    CREATE TEMP TABLE roles(id uuid PRIMARY KEY, name varchar);
CREATE TEMP TABLE users(id uuid PRIMARY KEY, role_id uuid REFERENCES roles, banned_to timestamptz);
INSERT INTO roles VALUES (md5('role')::uuid,'moderator');
INSERT INTO users VALUES ('10000000-0000-0000-0000-000000000001',md5('role')::uuid,NULL);
        CREATE TEMP TABLE dictionary_words(id uuid PRIMARY KEY, text varchar);
            CREATE TEMP TABLE rhyme_matches(id uuid PRIMARY KEY, word_form_1_id uuid,
                word_form_2_id uuid, accuracy_score float);
            CREATE TEMP TABLE moderation_config(id uuid PRIMARY KEY, task_type varchar, priority int);
            CREATE TEMP TABLE moderation_tasks(id uuid DEFAULT gen_random_uuid(), config_id uuid, status smallint);
            INSERT INTO pg_temp.dictionary_words VALUES
                (md5('a')::uuid,'морозы'), (md5('b')::uuid,'слёзы');
            INSERT INTO pg_temp.rhyme_matches VALUES
                ('d0000000-0000-0000-0000-000000000001',md5('a')::uuid,md5('b')::uuid,0.95);
            INSERT INTO pg_temp.moderation_config VALUES
                (md5('a')::uuid,'word',2), (md5('b')::uuid,'poem',2),
                (md5('c')::uuid,'rhyme',5), (md5('d')::uuid,'other',NULL);
            INSERT INTO pg_temp.moderation_tasks(config_id,status) VALUES
                (md5('a')::uuid,1), (md5('a')::uuid,2), (md5('a')::uuid,1),
                (md5('b')::uuid,3), (md5('b')::uuid,4), (md5('c')::uuid,2);
        """)
        app.dependency_overrides[db_conn] = lambda: conn
        try:
            with TestClient(app) as session:
                session.db = conn
                yield session
        finally:
            app.dependency_overrides.pop(db_conn)
            conn.rollback()
