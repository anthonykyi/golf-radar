import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "golf.db"


def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS shots (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp       REAL    NOT NULL,
                speed_kmh       REAL    NOT NULL,
                peak_speed_kmh  REAL    NOT NULL,
                distance_cm     INTEGER NOT NULL,
                angle_deg       REAL    NOT NULL,
                magnitude_db    REAL    NOT NULL
            )
        """)
        conn.commit()
    print("Database ready")


def save_shot(shot):
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO shots
                (timestamp, speed_kmh, peak_speed_kmh, distance_cm, angle_deg, magnitude_db)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                time.time(),
                shot["speed_kmh"],
                shot["peak_speed_kmh"],
                shot["distance_cm"],
                shot["angle_deg"],
                shot["magnitude_db"],
            ),
        )
        conn.commit()
        return cur.lastrowid


def get_shots(limit=100, offset=0):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM shots ORDER BY timestamp DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        return [dict(r) for r in rows]


def get_shot(shot_id):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM shots WHERE id = ?", (shot_id,)
        ).fetchone()
        return dict(row) if row else None


def delete_shot(shot_id):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM shots WHERE id = ?", (shot_id,))
        conn.commit()
        return cur.rowcount > 0


def get_stats():
    with get_conn() as conn:
        row = conn.execute("""
            SELECT
                COUNT(*)                      AS total_shots,
                ROUND(AVG(peak_speed_kmh), 2) AS avg_speed_kmh,
                ROUND(MAX(peak_speed_kmh), 2) AS max_speed_kmh,
                ROUND(MIN(peak_speed_kmh), 2) AS min_speed_kmh
            FROM shots
        """).fetchone()
        return dict(row)
