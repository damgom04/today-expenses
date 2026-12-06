"""
main.py
오늘의 지출 (Today's Expenses)
- 기준 월 / 분석 대상 월 선택: 일(Day) 표시 없이 [연도]와 [월]만 직관적으로 선택하도록 변경
- 사이드바 메뉴: 큼직한 둥근 사각형 카드 버튼 메뉴 (마우스 호버 & 클릭 고정)
- 사이드바 접기(<<) 및 펴기(>>) 버튼 일치화 (좌상단 14px 고정)
- 상단 Deploy 버튼 완전 제거
- 테마 컬러 드롭다운 셀렉트박스
- 대시보드 남은 예산 코드 노출 버그 해결
- 하얀 박스 안에 카드 제목과 차트/테이블 완벽 포함
- 그래프 수치 정수 포맷, 36px 굵기 고정, 좌측 정렬
"""

from datetime import date, datetime
import json
import altair as alt
import pandas as pd
import streamlit as st
from streamlit_local_storage import LocalStorage

from service.expense_service import (
    DEFAULT_CATEGORIES,
    add_expense,
    get_expense,
    list_expenses,
    modify_expense,
    remove_expense,
    search_expenses,
)
from service.stats_service import (
    get_category_stats,
    get_monthly_summary,
    get_monthly_trend,
    get_recent_expenses,
    update_month_budget,
)
from storage.database import LS_DATA_KEY, init_db

