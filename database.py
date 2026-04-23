import sqlite3
from typing import Optional

from config import DATABASE_PATH


class Database:
    def __init__(self, db_path: str = DATABASE_PATH) -> None:
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                '''
                CREATE TABLE IF NOT EXISTS test_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    score INTEGER NOT NULL,
                    total_questions INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                '''
            )
            conn.commit()

    def save_result(self, user_id: int, score: int, total_questions: int) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                'INSERT INTO test_results (user_id, score, total_questions) VALUES (?, ?, ?)',
                (user_id, score, total_questions),
            )
            conn.commit()

    def get_last_result(self, user_id: int) -> Optional[dict]:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                '''
                SELECT score, total_questions, created_at
                FROM test_results
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT 1
                ''',
                (user_id,),
            )
            row = cur.fetchone()

        if not row:
            return None

        return {
            'score': row[0],
            'total_questions': row[1],
            'created_at': row[2],
        }

    def get_user_stats(self, user_id: int) -> Optional[dict]:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                '''
                SELECT COUNT(*), MAX(score), AVG(score)
                FROM test_results
                WHERE user_id = ?
                ''',
                (user_id,),
            )
            row = cur.fetchone()

        attempts = row[0] if row else 0
        if attempts == 0:
            return None

        return {
            'attempts': attempts,
            'best_score': row[1],
            'avg_score': round(row[2], 2) if row[2] is not None else 0,
        }
