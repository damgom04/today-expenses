"""
service/stats_service.py
대시보드 및 지출 분석(통계, 예산 비교, 월별/카테고리별 집계)을 처리하는 서비스 계층입니다.
"""

from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from storage.database import (
    get_all_expenses,
    get_budget,
    set_budget,
)


def get_monthly_summary(year_month: str) -> Dict[str, Any]:
    """
    특정 월(YYYY-MM)의 총지출, 설정 예산, 예산 대비 사용 금액 및 사용률을 계산합니다.
    """
    all_expenses = get_all_expenses()
    monthly_expenses = [
        item for item in all_expenses if item["date"].startswith(year_month)
    ]

    total_expense = sum(item["amount"] for item in monthly_expenses)
    budget = get_budget(year_month)

    usage_rate = 0.0
    remaining_budget = None

    if budget and budget > 0:
        usage_rate = round((total_expense / budget) * 100, 1)
        remaining_budget = budget - total_expense

    return {
        "year_month": year_month,
        "total_expense": total_expense,
        "budget": budget,
        "remaining_budget": remaining_budget,
        "usage_rate": usage_rate,
        "expense_count": len(monthly_expenses),
    }


def get_recent_expenses(limit: int = 5) -> List[Dict[str, Any]]:
    """
    가장 최근에 등록된 지출 내역 N건을 가져옵니다.
    """
    all_expenses = get_all_expenses()
    return all_expenses[:limit]


def get_category_stats(year_month: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    선택한 월(또는 전체)의 카테고리별 지출 합계와 비중(%)을 계산하여 금액 높은 순으로 정렬합니다.
    """
    all_expenses = get_all_expenses()
    if year_month:
        expenses = [item for item in all_expenses if item["date"].startswith(year_month)]
    else:
        expenses = all_expenses

    total_amount = sum(item["amount"] for item in expenses)
    cat_totals = defaultdict(int)

    for item in expenses:
        cat_totals[item["category"]] += item["amount"]

    stats = []
    for category, amount in cat_totals.items():
        percentage = round((amount / total_amount * 100), 1) if total_amount > 0 else 0.0
        stats.append(
            {
                "category": category,
                "amount": amount,
                "percentage": percentage,
            }
        )

    # 금액 내림차순 정렬
    stats.sort(key=lambda x: x["amount"], reverse=True)
    return stats


def get_monthly_trend() -> List[Dict[str, Any]]:
    """
    전체 지출 데이터를 바탕으로 월별(YYYY-MM) 지출 합계 추이를 계산합니다.
    날짜 오름차순(과거 -> 최근)으로 정렬하여 반환합니다.
    """
    all_expenses = get_all_expenses()
    monthly_totals = defaultdict(int)

    for item in all_expenses:
        # date: YYYY-MM-DD
        ym = item["date"][:7]
        monthly_totals[ym] += item["amount"]

    trend = [
        {"year_month": ym, "total_amount": amt}
        for ym, amt in sorted(monthly_totals.items())
    ]
    return trend


def update_month_budget(year_month: str, amount: int) -> bool:
    """
    월별 예산 금액을 설정하거나 변경합니다.
    """
    if amount < 0:
        return False
    return set_budget(year_month, amount)
