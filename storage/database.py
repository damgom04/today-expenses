"""
storage/database.py
SQLite 데이터베이스 연결 및 테이블 관리, 지출/예산 데이터 저장 함수들을 정의합니다.
"""

from contextlib import contextmanager
import os
import sqlite3
from typing import Any, Dict, Generator, List, Optional

# 기본 데이터베이스 파일 경로 (프로젝트 루트의 today_expenses.db)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "today_expenses.db")


@contextmanager
def get_db(db_path: str = DEFAULT_DB_PATH) -> Generator[sqlite3.Connection, None, None]:
    """
    안전하게 DB 커넥션을 열고, 트랜잭션을 커밋하며, 완료 후 커넥션을 닫는 컨텍스트 매니저입니다.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """
    데이터베이스 초기화 함수:
    지출(Expense) 테이블과 예산(Budget) 테이블이 없으면 생성합니다.
    """
    with get_db(db_path) as conn:
        cursor = conn.cursor()

        # 1. 지출(Expense) 테이블 생성
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Expense (
                expense_id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                amount INTEGER NOT NULL,
                memo TEXT
            )
            """
        )

        # 2. 예산(Budget) 테이블 생성
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Budget (
                budget_id INTEGER PRIMARY KEY AUTOINCREMENT,
                year_month TEXT NOT NULL UNIQUE,
                amount INTEGER NOT NULL
            )
            """
        )


# ==========================================
# 지출(Expense) CRUD 함수
# ==========================================

def insert_expense(
    date: str, category: str, amount: int, memo: Optional[str] = "", db_path: str = DEFAULT_DB_PATH
) -> int:
    """
    새로운 지출 내역을 등록하고 생성된 expense_id를 반환합니다.
    """
    sql = """
        INSERT INTO Expense (date, category, amount, memo)
        VALUES (?, ?, ?, ?)
    """
    with get_db(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (date, category, amount, memo or ""))
        return cursor.lastrowid or 0


def get_all_expenses(db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """
    모든 지출 내역을 날짜 최신순(내림차순)으로 조회합니다.
    """
    sql = """
        SELECT expense_id, date, category, amount, memo
        FROM Expense
        ORDER BY date DESC, expense_id DESC
    """
    with get_db(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_expense_by_id(expense_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """
    고유 번호(expense_id)로 특정 지출 1건을 조회합니다.
    """
    sql = """
        SELECT expense_id, date, category, amount, memo
        FROM Expense
        WHERE expense_id = ?
    """
    with get_db(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (expense_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def update_expense(
    expense_id: int, date: str, category: str, amount: int, memo: Optional[str] = "", db_path: str = DEFAULT_DB_PATH
) -> bool:
    """
    기존 지출 내역을 수정합니다. 수정 성공 시 True를 반환합니다.
    """
    sql = """
        UPDATE Expense
        SET date = ?, category = ?, amount = ?, memo = ?
        WHERE expense_id = ?
    """
    with get_db(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (date, category, amount, memo or "", expense_id))
        return cursor.rowcount > 0


def delete_expense(expense_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    """
    특정 지출 내역을 삭제합니다. 삭제 성공 시 True를 반환합니다.
    """
    sql = "DELETE FROM Expense WHERE expense_id = ?"
    with get_db(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (expense_id,))
        return cursor.rowcount > 0


def filter_expenses(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    db_path: str = DEFAULT_DB_PATH,
) -> List[Dict[str, Any]]:
    """
    시작 날짜, 종료 날짜, 카테고리 조건에 맞춰 지출 내역을 필터링 조회합니다.
    조건이 없는 경우 전체 내역을 반환합니다.
    """
    sql = "SELECT expense_id, date, category, amount, memo FROM Expense WHERE 1=1"
    params: List[Any] = []

    if start_date:
        sql += " AND date >= ?"
        params.append(start_date)

    if end_date:
        sql += " AND date <= ?"
        params.append(end_date)

    if category and category != "전체":
        sql += " AND category = ?"
        params.append(category)

    sql += " ORDER BY date DESC, expense_id DESC"

    with get_db(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


# ==========================================
# 예산(Budget) 관리 함수
# ==========================================

def set_budget(year_month: str, amount: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    """
    특정 월(YYYY-MM)의 예산 금액을 등록하거나 수정합니다.
    """
    sql = """
        INSERT INTO Budget (year_month, amount)
        VALUES (?, ?)
        ON CONFLICT(year_month) DO UPDATE SET amount = excluded.amount
    """
    with get_db(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (year_month, amount))
        return True


def get_budget(year_month: str, db_path: str = DEFAULT_DB_PATH) -> Optional[int]:
    """
    특정 월(YYYY-MM)의 설정된 예산 금액을 조회합니다. 설정되지 않은 경우 None을 반환합니다.
    """
    sql = "SELECT amount FROM Budget WHERE year_month = ?"
    with get_db(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (year_month,))
        row = cursor.fetchone()
        return row["amount"] if row else None
