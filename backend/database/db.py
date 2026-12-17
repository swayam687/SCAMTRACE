"""SQLite connection and schema initialization for SCAMTRACE."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "scamtrace.db"


def get_db_path() -> Path:
    """Return the SQLite database path (backend/database/scamtrace.db)."""
    return DB_PATH


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row access and guaranteed close on exit."""
    target = db_path or get_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    """Initialize SQLite tables for source registry and verified scam patterns."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS schema_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS source_registry (
                source_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                short_name TEXT NOT NULL,
                source_type TEXT NOT NULL,
                authority_level TEXT NOT NULL,
                url TEXT NOT NULL,
                helpline TEXT,
                description TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS verified_patterns (
                id TEXT PRIMARY KEY,
                vector_index INTEGER NOT NULL UNIQUE,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                reference_passage TEXT NOT NULL,
                source_id TEXT NOT NULL,
                source_name TEXT NOT NULL,
                publication_date TEXT NOT NULL,
                source_url TEXT NOT NULL,
                key_indicators_json TEXT NOT NULL,
                safety_steps_json TEXT NOT NULL,
                indexed_at TEXT NOT NULL,
                FOREIGN KEY (source_id) REFERENCES source_registry(source_id)
            );

            CREATE TABLE IF NOT EXISTS scam_reports (
                report_id TEXT PRIMARY KEY,
                scrubbed_text TEXT NOT NULL,
                detected_language TEXT NOT NULL,
                detected_script TEXT NOT NULL,
                created_at TEXT NOT NULL,
                top_matched_pattern_id TEXT,
                similarity_to_pattern REAL NOT NULL,
                match_state TEXT NOT NULL,
                cluster_id TEXT NOT NULL,
                is_demo_seed INTEGER NOT NULL DEFAULT 0,
                vector_blob BLOB NOT NULL
            );
            """
        )
        conn.execute(
            "INSERT OR REPLACE INTO schema_meta (key, value) VALUES ('version', '0.3.0')"
        )
        conn.commit()


def upsert_sources(sources: list[dict[str, Any]], db_path: Path | None = None) -> None:
    """Replace or insert source registry entries."""
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM source_registry")
        conn.executemany(
            """
            INSERT INTO source_registry (
                source_id, name, short_name, source_type,
                authority_level, url, helpline, description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    s["source_id"],
                    s["name"],
                    s["short_name"],
                    s["source_type"],
                    s["authority_level"],
                    s["url"],
                    s.get("helpline"),
                    s["description"],
                )
                for s in sources
            ],
        )
        conn.commit()


def upsert_verified_patterns(
    patterns: list[dict[str, Any]],
    indexed_at: str,
    db_path: Path | None = None,
) -> None:
    """Replace or insert verified scam patterns aligned with pattern_vectors.npy indices."""
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM verified_patterns")
        conn.executemany(
            """
            INSERT INTO verified_patterns (
                id, vector_index, title, category, reference_passage,
                source_id, source_name, publication_date, source_url,
                key_indicators_json, safety_steps_json, indexed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    p["id"],
                    idx,
                    p["title"],
                    p["category"],
                    p["reference_passage"],
                    p["source_id"],
                    p["source_name"],
                    p["publication_date"],
                    p["source_url"],
                    json.dumps(p["key_indicators"], ensure_ascii=False),
                    json.dumps(p["safety_steps"], ensure_ascii=False),
                    indexed_at,
                )
                for idx, p in enumerate(patterns)
            ],
        )
        conn.commit()
