"""
service/expense_service.py
지출 입력값 검증(Validation) 및 비즈니스 로직을 처리하는 서비스 계층입니다.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from storage.database import (
    delete_expense,
    filter_expenses,
    get_all_expenses,
    get_expense_by_id,
    insert_expense,
    update_expense,
)

# 서비스에서 기본으로 제공하는 지출 카테고리 목록
DEFAULT_CATEGORIES = [
    "식비",
    "카페/간식",
    "교통",
    "쇼핑",
    "문화/여가",
    "주거/통신",
    "의료/건강",
    "기타",
]


def validate_expense(
    date_str: str, category: str, amount: Any
) -> Tuple[bool, Optional[str]]:
    """
    설계서의 1.5 입력값 검증 규칙을 수행합니다:
    1. 날짜는 필수 입력 (YYYY-MM-DD 형식)
    2. 카테고리는 정의된 카테고리 목록 중 하나
    3. 금액은 숫자이며 0보다 큰 정수
    """
    # 1. 날짜 검증
    if not date_str or not str(date_str).strip():
        return False, "날짜를 입력해 주세요."

    try:
        datetime.strptime(str(date_str).strip(), "%Y-%m-%d")
    except ValueError:
        return False, "날짜 형식이 올바르지 않습니다. (YYYY-MM-DD)"

    # 2. 카테고리 검증
    if not category or category not in DEFAULT_CATEGORIES:
        return False, f"올바른 카테고리를 선택해 주세요. (선택 가능: {', '.join(DEFAULT_CATEGORIES)})"

    # 3. 금액 검증 (숫자 확인 및 0 이하 차단)
    try:
        int_amount = int(amount)
    except (ValueError, TypeError):
        return False, "금액은 숫자만 입력할 수 있습니다."

    if int_amount <= 0:
        return False, "금액은 0원보다 커야 합니다."

    return True, None


def add_expense(
    date_str: str, category: str, amount: int, memo: Optional[str] = ""
) -> Tuple[bool, str, Optional[int]]:
    """
    입력값을 검증한 뒤 지출 내역을 등록합니다.
    (성공 여부, 안내 메시지, 생성된 expense_id)
    """
    is_valid, error_msg = validate_expense(date_str, category, amount)
    if not is_valid:
        return False, error_msg or "입력값이 올바르지 않습니다.", None

    expense_id = insert_expense(
        date=str(date_str).strip(),
        category=category,
        amount=int(amount),
        memo=memo.strip() if memo else "",
    )
    return True, "지출 내역이 성공적으로 등록되었습니다.", expense_id


def list_expenses() -> List[Dict[str, Any]]:
    """
    전체 지출 내역을 최신순으로 가져옵니다.
    """
    return get_all_expenses()


def get_expense(expense_id: int) -> Optional[Dict[str, Any]]:
    """
    지출 단건을 조회합니다.
    """
    return get_expense_by_id(expense_id)


def modify_expense(
    expense_id: int, date_str: str, category: str, amount: int, memo: Optional[str] = ""
) -> Tuple[bool, str]:
    """
    지출 내역을 수정합니다.
    """
    # 기존 항목 존재 확인
    existing = get_expense_by_id(expense_id)
    if not existing:
        return False, "수정할 지출 내역을 찾을 수 없습니다."

    is_valid, error_msg = validate_expense(date_str, category, amount)
    if not is_valid:
        return False, error_msg or "입력값이 올바르지 않습니다."

    success = update_expense(
        expense_id=expense_id,
        date=str(date_str).strip(),
        category=category,
        amount=int(amount),
        memo=memo.strip() if memo else "",
    )
    if success:
        return True, "지출 내역이 수정되었습니다."
    return False, "지출 내역 수정에 실패했습니다."


def remove_expense(expense_id: int) -> Tuple[bool, str]:
    """
    지출 내역을 삭제합니다.
    """
    existing = get_expense_by_id(expense_id)
    if not existing:
        return False, "삭제할 지출 내역을 찾을 수 없습니다."

    success = delete_expense(expense_id)
    if success:
        return True, "지출 내역이 삭제되었습니다."
    return False, "지출 내역 삭제에 실패했습니다."


def search_expenses(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    조건에 맞는 지출 내역을 검색합니다.
    """
    return filter_expenses(start_date=start_date, end_date=end_date, category=category)
