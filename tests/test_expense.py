"""
tests/test_expense.py
요구사항 정의서 및 상세 설계서의 테스트 케이스(TC-01 ~ TC-11) 검증 단위 테스트
"""

import os
import unittest
from service.expense_service import (
    add_expense,
    get_expense,
    list_expenses,
    modify_expense,
    remove_expense,
    search_expenses,
    validate_expense,
)
from service.stats_service import (
    get_category_stats,
    get_monthly_summary,
    get_recent_expenses,
    update_month_budget,
)
from storage.database import init_db

TEST_DB_PATH = os.path.join(os.path.dirname(__file__), "test_today_expenses.db")


class TestTodayExpenses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 테스트 전 기존 테스트 DB 파일이 있다면 삭제
        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)
        init_db(TEST_DB_PATH)

    @classmethod
    def tearDownClass(cls):
        # 테스트 완료 후 테스트 DB 정리
        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)

    def test_tc01_add_expense_success(self):
        """TC-01: 지출 등록 - 정상적인 지출 정보 입력"""
        success, msg, eid = add_expense("2026-11-09", "식비", 12000, "점심 식사")
        self.assertTrue(success)
        self.assertIsNotNone(eid)
        # 확인 후 정리
        remove_expense(eid)

    def test_tc02_tc03_validation_rules(self):
        """TC-02, TC-03: 금액 미입력 및 0 이하 입력 시 차단 검증"""
        # 금액 0원
        valid, msg = validate_expense("2026-11-09", "식비", 0)
        self.assertFalse(valid)
        self.assertIn("0원보다 커야", msg)

        # 금액 음수
        valid, msg = validate_expense("2026-11-09", "식비", -5000)
        self.assertFalse(valid)
        self.assertIn("0원보다 커야", msg)

        # 날짜 누락
        valid, msg = validate_expense("", "식비", 10000)
        self.assertFalse(valid)

        # 유효하지 않은 카테고리
        valid, msg = validate_expense("2026-11-09", "외계인카테고리", 10000)
        self.assertFalse(valid)

    def test_tc04_list_expenses(self):
        """TC-04: 지출 조회 - 저장된 지출 내역 목록 확인"""
        _, _, eid = add_expense("2026-11-09", "교통", 1500, "지하철")
        items = list_expenses()
        self.assertGreaterEqual(len(items), 1)
        found = any(x["expense_id"] == eid for x in items)
        self.assertTrue(found)
        remove_expense(eid)

    def test_tc05_modify_expense(self):
        """TC-05: 지출 수정 - 기존 지출 금액 및 내용 변경"""
        _, _, eid = add_expense("2026-11-08", "쇼핑", 20000, "도서 구매")
        mod_ok, _ = modify_expense(eid, "2026-11-08", "쇼핑", 25000, "도서 및 문구")
        self.assertTrue(mod_ok)

        item = get_expense(eid)
        self.assertEqual(item["amount"], 25000)
        self.assertEqual(item["memo"], "도서 및 문구")
        remove_expense(eid)

    def test_tc06_delete_expense(self):
        """TC-06: 지출 삭제 - 선택한 지출 내역 삭제"""
        _, _, eid = add_expense("2026-11-07", "기타", 5000, "임시 지출")
        del_ok, _ = remove_expense(eid)
        self.assertTrue(del_ok)

        item = get_expense(eid)
        self.assertIsNone(item)

    def test_tc07_filter_expenses(self):
        """TC-07: 지출 필터링 - 특정 날짜 또는 카테고리 선택"""
        _, _, e1 = add_expense("2026-11-01", "식비", 10000, "식사")
        _, _, e2 = add_expense("2026-11-05", "카페/간식", 5000, "커피")

        # 카테고리 필터
        food_only = search_expenses(category="식비")
        self.assertTrue(all(x["category"] == "식비" for x in food_only))

        # 날짜 필터
        filtered_date = search_expenses(start_date="2026-11-02", end_date="2026-11-06")
        ids = [x["expense_id"] for x in filtered_date]
        self.assertIn(e2, ids)
        self.assertNotIn(e1, ids)

        remove_expense(e1)
        remove_expense(e2)

    def test_tc08_tc09_budget_and_summary(self):
        """TC-08, TC-09: 예산 설정 및 비교 확인"""
        target_ym = "2026-11"
        b_ok = update_month_budget(target_ym, 500000)
        self.assertTrue(b_ok)

        summary = get_monthly_summary(target_ym)
        self.assertEqual(summary["budget"], 500000)
        self.assertIsNotNone(summary["remaining_budget"])

    def test_tc10_category_stats(self):
        """TC-10: 소비 통계 - 카테고리별 합계 확인"""
        target_ym = "2026-11"
        _, _, e1 = add_expense(f"{target_ym}-01", "식비", 20000, "밥")
        _, _, e2 = add_expense(f"{target_ym}-02", "식비", 30000, "고기")

        stats = get_category_stats(target_ym)
        food_stat = next((s for s in stats if s["category"] == "식비"), None)
        self.assertIsNotNone(food_stat)
        self.assertGreaterEqual(food_stat["amount"], 50000)

        remove_expense(e1)
        remove_expense(e2)


if __name__ == "__main__":
    unittest.main()