# -------------------------------------------------------------
# 1. 페이지 기본 설정 및 DB / 브라우저 localStorage 초기화
# -------------------------------------------------------------
st.set_page_config(
    page_title="오늘의 지출 ✨",
    page_icon="🌸",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()


def init_local_storage() -> None:
    """브라우저 localStorage와 세션 저장소를 초기화/동기화합니다."""
    if not st.runtime.exists():
        # 테스트(AppTest) 등 브라우저 런타임이 없는 환경에서는 세션 인메모리 저장소만 사용
        if "_local_storage_data" not in st.session_state:
            st.session_state["_local_storage_data"] = {
                "expenses": [],
                "budgets": {},
                "next_id": 1,
            }
        return

    local_storage = LocalStorage(key="today_expenses_ls")
    st.session_state["_local_storage_client"] = local_storage

    if "_local_storage_data" not in st.session_state:
        raw = local_storage.getItem(LS_DATA_KEY)
        data = None
        if isinstance(raw, str) and raw.strip():
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                data = None
        elif isinstance(raw, dict):
            data = raw

        if not isinstance(data, dict):
            data = {"expenses": [], "budgets": {}, "next_id": 1}
        else:
            data.setdefault("expenses", [])
            data.setdefault("budgets", {})
            data.setdefault("next_id", 1)

        st.session_state["_local_storage_data"] = data


init_local_storage()

# -------------------------------------------------------------
# 2. 테마 정의 및 세션 상태 초기화
# -------------------------------------------------------------
THEMES = {
    "라벤더": {
        "primary": "#8B75C5",
        "primary_dark": "#745EAF",
        "bg": "#F7F5FC",
        "light_bg": "#EFEAFC",
        "badge_bg": "#EDE8F8",
        "sidebar_bg": "#F3F0FA",
        "accent": "#9F8CD4",
        "icon": "💜",
    },
    "민트": {
        "primary": "#78A98A",
        "primary_dark": "#639474",
        "bg": "#F3F8F5",
        "light_bg": "#E5F2EA",
        "badge_bg": "#E3F0E8",
        "sidebar_bg": "#ECF5EF",
        "accent": "#8EBB9E",
        "icon": "🌿",
    },
    "피치": {
        "primary": "#E99C7D",
        "primary_dark": "#D58463",
        "bg": "#FDF6F3",
        "light_bg": "#FDEAE2",
        "badge_bg": "#FBE6DE",
        "sidebar_bg": "#FAF0EB",
        "accent": "#F0B096",
        "icon": "🍑",
    },
    "스카이블루": {
        "primary": "#7DA9D4",
        "primary_dark": "#6493C1",
        "bg": "#F4F7FC",
        "light_bg": "#E6EFF9",
        "badge_bg": "#E4EEF8",
        "sidebar_bg": "#ECF2FA",
        "accent": "#95BCDF",
        "icon": "☁️",
    },
    "버터 옐로우": {
        "primary": "#D8B85F",
        "primary_dark": "#C29F43",
        "bg": "#FDFBF2",
        "light_bg": "#FAF4DD",
        "badge_bg": "#FAF2DA",
        "sidebar_bg": "#FAF6E8",
        "accent": "#E4C779",
        "icon": "🧀",
    },
}

if "theme" not in st.session_state:
    st.session_state["theme"] = "라벤더"

if "current_page" not in st.session_state:
    st.session_state["current_page"] = "대시보드"

current_theme_name = st.session_state["theme"]
theme = THEMES.get(current_theme_name, THEMES["라벤더"])

# -------------------------------------------------------------
# 3. 전역 CSS 스타일링 주입
# -------------------------------------------------------------
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Pretendard:wght@400;500;600;700;800&display=swap');

    :root {{
        --theme-primary: {theme['primary']};
        --theme-dark: {theme['primary_dark']};
        --theme-bg: {theme['bg']};
        --theme-light: {theme['light_bg']};
        --theme-badge: {theme['badge_bg']};
        --theme-sidebar: {theme['sidebar_bg']};
        --theme-accent: {theme['accent']};
    }}

    /* 1) 상단 투명 헤더 & Deploy 버튼, Streamlit 마크/계정 배지 등 불필요 요소 제거 */
    header[data-testid="stHeader"] {{
        background: transparent !important;
        border: none !important;
    }}
    .stAppDeployButton,
    [data-testid="stAppDeployButton"],
    .stDeployButton,
    [data-testid="stDeployButton"],
    div[data-testid="stToolbarActions"],
    div[data-testid="stStatusWidget"],
    div[data-testid="stDecoration"],
    [data-testid="stMainMenu"],
    [data-testid="manage-app-button"],
    [data-testid="stFooter"],
    [class*="viewerBadge"],
    [class*="_profileContainer"],
    [class*="_profilePreview"],
    [class*="profilePreview"],
    a[href*="streamlit.io/cloud"],
    a[href*="share.streamlit.io"],
    #GithubIcon,
    #MainMenu,
    footer {{
        display: none !important;
        visibility: hidden !important;
        opacity: 0 !important;
        pointer-events: none !important;
    }}

    /* ★ 사이드바 접기 전(<<)과 접은 후(>>) 버튼의 규격 및 위치 일치화 */
    [data-testid="stExpandSidebarButton"],
    button[data-testid="stExpandSidebarButton"],
    [data-testid="stSidebarCollapseButton"] button {{
        display: flex !important;
        visibility: visible !important;
        opacity: 1 !important;
        width: 40px !important;
        height: 40px !important;
        min-width: 40px !important;
        min-height: 40px !important;
        border-radius: 12px !important;
        background-color: #FFFFFF !important;
        border: 2px solid var(--theme-primary) !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08) !important;
        cursor: pointer !important;
        justify-content: center !important;
        align-items: center !important;
        padding: 0 !important;
        transition: all 0.2s ease-in-out !important;
    }}

    /* 아이콘 색상 및 크기 통일 */
    [data-testid="stExpandSidebarButton"] svg,
    button[data-testid="stExpandSidebarButton"] svg,
    [data-testid="stSidebarCollapseButton"] svg {{
        fill: var(--theme-primary) !important;
        stroke: var(--theme-primary) !important;
        color: var(--theme-primary) !important;
        width: 22px !important;
        height: 22px !important;
    }}

    /* 호버 효과 통일 */
    [data-testid="stExpandSidebarButton"]:hover,
    button[data-testid="stExpandSidebarButton"]:hover,
    [data-testid="stSidebarCollapseButton"] button:hover {{
        background-color: var(--theme-light) !important;
        transform: scale(1.06) !important;
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.12) !important;
    }}

    /* 펴기 버튼(>>) 위치: 화면 좌상단 (top: 14px, left: 14px) 고정 */
    [data-testid="stExpandSidebarButton"] {{
        position: fixed !important;
        top: 14px !important;
        left: 14px !important;
        z-index: 999999 !important;
        margin: 0 !important;
    }}

    /* 접기 버튼(<<) 위치: 사이드바 내부 좌상단 (top: 14px, left: 14px) 일치화 */
    [data-testid="stSidebarHeader"] {{
        padding: 14px !important;
        min-height: 52px !important;
        display: flex !important;
        justify-content: flex-start !important;
        align-items: center !important;
    }}
    [data-testid="stSidebarCollapseButton"] {{
        position: absolute !important;
        top: 14px !important;
        left: 14px !important;
        margin: 0 !important;
    }}

    /* 2) 메인 화면 전체 배경 - 테마별 색상 적용 */
    .stApp {{
        background-color: var(--theme-bg) !important;
        font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
        color: #2D3748;
    }}
    .main .block-container {{
        padding-top: 1.2rem;
        padding-bottom: 3.5rem;
        max-width: 1200px;
    }}

    /* 3) 사이드바 배경 및 헤더 */
    section[data-testid="stSidebar"] {{
        background-color: var(--theme-sidebar) !important;
        border-right: 1.5px solid rgba(0, 0, 0, 0.05);
        padding-top: 0.5rem;
    }}
    .sidebar-header {{
        margin-top: 36px;
        padding: 6px 10px 24px 10px;
        text-align: center;
    }}
    .sidebar-logo {{
        font-size: 2.4rem;
        margin-bottom: 4px;
        display: inline-block;
    }}
    .sidebar-title {{
        font-size: 1.5rem;
        font-weight: 800;
        color: #2D3748;
        letter-spacing: -0.5px;
    }}
    .sidebar-sub {{
        font-size: 0.9rem;
        color: #718096;
        margin-top: 2px;
        font-weight: 500;
    }}

    /* 4) 사이드바 전용 네모난 카드 버튼 메뉴 스타일링 */
    section[data-testid="stSidebar"] .stButton > button {{
        width: 100% !important;
        min-height: 58px !important;
        border-radius: 16px !important;
        font-size: 1.22rem !important;
        margin-bottom: 10px !important;
        display: flex !important;
        justify-content: flex-start !important;
        align-items: center !important;
        padding: 14px 22px !important;
        letter-spacing: -0.3px !important;
        transition: all 0.22s ease-in-out !important;
    }}

    /* 선택/활성화된 메뉴 버튼: 네모나게 테마색으로 꽉 채워지고 고정 */
    section[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
        background-color: var(--theme-primary) !important;
        color: #FFFFFF !important;
        border: 2px solid var(--theme-primary) !important;
        box-shadow: 0 8px 22px rgba(0, 0, 0, 0.12) !important;
        font-weight: 800 !important;
        transform: translateX(4px) !important;
    }}
    section[data-testid="stSidebar"] .stButton > button[kind="primary"] * {{
        color: #FFFFFF !important;
        font-weight: 800 !important;
    }}

    /* 선택되지 않은 메뉴 버튼: 순백색 배경 */
    section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {{
        background-color: #FFFFFF !important;
        color: #4A5568 !important;
        border: 1.5px solid rgba(0, 0, 0, 0.08) !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.02) !important;
        font-weight: 700 !important;
    }}
    section[data-testid="stSidebar"] .stButton > button[kind="secondary"] * {{
        color: #4A5568 !important;
        font-weight: 700 !important;
    }}

    /* 마우스 올렸을 때(hover): 테마색으로 부드럽게 변했다가 마우스 내리면 빠짐 */
    section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {{
        background-color: var(--theme-light) !important;
        color: var(--theme-primary) !important;
        border-color: var(--theme-primary) !important;
        transform: translateX(4px) !important;
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.06) !important;
    }}
    section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover * {{
        color: var(--theme-primary) !important;
    }}

    /* 5) 상단 환영 배너 */
    .top-banner {{
        background: #FFFFFF;
        border-radius: 20px;
        padding: 20px 28px;
        border: 1px solid rgba(0, 0, 0, 0.04);
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.02);
    }}
    .top-banner-title {{
        font-size: 1.45rem;
        font-weight: 800;
        color: #2D3748;
        letter-spacing: -0.3px;
    }}
    .top-banner-sub {{
        font-size: 0.95rem;
        color: #718096;
        margin-top: 4px;
    }}

    /* 6) 유저 입력창, 선택창 크기 */
    .stTextInput input, .stNumberInput input, .stDateInput input, .stSelectbox [data-baseweb="select"] {{
        border-radius: 16px !important;
        border: 2px solid #E2E8F0 !important;
        padding: 12px 18px !important;
        font-size: 1.15rem !important;
        min-height: 52px !important;
        background-color: #FFFFFF !important;
    }}
    .stTextInput input:focus, .stNumberInput input:focus, .stDateInput input:focus {{
        border-color: var(--theme-primary) !important;
        box-shadow: 0 0 0 3px var(--theme-badge) !important;
    }}
    .stTextInput label, .stNumberInput label, .stDateInput label, .stSelectbox label {{
        font-size: 1.05rem !important;
        font-weight: 700 !important;
        color: #2D3748 !important;
        margin-bottom: 6px !important;
    }}

    /* 7) 메인 화면 버튼 스타일링 */
    div.main .stButton > button {{
        background-color: var(--theme-primary) !important;
        color: #FFFFFF !important;
        border-radius: 16px !important;
        min-height: 50px !important;
        padding: 10px 24px !important;
        font-size: 1.1rem !important;
        font-weight: 800 !important;
        border: none !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08) !important;
        transition: all 0.2s ease-in-out !important;
    }}
    div.main .stButton > button:hover {{
        background-color: var(--theme-dark) !important;
        transform: translateY(-2px);
    }}

    /* 8) 둥근 흰색 카드 컨테이너 (st.container border=True 대응) */
    div[data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: #FFFFFF !important;
        border-radius: 22px !important;
        padding: 24px 26px !important;
        margin-bottom: 20px !important;
        border: 1px solid rgba(0, 0, 0, 0.05) !important;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.03) !important;
    }}
    .card-title-cute {{
        font-size: 1.3rem;
        font-weight: 800;
        color: #2D3748;
        margin-bottom: 18px;
        display: flex;
        align-items: center;
        gap: 8px;
    }}

    /* 9) 큼직한 핵심 메트릭 카드 */
    .big-metric-card {{
        background: #FFFFFF;
        border-radius: 22px;
        padding: 28px 30px;
        border: 1px solid rgba(0, 0, 0, 0.05);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.03);
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }}
    .big-metric-header {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 12px;
    }}
    .big-metric-label {{
        font-size: 1.15rem;
        font-weight: 700;
        color: #718096;
    }}
    .big-metric-badge {{
        background-color: var(--theme-badge);
        color: var(--theme-primary);
        font-size: 0.9rem;
        font-weight: 800;
        padding: 5px 14px;
        border-radius: 20px;
    }}
    .big-metric-value {{
        font-size: 2.5rem;
        font-weight: 800;
        color: #1A202C;
        letter-spacing: -0.5px;
        margin: 8px 0 14px 0;
    }}
    .big-metric-sub {{
        font-size: 1rem;
        color: #718096;
        font-weight: 600;
    }}

    /* 프로그레스 바 */
    .progress-bar-bg {{
        background-color: #EDF2F7;
        border-radius: 10px;
        height: 12px;
        width: 100%;
        overflow: hidden;
        margin: 12px 0 8px 0;
    }}
    .progress-bar-fill {{
        background: linear-gradient(90deg, var(--theme-accent) 0%, var(--theme-primary) 100%);
        height: 100%;
        border-radius: 10px;
    }}

    /* 10) 탭 스타일링 */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 10px;
        background-color: transparent;
        padding: 2px;
        margin-bottom: 20px;
    }}
    .stTabs [data-baseweb="tab"] {{
        background-color: #FFFFFF;
        border-radius: 16px !important;
        padding: 12px 24px !important;
        font-weight: 700 !important;
        font-size: 1.05rem !important;
        color: #718096 !important;
        border: 1.5px solid #E2E8F0 !important;
    }}
    .stTabs [aria-selected="true"] {{
        background-color: var(--theme-primary) !important;
        color: #FFFFFF !important;
        border-color: var(--theme-primary) !important;
    }}

    /* 요약 배너 */
    .cute-summary-banner {{
        background: linear-gradient(135deg, var(--theme-light) 0%, #FFFFFF 100%);
        border-radius: 18px;
        padding: 18px 24px;
        border: 1.5px solid var(--theme-badge);
        margin-bottom: 20px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}
    .cute-summary-title {{
        font-size: 1.1rem;
        font-weight: 700;
        color: #4A5568;
    }}
    .cute-summary-val {{
        font-size: 1.85rem;
        font-weight: 800;
        color: var(--theme-primary);
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# -------------------------------------------------------------
# 4. 공통 상단 헤더: 깔끔한 드롭다운 테마 선택기
# -------------------------------------------------------------
def render_top_header(page_title: str, page_subtitle: str):
    col_text, col_theme = st.columns([3.8, 1.2])

    with col_text:
        st.markdown(
            f"""
            <div class="top-banner">
                <div class="top-banner-title">{page_title}</div>
                <div class="top-banner-sub">{page_subtitle}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_theme:
        theme_names = list(THEMES.keys())
        theme_labels = [f"{THEMES[t]['icon']} {t}" for t in theme_names]
        curr_idx = theme_names.index(current_theme_name) if current_theme_name in theme_names else 0

        selected_label = st.selectbox(
            "🎨 테마 컬러",
            options=theme_labels,
            index=curr_idx,
            key="theme_selectbox_dropdown",
        )
        selected_theme = theme_names[theme_labels.index(selected_label)]
        if selected_theme != current_theme_name:
            st.session_state["theme"] = selected_theme
            st.rerun()

    st.write("")


# -------------------------------------------------------------
# 5. Altair 고정형 차트 렌더러 (지수 표기 제거, 막대 너비 고정, 좌측 정렬)
# -------------------------------------------------------------
def render_fixed_bar_chart(df: pd.DataFrame, x_col: str, y_col: str, color_hex: str):
    chart = (
        alt.Chart(df)
        .mark_bar(size=36, cornerRadiusTopLeft=8, cornerRadiusTopRight=8, color=color_hex)
        .encode(
            x=alt.X(
                f"{x_col}:N",
                sort=None,
                title=None,
                scale=alt.Scale(paddingInner=0.4, paddingOuter=0.2),
                axis=alt.Axis(
                    labelFontSize=13,
                    labelFontWeight="bold",
                    labelAngle=0,
                    labelColor="#4A5568",
                ),
            ),
            y=alt.Y(
                f"{y_col}:Q",
                title=None,
                axis=alt.Axis(
                    format=",.0f",
                    labelFontSize=12,
                    labelColor="#718096",
                    gridColor="#EDF2F7",
                ),
            ),
            tooltip=[
                alt.Tooltip(f"{x_col}:N", title="카테고리"),
                alt.Tooltip(f"{y_col}:Q", title="지출 금액(원)", format=","),
            ],
        )
        .properties(height=320)
    )
    st.altair_chart(chart, use_container_width=True)


def render_fixed_line_chart(df: pd.DataFrame, x_col: str, y_col: str, color_hex: str):
    base = alt.Chart(df).encode(
        x=alt.X(
            f"{x_col}:N",
            sort=None,
            title=None,
            axis=alt.Axis(
                labelFontSize=13,
                labelFontWeight="bold",
                labelAngle=0,
                labelColor="#4A5568",
            ),
        ),
        y=alt.Y(
            f"{y_col}:Q",
            title=None,
            axis=alt.Axis(
                format=",.0f",
                labelFontSize=12,
                labelColor="#718096",
                gridColor="#EDF2F7",
            ),
        ),
        tooltip=[
            alt.Tooltip(f"{x_col}:N", title="연월"),
            alt.Tooltip(f"{y_col}:Q", title="총 지출(원)", format=","),
        ],
    )
    line = base.mark_line(color=color_hex, strokeWidth=4)
    points = base.mark_circle(color=color_hex, size=80)
    chart = (line + points).properties(height=280)
    st.altair_chart(chart, use_container_width=True)


def get_year_options(current_year: int) -> list[int]:
    """조회 및 분석에 사용할 충분한 연도 목록을 반환합니다."""
    start_year = min(2000, current_year - 20)
    end_year = current_year + 15
    return list(range(start_year, end_year + 1))


def render_year_month_selector(year_label: str, key_prefix: str) -> str:
    """일(Day) 없이 [연도]와 [월]만 직관적으로 선택하고 YYYY-MM 문자열을 반환합니다."""
    current_year = date.today().year
    current_month = date.today().month
    year_options = get_year_options(current_year)

    col_y, col_m, _ = st.columns([1.3, 1.3, 3.4])
    with col_y:
        selected_year = st.selectbox(
            year_label,
            options=year_options,
            index=year_options.index(current_year),
            format_func=lambda y: f"{y}년",
            key=f"{key_prefix}_year_select",
        )
    with col_m:
        month_options = list(range(1, 13))
        selected_month = st.selectbox(
            "월",
            options=month_options,
            index=current_month - 1,
            format_func=lambda m: f"{m:02d}월",
            key=f"{key_prefix}_month_select",
        )

    return f"{selected_year}-{selected_month:02d}"


def _sync_filter_dates(changed: str) -> None:
    """시작 날짜가 종료 날짜보다 뒤로 설정되지 않도록 보정합니다."""
    start_val = st.session_state.get("filter_start_date")
    end_val = st.session_state.get("filter_end_date")
    if start_val is None or end_val is None:
        return
    if start_val > end_val:
        if changed == "start":
            st.session_state["filter_start_date"] = end_val
            st.session_state["filter_date_warning"] = (
                "시작 날짜는 종료 날짜보다 뒤로 설정할 수 없어 종료 날짜로 조정되었습니다."
            )
        else:
            st.session_state["filter_end_date"] = start_val
            st.session_state["filter_date_warning"] = (
                "종료 날짜는 시작 날짜보다 앞으로 설정할 수 없어 시작 날짜로 조정되었습니다."
            )


# -------------------------------------------------------------
# 화면 1: 대시보드
# -------------------------------------------------------------
def render_dashboard_page():
    render_top_header(
        page_title="안녕하세요! 오늘도 기분 좋은 하루 보내세요 🌸",
        page_subtitle="오늘의 지출 현황과 예산을 확인하고 슬기로운 소비 습관을 만들어가요.",
    )

    # 1. 기준 월 선택: 일(Day) 없이 [연도]와 [월]만 직관적으로 선택
    target_ym = render_year_month_selector("📅 조회 연도", "dashboard")

    summary = get_monthly_summary(target_ym)

    # 2. 큼직한 핵심 카드 2개: [이번 달 총지출], [남은 예산]
    col_card1, col_card2 = st.columns(2)

    with col_card1:
        st.markdown(
            f'<div class="big-metric-card">'
            f'<div>'
            f'<div class="big-metric-header">'
            f'<span class="big-metric-label">💳 이번 달 총지출</span>'
            f'<span class="big-metric-badge">{target_ym} 기준</span>'
            f'</div>'
            f'<div class="big-metric-value">{summary["total_expense"]:,} 원</div>'
            f'</div>'
            f'<div class="big-metric-sub">총 <strong>{summary["expense_count"]}건</strong>의 지출이 안전하게 기록되었어요.</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with col_card2:
        budget_val = summary["budget"]
        if budget_val is not None and budget_val > 0:
            remaining = summary["remaining_budget"]
            usage_rate = summary["usage_rate"]
            fill_pct = min(usage_rate, 100.0)

            if usage_rate > 100:
                badge_text = "⚠️ 예산 초과"
                sub_status = f'<span style="color:#E53E3E; font-weight:800;">목표 예산보다 {abs(remaining):,}원 더 사용했어요!</span>'
            elif usage_rate >= 80:
                badge_text = "⚡ 예산 주의 (80% 이상)"
                sub_status = f'남은 예산은 <strong>{remaining:,}원</strong> ({100-usage_rate:.1f}%) 남았어요.'
            else:
                badge_text = "🌱 안정적인 소비 중"
                sub_status = f'남은 예산은 <strong>{remaining:,}원</strong> ({100-usage_rate:.1f}%) 남았어요.'

            progress_html = f'<div class="progress-bar-bg"><div class="progress-bar-fill" style="width: {fill_pct}%;"></div></div>'
            val_text = f"{remaining:,} 원"
        else:
            badge_text = "💡 예산 미설정"
            progress_html = '<div class="progress-bar-bg"><div class="progress-bar-fill" style="width: 0%;"></div></div>'
            val_text = "설정 필요"
            sub_status = "아래에서 이번 달 목표 예산을 등록해 보세요!"

        st.markdown(
            f'<div class="big-metric-card">'
            f'<div>'
            f'<div class="big-metric-header">'
            f'<span class="big-metric-label">🎯 남은 예산</span>'
            f'<span class="big-metric-badge">{badge_text}</span>'
            f'</div>'
            f'<div class="big-metric-value">{val_text}</div>'
            f'{progress_html}'
            f'</div>'
            f'<div class="big-metric-sub">{sub_status}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.write("")

    # 월별 예산 간편 등록/수정 아코디언
    with st.expander(f"⚙️ {target_ym} 목표 예산 간편 등록 및 수정"):
        curr_b = summary["budget"] if summary["budget"] is not None else 0
        with st.form("set_budget_form_cute"):
            col_b1, col_b2 = st.columns([3, 1])
            with col_b1:
                new_budget = st.number_input(
                    "목표 예산 금액 (원)", min_value=0, step=50000, value=curr_b
                )
            with col_b2:
                st.write("")
                st.write("")
                b_submitted = st.form_submit_button("예산 저장 ✨", use_container_width=True)

            if b_submitted:
                update_month_budget(target_ym, new_budget)
                st.success(f"🎉 {target_ym} 목표 예산이 {new_budget:,}원으로 설정되었습니다!")
                st.rerun()

    st.write("")

    # 3. 하단 2단: 카테고리별 지출 카드 & 최근 지출 내역 카드 (하얀 박스 안에 온전히 포함)
    col_g, col_r = st.columns([1.3, 1])

    with col_g:
        with st.container(border=True):
            st.markdown(
                f'<div class="card-title-cute">📊 {target_ym} 카테고리별 지출</div>',
                unsafe_allow_html=True,
            )
            cat_stats = get_category_stats(target_ym)
            if not cat_stats:
                st.info(f"🌿 {target_ym}에는 아직 등록된 지출 내역이 없습니다.")
            else:
                cat_df = pd.DataFrame(cat_stats)
                render_fixed_bar_chart(cat_df, "category", "amount", theme["primary"])

    with col_r:
        with st.container(border=True):
            st.markdown(
                '<div class="card-title-cute">🕒 최근 등록된 지출 (5건)</div>',
                unsafe_allow_html=True,
            )
            recent_items = get_recent_expenses(5)
            if not recent_items:
                st.info("💡 등록된 지출 내역이 아직 없어요.")
            else:
                rec_df = pd.DataFrame(recent_items)[["date", "category", "amount", "memo"]]
                rec_df = rec_df.rename(
                    columns={
                        "date": "날짜",
                        "category": "카테고리",
                        "amount": "금액",
                        "memo": "메모",
                    }
                )
                rec_df["금액"] = rec_df["금액"].apply(lambda x: f"{x:,}원")
                st.dataframe(rec_df, use_container_width=True, hide_index=True)


# -------------------------------------------------------------
# 화면 2: 지출 내역 관리
# -------------------------------------------------------------
def render_expense_management_page():
    render_top_header(
        page_title="💸 지출 내역 관리",
        page_subtitle="지출을 꼼꼼히 기록하고, 필터링 및 수정·삭제로 안전하게 관리하세요.",
    )

    tab_list, tab_add, tab_edit = st.tabs(
        ["📋 지출 목록 및 검색", "➕ 새 지출 등록", "✏️ 내역 수정 및 삭제"]
    )

    # 탭 1: 목록 & 필터링
    with tab_list:
        with st.container(border=True):
            st.markdown('<div class="card-title-cute">🔍 날짜 및 카테고리 필터</div>', unsafe_allow_html=True)

            today = date.today()
            if "filter_start_date" not in st.session_state:
                st.session_state["filter_start_date"] = date(today.year, today.month, 1)
            if "filter_end_date" not in st.session_state:
                st.session_state["filter_end_date"] = today

            curr_start = st.session_state.get("filter_start_date")
            curr_end = st.session_state.get("filter_end_date")
            if curr_start is not None and curr_end is not None and curr_start > curr_end:
                st.session_state["filter_start_date"] = curr_end
                curr_start = curr_end

            col_f1, col_f2, col_f3 = st.columns([1.5, 1.5, 1.5])
            with col_f1:
                start_date_val = st.date_input(
                    "시작 날짜",
                    min_value=date(1900, 1, 1),
                    max_value=curr_end if curr_end is not None else date(2100, 12, 31),
                    key="filter_start_date",
                    on_change=_sync_filter_dates,
                    args=("start",),
                )
            with col_f2:
                end_date_val = st.date_input(
                    "종료 날짜",
                    min_value=curr_start if curr_start is not None else date(1900, 1, 1),
                    max_value=date(2100, 12, 31),
                    key="filter_end_date",
                    on_change=_sync_filter_dates,
                    args=("end",),
                )
            with col_f3:
                category_filter = st.selectbox(
                    "카테고리 선택",
                    options=["전체"] + DEFAULT_CATEGORIES,
                    index=0,
                    key="filter_category",
                )

            date_warning = st.session_state.pop("filter_date_warning", None)
            if date_warning:
                st.warning(date_warning)

            start_str = start_date_val.strftime("%Y-%m-%d") if start_date_val else None
            end_str = end_date_val.strftime("%Y-%m-%d") if end_date_val else None

            filtered_expenses = search_expenses(
                start_date=start_str,
                end_date=end_str,
                category=category_filter,
            )

            total_count = len(filtered_expenses)
            total_amount = sum(item["amount"] for item in filtered_expenses)

            st.markdown(
                f"""
                <div class="cute-summary-banner">
                    <span class="cute-summary-title">선택 기간 총 지출 합계 (총 {total_count}건)</span>
                    <span class="cute-summary-val">{total_amount:,} 원</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown('<div class="card-title-cute">📋 지출 내역 목록</div>', unsafe_allow_html=True)

            if not filtered_expenses:
                st.info("선택한 조건에 해당하는 지출 내역이 없습니다.")
            else:
                df = pd.DataFrame(filtered_expenses)
                df_display = df.rename(
                    columns={
                        "expense_id": "번호",
                        "date": "날짜",
                        "category": "카테고리",
                        "amount": "금액",
                        "memo": "메모",
                    }
                )
                df_display["금액"] = df_display["금액"].apply(lambda x: f"{x:,}원")

                st.dataframe(
                    df_display[["번호", "날짜", "카테고리", "금액", "메모"]],
                    use_container_width=True,
                    hide_index=True,
                )

    # 탭 2: 새 지출 등록
    with tab_add:
        with st.container(border=True):
            st.markdown('<div class="card-title-cute">📝 새로운 지출 등록하기</div>', unsafe_allow_html=True)

            with st.form("add_expense_form_cute", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    expense_date = st.date_input("지출 날짜 *", value=date.today())
                    category = st.selectbox("카테고리 *", options=DEFAULT_CATEGORIES, index=0)

                with col2:
                    amount = st.number_input(
                        "지출 금액 (원) *",
                        min_value=0,
                        step=1000,
                        value=0,
                        help="0원보다 큰 금액을 입력해 주세요.",
                    )
                    memo = st.text_input("메모 (선택 사항)", placeholder="예: 친구와 저녁 식사, 카페 아메리카노 등")

                st.write("")
                submitted = st.form_submit_button("지출 등록 완료 ✨", use_container_width=True)

                if submitted:
                    date_str = expense_date.strftime("%Y-%m-%d")
                    success, msg, _ = add_expense(
                        date_str=date_str,
                        category=category,
                        amount=amount,
                        memo=memo,
                    )
                    if success:
                        st.success(f"🎉 {msg}")
                        st.rerun()
                    else:
                        st.error(f"⚠️ {msg}")

    # 탭 3: 수정 & 삭제
    with tab_edit:
        with st.container(border=True):
            st.markdown('<div class="card-title-cute">✏️ 기존 지출 수정 및 삭제</div>', unsafe_allow_html=True)

            all_expenses = list_expenses()

            if not all_expenses:
                st.info("수정하거나 삭제할 지출 내역이 없습니다.")
            else:
                expense_options = {
                    f"[{item['expense_id']}] {item['date']} | {item['category']} | {item['amount']:,}원 | {item['memo']}": item["expense_id"]
                    for item in all_expenses
                }

                selected_label = st.selectbox(
                    "수정 또는 삭제할 항목을 선택하세요",
                    options=list(expense_options.keys()),
                )
                selected_id = expense_options[selected_label]
                target_item = get_expense(selected_id)

                if target_item:
                    st.divider()

                    st.markdown("#### 1. 지출 내용 수정")
                    try:
                        default_date = datetime.strptime(target_item["date"], "%Y-%m-%d").date()
                    except (ValueError, TypeError):
                        default_date = date.today()

                    cat_index = 0
                    if target_item["category"] in DEFAULT_CATEGORIES:
                        cat_index = DEFAULT_CATEGORIES.index(target_item["category"])

                    with st.form("edit_expense_form_cute"):
                        e_col1, e_col2 = st.columns(2)
                        with e_col1:
                            edit_date = st.date_input("수정할 날짜 *", value=default_date)
                            edit_category = st.selectbox(
                                "수정할 카테고리 *", options=DEFAULT_CATEGORIES, index=cat_index
                            )
                        with e_col2:
                            edit_amount = st.number_input(
                                "수정할 금액 (원) *",
                                min_value=0,
                                step=1000,
                                value=int(target_item["amount"]),
                            )
                            edit_memo = st.text_input(
                                "수정할 메모 (선택 사항)", value=target_item["memo"] or ""
                            )

                        st.write("")
                        edit_submitted = st.form_submit_button("수정 내용 저장 ✨", use_container_width=True)

                        if edit_submitted:
                            new_date_str = edit_date.strftime("%Y-%m-%d")
                            mod_success, mod_msg = modify_expense(
                                expense_id=selected_id,
                                date_str=new_date_str,
                                category=edit_category,
                                amount=edit_amount,
                                memo=edit_memo,
                            )
                            if mod_success:
                                st.success(f"🎉 {mod_msg}")
                                st.rerun()
                            else:
                                st.error(f"⚠️ {mod_msg}")

                    st.divider()

                    st.markdown("#### 2. 지출 항목 삭제")
                    st.caption("삭제된 데이터는 복구할 수 없으니 신중하게 결정해 주세요.")
                    confirm_delete = st.checkbox(
                        "위 선택한 지출 항목을 정말로 영구 삭제하시겠습니까?", key="confirm_delete_chk"
                    )

                    if st.button("🗑️ 지출 항목 삭제하기", disabled=not confirm_delete):
                        del_success, del_msg = remove_expense(selected_id)
                        if del_success:
                            st.success(f"🗑️ {del_msg}")
                            st.rerun()
                        else:
                            st.error(f"⚠️ {del_msg}")


# -------------------------------------------------------------
# 화면 3: 소비 분석
# -------------------------------------------------------------
def render_analysis_page():
    render_top_header(
        page_title="📈 스마트 소비 분석",
        page_subtitle="카테고리별 소비 비중과 월별 지출 추이를 한눈에 살펴보고 계획적인 소비를 완성해요.",
    )

    # 1. 분석 대상 월 선택: 일(Day) 없이 [연도]와 [월]만 직관적으로 선택
    target_ym = render_year_month_selector("📅 분석 대상 연도", "analysis")

    cat_stats = get_category_stats(target_ym)

    # 2. 카테고리별 소비 분석 섹션 (흰색 박스 안에 온전히 포함)
    with st.container(border=True):
        st.markdown(
            f'<div class="card-title-cute">📊 {target_ym} 카테고리별 지출 분석</div>',
            unsafe_allow_html=True,
        )

        if not cat_stats:
            st.info(f"🌿 {target_ym}에는 등록된 지출 데이터가 없습니다.")
        else:
            chart_col, table_col = st.columns([1.4, 1])

            cat_df = pd.DataFrame(cat_stats)

            with chart_col:
                st.caption("카테고리별 지출 금액 (원)")
                render_fixed_bar_chart(cat_df, "category", "amount", theme["primary"])

            with table_col:
                st.caption("카테고리별 금액 및 비중")
                display_df = cat_df.rename(
                    columns={"category": "카테고리", "amount": "금액", "percentage": "비중"}
                )
                display_df["금액"] = display_df["금액"].apply(lambda x: f"{x:,}원")
                display_df["비중"] = display_df["비중"].apply(lambda x: f"{x}%")
                st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.write("")

    # 3. 월별 지출 추이 그래프 (흰색 박스 안에 온전히 포함)
    with st.container(border=True):
        st.markdown('<div class="card-title-cute">📅 월별 지출 변화 추이</div>', unsafe_allow_html=True)

        monthly_trend = get_monthly_trend()
        if not monthly_trend:
            st.info("🌿 추이를 분석할 지출 내역이 없습니다.")
        else:
            trend_df = pd.DataFrame(monthly_trend)
            render_fixed_line_chart(trend_df, "year_month", "total_amount", theme["primary"])

            trend_display = trend_df.rename(
                columns={"year_month": "연월", "total_amount": "총 지출액"}
            )
            trend_display["총 지출액"] = trend_display["총 지출액"].apply(lambda x: f"{x:,}원")
            st.dataframe(trend_display, use_container_width=True, hide_index=True)


# -------------------------------------------------------------
# 6. 메인 함수 및 사이드바 구성
# -------------------------------------------------------------
def main():
    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-header">
                <div class="sidebar-logo">{theme['icon']}</div>
                <div class="sidebar-title">오늘의 지출</div>
                <div class="sidebar-sub">아기자기한 나만의 자산 관리</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        nav_items = [
            ("대시보드", "📊  대시보드"),
            ("지출 내역", "💸  지출 내역"),
            ("지출 분석", "📈  지출 분석"),
        ]

        for page_key, page_title in nav_items:
            is_active = (st.session_state["current_page"] == page_key)
            if st.button(
                page_title,
                key=f"nav_btn_{page_key}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state["current_page"] = page_key
                st.rerun()

        st.write("")
        st.write("")
        st.divider()
        st.markdown(
            f"""
            <div style="text-align: center; font-size: 0.9rem; color: #718096; line-height: 1.6;">
                현재 테마: <strong>{current_theme_name}</strong> {theme['icon']}<br>
                오늘의 지출 v3.1
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 세션 상태의 현재 페이지 렌더링
    current_page = st.session_state.get("current_page", "대시보드")
    if current_page == "대시보드":
        render_dashboard_page()
    elif current_page == "지출 내역":
        render_expense_management_page()
    elif current_page == "지출 분석":
        render_analysis_page()


if __name__ == "__main__":
    main()
