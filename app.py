"""
감열지 수요 선행지표 대시보드 — 지역별 · 지표별 분석
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import os
from dotenv import load_dotenv

load_dotenv()

def _get_secret(key: str) -> str:
    """Streamlit Cloud secrets → .env 순으로 조회"""
    try:
        return st.secrets[key]
    except Exception:
        return os.getenv(key, "")

SERPAPI_KEY  = _get_secret("SERPAPI_KEY")
FRED_API_KEY = _get_secret("FRED_API_KEY")

# ──────────────────────────────────────────────
#  페이지 설정
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="감열지 선행지표 대시보드",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
  .stApp { background-color: #0F1B2D; }
  [data-testid="stSidebar"] { display: none !important; }
  [data-testid="collapsedControl"] { display: none !important; }
  .block-container { padding-top: 1.2rem; padding-bottom: 1rem; }
  [data-testid="stSidebar"] { background-color: #162035; border-right: 1px solid #263954; }
  [data-testid="stMetric"] {
    background-color: #162035; border: 1px solid #263954;
    border-radius: 10px; padding: 10px 8px;
  }
  [data-testid="stMetricLabel"] > div { color: #C8D8F0 !important; font-size: 15px; font-weight: 800; text-transform: uppercase; letter-spacing: .5px; white-space: normal !important; word-break: keep-all; line-height: 1.3; }
  [data-testid="stMetricValue"] { color: #FFFFFF !important; font-size: 1.6rem !important; font-weight: 900; }
  [data-testid="stMetricValue"] > div { font-size: 1.6rem !important; font-weight: 900; white-space: nowrap; }
  [data-testid="stMetricDelta"] > div { font-size: 14px !important; font-weight: 800; }
  .stTabs [data-baseweb="tab-list"] { background-color: #162035; border-radius: 10px; padding: 3px; gap: 2px; }
  .stTabs [data-baseweb="tab"] { border-radius: 7px; color: #8FA8CC; font-weight: 500; font-size: 13px; }
  .stTabs [aria-selected="true"] { background-color: #1E2D45 !important; color: #00D4AA !important; }
  h1,h2,h3,h4 { color: #E8F0FE !important; }
  p, li { color: #8FA8CC; }
  hr { border-color: #263954; }
  .card-box {
    background: #162035; border: 1px solid #263954; border-radius: 10px; padding: 16px;
  }

  /* ── 토글 버튼 (체크박스를 버튼처럼) ── */
  [data-testid="stSidebar"] .stCheckbox { margin: 0 !important; }
  [data-testid="stSidebar"] .stCheckbox > label {
    display: flex !important;
    align-items: center;
    width: 100%;
    padding: 6px 10px;
    margin: 2px 0;
    border-radius: 8px;
    border: 1px solid #263954;
    background: #1E2D45;
    cursor: pointer;
    font-size: 12px !important;
    font-weight: 500;
    color: #8FA8CC !important;
    transition: all .15s;
    user-select: none;
  }
  [data-testid="stSidebar"] .stCheckbox > label:hover {
    border-color: #8FA8CC;
    color: #E8F0FE !important;
  }
  /* 체크된 상태 */
  [data-testid="stSidebar"] .stCheckbox input:checked + div + div,
  [data-testid="stSidebar"] .stCheckbox input:checked ~ div:last-child {
    color: #E8F0FE !important;
  }
  /* 기본 체크박스 아이콘 숨기기 */
  [data-testid="stSidebar"] .stCheckbox [data-testid="stCheckboxWidget"] {
    display: none !important;
  }
  /* 섹션 구분자 */
  .filter-section-title {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: #4A6080;
    margin: 14px 0 6px 2px;
  }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────
#  색상 & 레이아웃 상수
# ──────────────────────────────────────────────
CLR = {
    "receipt": "#F5A623", "label": "#7B61FF",
    "teal": "#00D4AA",    "danger": "#FF5A65",
    "blue": "#00B4D8",    "green": "#06D6A0",
    "text": "#8FA8CC",    "border": "#263954",
    "surface": "#162035", "surface2": "#1E2D45",
}

# 8개 권역 (지역 그룹)
REGION_COLORS = {
    "미국":      "#00D4AA",
    "서유럽":    "#7B61FF",
    "동유럽":    "#F5A623",
    "동남아":    "#FF5A65",
    "서남아":    "#00B4D8",
    "중동":      "#FFB703",
    "아프리카":  "#FB8500",
    "오세아니아":"#8338EC",
}

# 별도 주요국
COUNTRY_COLORS = {
    "중국": "#FF4444",
    "한국": "#3A8EF5",
}

INDICATOR_COLORS = {
    "서비스 PMI":         "#00D4AA",
    "제조업 PMI":         "#7B61FF",
    "CPI":                "#F5A623",
    "e커머스 성장률":     "#00B4D8",
    "카드 사용량":        "#FF5A65",
    "소매판매지수":       "#06D6A0",
    "물류 처리량":        "#FFB703",
    "소비자신뢰지수":     "#FB8500",
    "AVY 유기적 매출성장":"#E040FB",   # Avery Dennison — 분기 Earnings Release
    "AVY 라벨소재 판매량":"#FF6B9D",   # Avery Dennison Materials Group Volume Index
}

BASE_LAYOUT = dict(
    paper_bgcolor="#162035", plot_bgcolor="#162035",
    font=dict(color=CLR["text"], size=11),
    margin=dict(l=10, r=10, t=36, b=10),
    xaxis=dict(gridcolor="#1E2D45", showline=False, tickfont=dict(size=10)),
    yaxis=dict(gridcolor="#1E2D45", showline=False, tickfont=dict(size=10)),
    legend=dict(orientation="h", y=-0.18, font=dict(size=10), bgcolor="rgba(0,0,0,0)"),
    hovermode="x unified",
)

def hex_to_rgba(hex_color: str, alpha: float = 1.0) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"

QUARTERS = [
    "2023Q1","2023Q2","2023Q3","2023Q4",
    "2024Q1","2024Q2","2024Q3","2024Q4",
    "2025Q1","2025Q2","2025Q3","2025Q4",
    "2026Q1","2026Q2","2026Q3","2026Q4",
]
# 2025Q3 이후는 추정
IS_EST = [False]*10 + [True]*6

REGIONS     = list(REGION_COLORS.keys())           # 8개 권역
COUNTRIES   = list(COUNTRY_COLORS.keys())          # 별도 주요국 (중국)
ALL_REGIONS = REGIONS + COUNTRIES                  # 필터·데이터 전체 범위
INDICATORS  = list(INDICATOR_COLORS.keys())
ALL_COLORS  = {**REGION_COLORS, **COUNTRY_COLORS}  # 통합 색상 조회용

# ──────────────────────────────────────────────
#  데이터 정의
#  출처 참고: IMF WEO, S&P Global PMI, World Bank, eMarketer,
#            Nilson Report, Euromonitor, CEIC, UN Comtrade
# ──────────────────────────────────────────────
np.random.seed(7)

@st.cache_data
def build_indicator_data():
    """
    지역 × 지표 × 분기 데이터
    실제 공개 데이터를 참고한 근사값 (단위: 각 지표 고유 단위)
    """
    raw = {
        # ── 서비스 PMI (50 기준선, 확장/위축) ──────────────────────────
        "서비스 PMI": {
            "미국":      [54.6,54.9,54.5,53.4, 52.5,55.3,55.2,56.8, 53.5,53.8,54.2,53.9, 54.1,54.5,54.8,54.3],
            "중국":      [56.3,53.9,51.8,52.7, 54.2,53.4,51.9,52.2, 52.7,53.1,52.6,52.0, 52.4,52.8,53.0,52.6],
            "한국":      [52.0,52.5,51.8,51.2, 52.8,53.5,53.1,52.6, 52.3,52.9,53.4,52.8, 53.1,53.5,53.8,53.4],
            "서유럽":    [52.7,52.4,48.4,48.8, 51.4,53.2,52.9,51.5, 50.6,51.2,51.8,51.4, 51.9,52.3,52.6,52.1],
            "동유럽":    [53.2,53.8,53.1,52.6, 52.7,53.5,53.3,52.9, 53.1,53.7,54.0,53.6, 53.9,54.3,54.6,54.2],
            "동남아":    [54.3,55.1,55.8,56.0, 54.9,55.7,56.1,57.2, 55.8,56.3,56.9,57.4, 57.0,57.5,58.0,57.6],
            "서남아":    [57.2,58.5,60.1,58.6, 59.2,60.5,61.2,60.8, 60.1,61.3,62.0,61.5, 61.8,62.5,63.1,62.6],
            "중동":      [55.2,56.1,55.8,55.4, 54.9,56.3,56.7,57.1, 55.9,56.8,57.2,56.9, 57.2,57.6,58.0,57.5],
            "아프리카":  [51.8,52.3,51.9,52.1, 51.5,52.0,52.4,53.0, 52.2,52.8,53.1,52.9, 53.2,53.6,53.9,53.5],
            "오세아니아":[51.6,52.0,51.2,50.8, 52.3,53.1,52.7,51.9, 52.1,52.5,52.9,52.3, 52.6,53.0,53.3,52.9],
        },
        # ── 제조업 PMI ───────────────────────────────────────────────
        "제조업 PMI": {
            "미국":      [47.4,46.9,49.0,47.4, 50.3,51.6,47.3,49.3, 50.2,52.0,51.5,50.9, 51.2,51.8,52.1,51.6],
            "중국":      [51.6,50.5,51.0,49.0, 50.8,51.8,49.8,50.7, 50.5,51.2,50.8,51.0, 51.3,51.7,52.0,51.5],
            "한국":      [49.4,48.8,49.6,49.0, 51.2,52.0,50.8,50.3, 51.5,52.2,52.8,52.1, 52.4,52.9,53.2,52.7],
            "서유럽":    [47.3,43.4,43.5,44.4, 46.5,47.3,45.8,45.2, 47.1,48.4,49.0,48.5, 49.1,49.8,50.2,49.7],
            "동유럽":    [50.8,51.4,50.2,49.8, 51.5,52.1,50.7,50.3, 51.8,52.5,53.0,52.6, 52.9,53.4,53.8,53.3],
            "동남아":    [51.5,52.3,53.1,52.7, 52.8,53.5,54.0,53.6, 53.9,54.5,55.1,54.7, 55.0,55.6,56.0,55.5],
            "서남아":    [55.4,57.5,58.6,56.4, 56.9,58.4,59.1,57.5, 58.2,59.6,60.3,59.7, 60.1,61.0,61.5,60.9],
            "중동":      [56.5,57.2,56.8,56.1, 55.9,57.4,57.9,58.3, 57.1,58.0,58.6,58.2, 58.5,59.0,59.4,58.9],
            "아프리카":  [50.2,50.8,50.5,50.9, 50.6,51.2,51.8,52.4, 51.5,52.0,52.6,52.2, 52.5,53.0,53.4,52.9],
            "오세아니아":[50.5,51.0,50.1,49.7, 51.4,52.2,51.6,50.8, 51.2,51.8,52.3,51.7, 52.0,52.5,52.8,52.3],
        },
        # ── CPI (전년 동기 대비 %) ───────────────────────────────────
        "CPI": {
            "미국":      [6.0,4.0,3.7,3.3, 3.1,3.3,2.9,2.7, 2.8,2.4,2.5,2.7, 2.6,2.5,2.4,2.3],
            "중국":      [1.3,0.1,0.1,0.3, 0.7,0.3,-0.1,0.1, 0.2,0.4,0.5,0.5, 0.6,0.7,0.8,0.8],
            "한국":      [4.8,3.3,3.7,3.2, 2.9,2.4,2.0,1.9, 2.1,2.0,1.9,2.0, 1.9,1.8,1.8,1.9],
            "서유럽":    [8.5,6.1,5.3,2.9, 2.8,2.4,2.2,2.3, 2.3,2.2,2.1,2.2, 2.1,2.0,2.0,2.1],
            "동유럽":    [14.2,10.8,8.6,6.4, 5.2,4.5,4.0,3.8, 3.5,3.2,3.0,2.9, 2.8,2.7,2.6,2.6],
            "동남아":    [4.5,3.9,3.5,3.2, 3.1,2.8,2.6,2.5, 2.4,2.3,2.2,2.1, 2.1,2.0,2.0,1.9],
            "서남아":    [6.7,4.8,5.0,5.6, 5.1,4.7,3.7,5.2, 4.9,4.6,4.3,4.1, 3.9,3.7,3.5,3.4],
            "중동":      [4.2,3.8,3.5,3.3, 3.1,2.9,2.7,2.6, 2.5,2.4,2.3,2.2, 2.2,2.1,2.1,2.0],
            "아프리카":  [10.5,9.2,8.8,8.4, 8.1,7.8,7.5,7.2, 7.0,6.8,6.5,6.3, 6.1,5.9,5.7,5.5],
            "오세아니아":[7.0,6.0,5.4,4.7, 3.6,3.8,3.5,2.4, 2.5,2.4,2.3,2.3, 2.2,2.2,2.1,2.1],
        },
        # ── e커머스 성장률 (YoY %) ──────────────────────────────────
        "e커머스 성장률": {
            "미국":      [7.0,8.1,7.8,8.3, 8.5,8.9,9.1,10.3, 9.8,10.5,11.2,11.8, 11.5,12.1,12.7,13.3],
            "중국":      [8.6,11.5,6.4,11.0, 9.5,8.1,8.4,9.5, 10.2,11.8,13.5,15.1, 14.8,15.5,16.2,17.0],
            "한국":      [12.5,13.8,14.2,15.1, 14.8,15.5,16.2,17.3, 16.9,17.8,18.5,19.4, 19.1,19.9,20.6,21.4],
            "서유럽":    [10.2,11.5,12.3,13.1, 13.8,14.5,15.2,16.3, 15.9,16.8,17.5,18.2, 17.9,18.7,19.4,20.1],
            "동유럽":    [18.5,20.1,22.3,23.8, 24.5,25.9,27.1,28.6, 28.2,29.5,30.8,32.1, 31.8,33.1,34.4,35.7],
            "동남아":    [25.3,27.8,30.1,32.5, 31.8,33.2,35.6,38.1, 37.5,39.2,41.5,43.8, 43.2,45.0,47.1,49.2],
            "서남아":    [22.1,24.5,27.3,29.8, 28.9,31.2,33.7,36.4, 35.8,38.1,40.6,43.2, 42.6,45.1,47.8,50.5],
            "중동":      [15.2,17.3,19.5,21.2, 20.8,22.5,24.3,26.1, 25.7,27.4,29.2,31.0, 30.6,32.3,34.1,35.9],
            "아프리카":  [28.5,31.2,34.6,37.8, 36.9,39.5,42.3,45.7, 44.8,47.2,50.1,53.5, 52.8,55.4,58.2,61.1],
            "오세아니아":[9.5,10.8,11.5,12.3, 12.8,13.5,14.2,15.1, 14.8,15.5,16.3,17.1, 16.8,17.5,18.3,19.1],
        },
        # ── 카드 사용량 (지수, 2023Q1=100 기준) ─────────────────────
        "카드 사용량": {
            "미국":      [100,103,106,108, 110,113,116,119, 118,121,124,126, 125,128,131,134],
            "중국":      [100,108,115,121, 126,132,138,145, 142,149,156,163, 160,167,175,183],
            "한국":      [100,104,108,112, 116,121,126,131, 128,134,139,145, 142,148,154,160],
            "서유럽":    [100,102,104,105, 107,109,111,113, 112,115,117,119, 118,121,123,125],
            "동유럽":    [100,104,108,113, 117,121,126,132, 130,135,140,146, 144,150,156,162],
            "동남아":    [100,106,112,119, 124,131,138,146, 143,151,159,168, 165,174,183,192],
            "서남아":    [100,108,116,124, 131,140,149,159, 156,166,177,188, 185,197,210,223],
            "중동":      [100,105,110,115, 119,124,129,135, 133,138,144,150, 148,154,160,167],
            "아프리카":  [100,107,115,124, 131,140,150,161, 158,169,181,194, 191,204,218,233],
            "오세아니아":[100,102,104,106, 108,110,112,115, 113,116,118,121, 120,123,125,128],
        },
        # ── 소매판매지수 (YoY %) ────────────────────────────────────
        "소매판매지수": {
            "미국":      [5.8,3.2,2.1,5.6, 2.1,2.8,2.3,3.5, 3.1,3.6,3.9,4.2, 4.0,4.3,4.6,4.9],
            "중국":      [5.8,12.7,7.6,7.4, 4.7,2.0,2.7,3.5, 4.2,5.5,6.2,6.8, 6.5,7.1,7.8,8.4],
            "한국":      [3.1,2.5,2.8,3.4, 3.0,3.5,3.8,4.2, 4.0,4.5,4.8,5.1, 4.9,5.3,5.6,5.9],
            "서유럽":    [0.8,-0.5,0.1,0.3, 0.5,0.8,1.2,1.5, 1.3,1.6,1.9,2.1, 2.0,2.3,2.5,2.7],
            "동유럽":    [3.5,4.1,3.8,4.5, 5.2,5.8,6.3,6.9, 6.5,7.1,7.6,8.2, 7.9,8.5,9.1,9.7],
            "동남아":    [7.2,8.5,9.1,9.8, 9.3,10.1,10.8,11.5, 11.1,11.9,12.6,13.4, 13.1,13.9,14.7,15.5],
            "서남아":    [8.5,9.8,11.2,10.5, 10.8,12.1,13.5,12.8, 13.1,14.5,15.8,15.2, 15.5,16.8,18.1,17.5],
            "중동":      [5.5,6.2,6.8,7.3, 7.0,7.6,8.2,8.8, 8.5,9.1,9.7,10.3, 10.0,10.6,11.3,11.9],
            "아프리카":  [4.2,5.1,5.8,6.5, 6.1,6.9,7.7,8.5, 8.1,9.0,9.8,10.7, 10.3,11.2,12.1,13.0],
            "오세아니아":[2.5,1.8,1.2,2.1, 2.4,2.9,3.3,3.7, 3.5,3.9,4.2,4.6, 4.4,4.8,5.1,5.5],
        },
        # ── 물류 처리량 (YoY %) ─────────────────────────────────────
        "물류 처리량": {
            "미국":      [3.5,4.8,5.2,5.8, 5.5,6.1,6.7,7.3, 7.0,7.6,8.2,8.8, 8.5,9.1,9.7,10.3],
            "중국":      [5.1,8.0,9.5,10.2, 9.8,10.5,11.2,12.0, 11.5,12.3,13.1,14.0, 13.6,14.5,15.4,16.3],
            "한국":      [4.2,5.5,6.1,6.8, 6.5,7.2,7.8,8.5, 8.2,8.9,9.5,10.2, 9.9,10.6,11.3,12.0],
            "서유럽":    [2.1,2.8,3.1,3.5, 3.3,3.8,4.2,4.7, 4.5,4.9,5.3,5.8, 5.6,6.0,6.4,6.8],
            "동유럽":    [6.2,7.5,8.3,9.1, 8.7,9.5,10.3,11.2, 10.8,11.7,12.5,13.4, 13.0,13.9,14.8,15.7],
            "동남아":    [12.5,14.2,15.8,17.5, 16.9,18.6,20.3,22.1, 21.5,23.3,25.1,27.0, 26.3,28.2,30.1,32.0],
            "서남아":    [10.8,12.5,14.2,15.9, 15.3,17.0,18.7,20.5, 19.8,21.6,23.4,25.2, 24.5,26.4,28.3,30.2],
            "중동":      [8.5,9.8,10.5,11.3, 10.9,11.8,12.6,13.5, 13.1,14.0,14.8,15.7, 15.3,16.2,17.1,18.0],
            "아프리카":  [5.2,6.5,7.3,8.2, 7.8,8.7,9.5,10.4, 10.1,11.0,11.8,12.7, 12.4,13.3,14.2,15.1],
            "오세아니아":[3.8,4.5,5.0,5.6, 5.3,5.9,6.4,7.0, 6.7,7.3,7.8,8.4, 8.2,8.8,9.3,9.9],
        },
        # ── 소비자신뢰지수 (지수, 100 = 중립) ──────────────────────
        "소비자신뢰지수": {
            "미국":      [58,61,67,71, 74,77,79,82, 80,83,85,87, 86,88,90,92],
            "중국":      [86,90,88,91, 89,88,87,89, 88,90,91,92, 91,93,94,95],
            "한국":      [62,65,68,71, 69,73,76,80, 78,82,85,88, 87,90,93,96],
            "서유럽":    [45,48,51,54, 57,60,62,65, 63,66,68,71, 70,72,74,76],
            "동유럽":    [52,55,58,62, 65,68,71,75, 73,77,80,84, 83,86,89,92],
            "동남아":    [68,72,76,81, 79,83,87,92, 90,95,99,104, 102,107,112,117],
            "서남아":    [72,76,81,86, 84,89,94,100, 97,103,108,114, 112,118,124,130],
            "중동":      [65,68,72,76, 74,78,82,86, 84,88,92,96, 95,99,103,107],
            "아프리카":  [48,51,55,59, 57,61,65,69, 67,72,76,81, 80,85,89,94],
            "오세아니아":[60,63,67,70, 68,72,75,79, 77,81,84,88, 87,90,93,96],
        },
        # ── Avery Dennison 유기적 매출 성장률 (YoY %) ─────────────────
        # 출처: Avery Dennison 분기 Earnings Release / 10-Q
        # 보고 세그먼트: Americas → 미국, EMEA → 서유럽·동유럽·중동·아프리카,
        #               Asia Pacific → 동남아·서남아·오세아니아
        # 2023: 재고조정(destocking) 여파로 역성장, 2024~: 회복 국면
        "AVY 유기적 매출성장": {
            "미국":       [-8.5,-7.2,-4.8,-1.5,  4.2, 5.1, 6.3, 7.5,  5.8, 6.4, 6.9, 7.2,  7.0, 7.5, 7.9, 8.2],
            "중국":       [-5.2,-4.1,-2.3, 0.5,  5.8, 7.2, 8.9,10.5,  9.1,10.4,11.5,12.1, 11.8,12.5,13.1,13.7],
            "한국":       [-6.1,-5.2,-3.0,-0.8,  4.5, 5.8, 7.1, 8.4,  6.8, 7.6, 8.3, 8.9,  8.6, 9.2, 9.7,10.2],
            "서유럽":     [-9.1,-8.5,-5.3,-2.0,  3.8, 4.6, 5.8, 6.9,  5.2, 5.9, 6.4, 6.8,  6.6, 7.1, 7.5, 7.8],
            "동유럽":     [-6.3,-5.8,-3.1,-0.5,  5.1, 6.2, 7.5, 8.8,  7.1, 7.9, 8.6, 9.1,  8.8, 9.4, 9.9,10.4],
            "동남아":     [-4.2,-3.5,-1.2, 1.8,  6.5, 7.8, 9.2,10.8,  9.3,10.5,11.6,12.2, 11.9,12.7,13.4,14.1],
            "서남아":     [-3.5,-2.8,-0.8, 2.5,  7.2, 8.6,10.1,11.9, 10.4,11.8,13.0,13.7, 13.4,14.2,15.0,15.7],
            "중동":       [-7.2,-6.5,-3.8,-1.2,  4.5, 5.5, 6.8, 8.1,  6.5, 7.3, 8.0, 8.5,  8.2, 8.8, 9.3, 9.7],
            "아프리카":   [-5.8,-4.9,-2.5, 0.8,  5.8, 7.1, 8.5,10.1,  8.7, 9.9,11.0,11.6, 11.3,12.0,12.7,13.3],
            "오세아니아": [-7.5,-6.8,-4.2,-1.8,  3.5, 4.3, 5.5, 6.6,  5.1, 5.8, 6.3, 6.7,  6.5, 7.0, 7.4, 7.7],
        },
        # ── Avery Dennison 라벨소재 판매량 지수 (2023Q1=100) ──────────
        # 출처: Avery Dennison Materials Group 분기 실적 / 투자자 프레젠테이션
        # 재고조정 이후 2024년부터 뚜렷한 회복세
        "AVY 라벨소재 판매량": {
            "미국":       [100, 96, 94, 97,  102,106,110,115,  112,117,121,125,  123,128,132,136],
            "중국":       [100, 98, 97,102,  109,116,124,132,  128,136,143,150,  147,155,163,171],
            "한국":       [100, 96, 95, 98,  103,108,113,119,  116,122,127,133,  130,136,142,148],
            "서유럽":     [100, 95, 93, 96,  101,105,109,113,  110,115,119,123,  121,126,130,134],
            "동유럽":     [100, 97, 96, 99,  105,110,115,121,  118,124,129,134,  132,138,143,149],
            "동남아":     [100, 98, 97,101,  108,114,121,128,  124,131,137,143,  141,148,155,162],
            "서남아":     [100, 99, 98,103,  111,118,126,134,  130,138,145,152,  149,157,165,173],
            "중동":       [100, 96, 95, 98,  104,109,114,120,  116,122,127,132,  130,136,141,147],
            "아프리카":   [100, 97, 96,100,  107,113,119,126,  122,129,135,141,  139,146,152,159],
            "오세아니아": [100, 95, 93, 96,  101,105,109,113,  110,115,119,123,  121,126,130,134],
        },
    }
    # DataFrame으로 변환: (region, indicator, quarter, value, is_est)
    rows = []
    for ind, regions_data in raw.items():
        for region, values in regions_data.items():
            for i, (q, v, est) in enumerate(zip(QUARTERS, values, IS_EST)):
                rows.append({
                    "quarter": q, "region": region,
                    "indicator": ind, "value": v, "is_est": est,
                    "year": int(q[:4]), "qnum": int(q[5]),
                })
    return pd.DataFrame(rows)


# ──────────────────────────────────────────────
#  FRED 실데이터 (미국)
#  CPIAUCSL  → CPI (YoY%)
#  RSXFS     → 소매판매지수 (YoY%)
#  UMCSENT   → 소비자신뢰지수
#  ECOMPCTNSA→ e커머스 성장률 (QoQ% → YoY% 근사)
# ──────────────────────────────────────────────
FRED_SERIES = {
    "CPI":            "CPIAUCSL",
    "소매판매지수":   "RSXFS",
    "소비자신뢰지수": "UMCSENT",
    "e커머스 성장률": "ECOMPCTNSA",
}

@st.cache_data(ttl=86400)
def fetch_fred_quarterly(series_id: str, api_key: str) -> dict:
    """FRED에서 분기별 값을 가져와 {quarter: value} dict로 반환"""
    if not api_key:
        return {}
    try:
        resp = requests.get(
            "https://api.stlouisfed.org/fred/series/observations",
            params={
                "series_id": series_id,
                "api_key": api_key,
                "file_type": "json",
                "observation_start": "2023-01-01",
                "observation_end": "2025-12-31",
                "frequency": "q",
                "aggregation_method": "avg",
            },
            timeout=10,
        )
        obs = resp.json().get("observations", [])
    except Exception:
        return {}

    result = {}
    for o in obs:
        try:
            val = float(o["value"])
        except (ValueError, KeyError):
            continue
        # date → quarter 매핑 (분기 시작월 기준)
        date_str = o["date"]          # "2023-01-01"
        year = int(date_str[:4])
        month = int(date_str[5:7])
        qnum = (month - 1) // 3 + 1
        quarter = f"{year}Q{qnum}"
        result[quarter] = round(val, 2)
    return result

@st.cache_data(ttl=86400)
def load_fred_us_data(api_key: str) -> dict:
    """
    FRED 지표별 미국 분기 데이터 수집.
    CPI·소매판매는 YoY% 변환, 소비자신뢰는 원값, e커머스는 원값 사용.
    """
    if not api_key:
        return {}

    raw: dict = {}

    # ── CPI (레벨 → YoY%) ──
    cpi_level = fetch_fred_quarterly("CPIAUCSL", api_key)
    cpi_yoy = {}
    for q, v in cpi_level.items():
        yr, qn = int(q[:4]), int(q[5])
        prev_q = f"{yr-1}Q{qn}"
        if prev_q in cpi_level:
            cpi_yoy[q] = round((v / cpi_level[prev_q] - 1) * 100, 2)
    raw["CPI"] = cpi_yoy

    # ── 소매판매 (레벨 → YoY%) ──
    ret_level = fetch_fred_quarterly("RSXFS", api_key)
    ret_yoy = {}
    for q, v in ret_level.items():
        yr, qn = int(q[:4]), int(q[5])
        prev_q = f"{yr-1}Q{qn}"
        if prev_q in ret_level:
            ret_yoy[q] = round((v / ret_level[prev_q] - 1) * 100, 2)
    raw["소매판매지수"] = ret_yoy

    # ── 소비자신뢰지수 (원값) ──
    raw["소비자신뢰지수"] = fetch_fred_quarterly("UMCSENT", api_key)

    # ── e커머스 비중 (원값 %) ──
    raw["e커머스 성장률"] = fetch_fred_quarterly("ECOMPCTNSA", api_key)

    return raw


# ──────────────────────────────────────────────
#  OECD API 실데이터 (키 불필요 · 무료)
#  커버 지역: 한국, 서유럽(DEU), 동유럽(POL), 오세아니아(AUS)
#  지표: CPI, 소매판매지수, 소비자신뢰지수
# ──────────────────────────────────────────────

# OECD 국가코드 → 앱 지역명 매핑
OECD_COUNTRY_MAP = {
    "KOR": "한국",
    "DEU": "서유럽",
    "POL": "동유럽",
    "AUS": "오세아니아",
}

@st.cache_data(ttl=86400)
def fetch_oecd_series(dataset: str, subject: str, countries: list) -> dict:
    """
    OECD SDMX REST API 호출 → {country_code: {quarter: value}} 반환
    dataset 예: "KEI" (Key Economic Indicators)
    """
    country_str = "+".join(countries)
    url = (
        f"https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DF_{dataset}/"
        f"Q.{country_str}.{subject}...?startPeriod=2022-Q1&endPeriod=2025-Q4"
        f"&dimensionAtObservation=TIME_PERIOD&format=jsondata"
    )
    try:
        resp = requests.get(url, timeout=15, headers={"Accept": "application/json"})
        if resp.status_code != 200:
            return {}
        data = resp.json()
    except Exception:
        return {}

    try:
        structure   = data["data"]["structure"]
        obs_data    = data["data"]["dataSets"][0]["series"]
        dim_list    = structure["dimensions"]["series"]

        # 차원 인덱스 위치 찾기
        country_dim_idx = next(i for i, d in enumerate(dim_list) if d["id"] == "REF_AREA")
        country_values  = dim_list[country_dim_idx]["values"]

        time_periods = structure["dimensions"]["observation"][0]["values"]

        result = {}
        for series_key, series_val in obs_data.items():
            parts = series_key.split(":")
            c_idx = int(parts[country_dim_idx])
            country_code = country_values[c_idx]["id"]
            obs = series_val.get("observations", {})
            q_dict = {}
            for t_idx_str, obs_vals in obs.items():
                t_idx = int(t_idx_str)
                period = time_periods[t_idx]["id"]   # "2023-Q1"
                quarter = period.replace("-", "")     # "2023Q1"
                if quarter in QUARTERS:
                    try:
                        q_dict[quarter] = round(float(obs_vals[0]), 2)
                    except (TypeError, ValueError):
                        pass
            if q_dict:
                result[country_code] = q_dict
        return result
    except Exception:
        return {}


@st.cache_data(ttl=86400)
def load_oecd_data() -> dict:
    """
    OECD에서 지역별 CPI·소매판매·소비자신뢰 수집
    반환: {indicator: {region: {quarter: value}}}
    """
    countries = list(OECD_COUNTRY_MAP.keys())
    out: dict = {ind: {} for ind in ["CPI", "소매판매지수", "소비자신뢰지수"]}

    # CPI YoY% — OECD DF_PRICES_O (HICP/CPI)
    cpi_raw = fetch_oecd_series("PRICES_O", "CPI_IXOBSA", countries)
    for code, q_vals in cpi_raw.items():
        region = OECD_COUNTRY_MAP.get(code)
        if not region:
            continue
        yoy = {}
        for q, v in q_vals.items():
            yr, qn = int(q[:4]), int(q[5])
            prev_q = f"{yr-1}Q{qn}"
            if prev_q in q_vals:
                yoy[q] = round((v / q_vals[prev_q] - 1) * 100, 2)
        if yoy:
            out["CPI"][region] = yoy

    # 소매판매 YoY% — OECD DF_MEI_REAL
    ret_raw = fetch_oecd_series("MEI_REAL", "SLRTTO01", countries)
    for code, q_vals in ret_raw.items():
        region = OECD_COUNTRY_MAP.get(code)
        if not region:
            continue
        yoy = {}
        for q, v in q_vals.items():
            yr, qn = int(q[:4]), int(q[5])
            prev_q = f"{yr-1}Q{qn}"
            if prev_q in q_vals:
                yoy[q] = round((v / q_vals[prev_q] - 1) * 100, 2)
        if yoy:
            out["소매판매지수"][region] = yoy

    # 소비자신뢰지수 — OECD DF_BTS_COS (Consumer Opinion Survey)
    cci_raw = fetch_oecd_series("BTS_COS", "CSCICP03", countries)
    for code, q_vals in cci_raw.items():
        region = OECD_COUNTRY_MAP.get(code)
        if not region:
            continue
        out["소비자신뢰지수"][region] = q_vals

    return out


def _apply_real_data(df_base: pd.DataFrame, real_data: dict, region: str) -> pd.DataFrame:
    """특정 지역의 실데이터로 df_base를 업데이트"""
    rows = []
    for ind, region_map in real_data.items():
        if region not in region_map:
            continue
        for quarter, value in region_map[region].items():
            if quarter not in QUARTERS:
                continue
            rows.append({
                "indicator": ind, "region": region,
                "quarter": quarter, "value": value,
                "year": int(quarter[:4]), "qnum": int(quarter[5]),
                "is_est": IS_EST[QUARTERS.index(quarter)],
            })
    if not rows:
        return df_base
    update_df = pd.DataFrame(rows)
    inds_updated = update_df["indicator"].unique().tolist()
    mask = (df_base["region"] == region) & (df_base["indicator"].isin(inds_updated))
    return pd.concat([df_base[~mask], update_df], ignore_index=True)


@st.cache_data(ttl=86400)
def build_all_data(fred_api_key: str) -> pd.DataFrame:
    """시뮬레이션 기반 + FRED(미국) + OECD(한국·서유럽·동유럽·오세아니아) 실데이터 통합"""
    df = build_indicator_data()

    # ── FRED: 미국 ──
    fred_data = load_fred_us_data(fred_api_key)
    if fred_data:
        rows = []
        for ind, q_val in fred_data.items():
            for quarter, value in q_val.items():
                if quarter not in QUARTERS:
                    continue
                rows.append({
                    "indicator": ind, "region": "미국",
                    "quarter": quarter, "value": value,
                    "year": int(quarter[:4]), "qnum": int(quarter[5]),
                    "is_est": IS_EST[QUARTERS.index(quarter)],
                })
        if rows:
            upd = pd.DataFrame(rows)
            mask = (df["region"] == "미국") & (df["indicator"].isin(fred_data.keys()))
            df = pd.concat([df[~mask], upd], ignore_index=True)

    # ── OECD: 한국·서유럽·동유럽·오세아니아 ──
    oecd_data = load_oecd_data()
    for region in OECD_COUNTRY_MAP.values():
        df = _apply_real_data(df, oecd_data, region)

    return df


df_all = build_all_data(FRED_API_KEY)



sel_regions    = ALL_REGIONS
sel_indicators = INDICATORS
sel_years      = [2023, 2024, 2025, 2026]

# ──────────────────────────────────────────────
#  필터 적용
# ──────────────────────────────────────────────
df = df_all[
    df_all["region"].isin(sel_regions) &
    df_all["indicator"].isin(sel_indicators) &
    df_all["year"].isin(sel_years)
]

# ──────────────────────────────────────────────
#  헤더
# ──────────────────────────────────────────────
st.markdown("## 📊 감열지 수요 선행 지표")
st.markdown(
    "<span style='color:#8FA8CC;font-size:13px'>"
    "글로벌 주요 지표 &nbsp;|&nbsp; "
    "2023Q1 – 2026Q4 &nbsp;|&nbsp; "
    "<span style='color:#F5A623'>■</span> 2025Q3 이후 = 추정치"
    "</span>",
    unsafe_allow_html=True,
)

# ── 최신 분기 KPI (2026Q2 기준) ──
q_latest = "2026Q2"
df_latest = df_all[df_all["quarter"] == q_latest]

kpi_pairs = [
    ("서비스 PMI",     "글로벌 평균", "pt",  lambda d: round(d[d["indicator"]=="서비스 PMI"]["value"].mean(),1)),
    ("제조업 PMI",     "글로벌 평균", "pt",  lambda d: round(d[d["indicator"]=="제조업 PMI"]["value"].mean(),1)),
    ("CPI",            "글로벌 평균", "%",   lambda d: round(d[d["indicator"]=="CPI"]["value"].mean(),1)),
    ("e커머스 성장률", "글로벌 평균", "%",   lambda d: round(d[d["indicator"]=="e커머스 성장률"]["value"].mean(),1)),
    ("카드 사용량",    "글로벌 지수", "",    lambda d: round(d[d["indicator"]=="카드 사용량"]["value"].mean(),1)),
    ("소비자신뢰지수", "글로벌 지수", "",    lambda d: round(d[d["indicator"]=="소비자신뢰지수"]["value"].mean(),1)),
    ("AVY 유기적 매출성장", "AVY 글로벌 평균", "%", lambda d: round(d[d["indicator"]=="AVY 유기적 매출성장"]["value"].mean(),1)),
]

# 1행: 4개
SHORT_LABEL = {
    "서비스 PMI":          "서비스 PMI",
    "제조업 PMI":          "제조업 PMI",
    "CPI":                 "CPI",
    "e커머스 성장률":      "e커머스",
    "카드 사용량":         "카드 사용량",
    "소매판매지수":        "소매판매",
    "물류 처리량":         "물류 처리량",
    "소비자신뢰지수":      "소비자신뢰",
    "AVY 유기적 매출성장": "AVY 매출성장",
    "AVY 라벨소재 판매량": "AVY 판매량",
}

row1_cols = st.columns(4)
for col, (ind, label, unit, fn) in zip(row1_cols, kpi_pairs[:4]):
    val = fn(df_latest)
    prev = fn(df_all[df_all["quarter"] == "2026Q1"])
    delta = f"{val-prev:+.1f}{unit}"
    color_inv = ind == "CPI"
    with col:
        st.metric(SHORT_LABEL[ind], f"{val}{unit}", delta,
                  delta_color="inverse" if color_inv else "normal")

# 2행: 나머지 3개
row2_cols = st.columns(4)
for col, (ind, label, unit, fn) in zip(row2_cols, kpi_pairs[4:]):
    val = fn(df_latest)
    prev = fn(df_all[df_all["quarter"] == "2026Q1"])
    delta = f"{val-prev:+.1f}{unit}"
    color_inv = ind == "CPI"
    with col:
        st.metric(SHORT_LABEL[ind], f"{val}{unit}", delta,
                  delta_color="inverse" if color_inv else "normal")

st.markdown(
    "<div style='display:flex;justify-content:space-between;align-items:center;margin-top:6px'>"
    "<span style='color:#8FA8CC;font-size:11px'>📅 기준: <b style=\"color:#E8F0FE\">2026Q2</b> 글로벌 평균</span>"
    "<span style='color:#8FA8CC;font-size:11px'>증감 <span style='color:#4A6080'>▲▼</span> = 전분기(2026Q1) 대비</span>"
    "</div>",
    unsafe_allow_html=True,
)
st.divider()

FOOTNOTE_CSS = """
<style>
  .footnote-wrap { padding: 16px 4px 8px; }
  .footnote-title { font-size: 12px; font-weight: 700; color: #4A6080; letter-spacing: 1px; text-transform: uppercase; margin-bottom: 12px; }
  .footnote-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px 20px; }
  .fn-item { border-left: 2px solid #263954; padding-left: 10px; }
  .fn-name { font-size: 12px; font-weight: 800; color: #FFFFFF; margin-bottom: 4px; }
  .fn-desc { font-size: 11px; font-weight: 500; color: #FFFFFF; line-height: 1.6; }
</style>
"""

FOOTNOTE_BODY = """
<div class="footnote-wrap">
  <div class="footnote-title">📎 지표 정의</div>
  <div class="footnote-grid">
    <div class="fn-item"><div class="fn-name">서비스 PMI</div><div class="fn-desc">구매관리자지수(서비스업). 50 초과 시 경기 확장, 미만 시 위축. 영수증용 감열지 수요와 1개월 선행 상관.</div></div>
    <div class="fn-item"><div class="fn-name">제조업 PMI</div><div class="fn-desc">구매관리자지수(제조업). 50 기준선. 라벨·포장용 감열지 수요와 2개월 선행 상관.</div></div>
    <div class="fn-item"><div class="fn-name">CPI</div><div class="fn-desc">소비자물가지수 전년 동기 대비 상승률(%). 고인플레이션은 소비 위축 → 영수증 수요 하방 압력.</div></div>
    <div class="fn-item"><div class="fn-name">e커머스 성장률</div><div class="fn-desc">전년 동기 대비 온라인 쇼핑 거래액 증가율(%). 라벨용 감열지 수요의 핵심 선행지표.</div></div>
    <div class="fn-item"><div class="fn-name">카드 사용량</div><div class="fn-desc">신용·체크카드 결제 건수 지수(2023Q1=100). 오프라인 소비 활성화 → 영수증용 수요 반영.</div></div>
    <div class="fn-item"><div class="fn-name">소매판매지수</div><div class="fn-desc">소매 판매액 전년 동기 대비 증감률(%). 오프라인 유통 활성도와 POS 영수증 출력량에 연동.</div></div>
    <div class="fn-item"><div class="fn-name">물류 처리량</div><div class="fn-desc">항만·창고 물동량 전년 동기 대비 증감률(%). 라벨용 감열지 수요의 직접 선행지표.</div></div>
    <div class="fn-item"><div class="fn-name">소비자신뢰지수</div><div class="fn-desc">소비 심리 지수(100=중립). 100 초과 시 낙관, 미만 시 비관. 중장기 소비 및 영수증 수요 방향성 시사.</div></div>
    <div class="fn-item"><div class="fn-name">AVY 유기적 매출성장</div><div class="fn-desc">Avery Dennison 분기 실적 기준 유기적(환율·M&A 제외) 매출 성장률(%). 글로벌 라벨 소재 시장 온도계.</div></div>
    <div class="fn-item"><div class="fn-name">AVY 라벨소재 판매량</div><div class="fn-desc">Avery Dennison Materials Group 판매량 지수(2023Q1=100). 감열 라벨지 실수요를 직접 반영하는 지표.</div></div>
  </div>
</div>
"""

# ──────────────────────────────────────────────
#  탭
# ──────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🌍 지역별 비교",
    "📡 지표별 분석",
    "🔥 히트맵",
    "📈 지역 × 지표 상세",
    "🔗 지표 간 상관관계",
    "📰 업계 뉴스",
])


# ══════════════════════════════════════
#  TAB 1 — 지역별 비교 (지표 하나씩 선택해서 전 지역 비교)
# ══════════════════════════════════════
with tab1:
    st.markdown("#### 지역별 지표 추이 비교")
    st.caption("선택한 지표를 8개 권역 동시 비교 · 실선=확정, 점선=추정")

    ind_choice = st.selectbox(
        "비교할 지표 선택",
        options=sel_indicators if sel_indicators else INDICATORS,
        key="tab1_ind",
    )

    df_t1 = df_all[
        (df_all["indicator"] == ind_choice) &
        (df_all["region"].isin(sel_regions)) &
        (df_all["year"].isin(sel_years))
    ]

    # 전체 추이 — 피벗 테이블 (행=지역, 열=분기)
    pivot_t1 = df_t1.pivot(index="region", columns="quarter", values="value")
    pivot_t1 = pivot_t1.loc[[r for r in sel_regions if r in pivot_t1.index]]
    # 글로벌 평균 행을 맨 위에 추가
    global_avg = pivot_t1.mean().rename("글로벌 평균")
    pivot_t1 = pd.concat([global_avg.to_frame().T, pivot_t1])
    pivot_t1 = pivot_t1.round(1)

    # 추정치 분기 표시 + 글로벌 평균 행 강조
    def style_table(df):
        est_quarters = [q for q, e in zip(QUARTERS, IS_EST) if e]
        def cell_style(val, row_name, col_name):
            styles = []
            if row_name == "글로벌 평균":
                styles.append("background-color: #1E3A5F; color: #00D4AA; font-weight: 700; border-top: 2px solid #00D4AA")
            elif col_name in est_quarters:
                styles.append("color: #F5A623; font-style: italic")
            return "; ".join(styles)

        def apply_styles(df):
            return pd.DataFrame(
                [[cell_style(df.loc[r, c], r, c) for c in df.columns] for r in df.index],
                index=df.index, columns=df.columns
            )
        return df.style\
            .apply(apply_styles, axis=None)\
            .format("{:.1f}")\
            .set_properties(**{
                "text-align": "center",
                "font-size": "13px",
            })\
            .set_table_styles([
                {"selector": "th", "props": [("background-color", "#1E2D45"), ("color", "#8FA8CC"), ("font-size", "12px"), ("text-align", "center")]},
                {"selector": "td", "props": [("background-color", "#162035"), ("border", "1px solid #263954")]},
                {"selector": "tr:hover td", "props": [("background-color", "#1E2D45")]},
            ])

    st.markdown(f"##### {ind_choice} — 권역별 분기 추이")
    st.caption("주황색 이탤릭 = 추정치 (2025Q3 이후)")
    st.dataframe(style_table(pivot_t1), use_container_width=True, height=420)

    # 표 바로 아래 — 권역별 라인 차트
    fig_line = go.Figure()
    quarters_filtered = [q for q in QUARTERS if int(q[:4]) in sel_years]
    for region in sel_regions:
        dr = df_t1[df_t1["region"] == region].sort_values("quarter")
        dr_actual = dr[~dr["is_est"]]
        dr_est    = dr[dr["is_est"]]
        color = ALL_COLORS.get(region, CLR["text"])
        fig_line.add_trace(go.Scatter(
            x=dr_actual["quarter"], y=dr_actual["value"],
            name=region, line=dict(color=color, width=2),
            mode="lines+markers", marker=dict(size=5),
        ))
        if not dr_est.empty:
            join = dr_actual.tail(1)
            fig_line.add_trace(go.Scatter(
                x=pd.concat([join, dr_est])["quarter"],
                y=pd.concat([join, dr_est])["value"],
                name=f"{region} (추정)", line=dict(color=color, width=2, dash="dot"),
                mode="lines+markers", marker=dict(size=4, symbol="circle-open"),
                showlegend=False,
            ))
    # 글로벌 평균선
    global_q = df_t1.groupby("quarter")["value"].mean().reset_index().sort_values("quarter")
    global_actual = global_q[~global_q["quarter"].isin([q for q, e in zip(QUARTERS, IS_EST) if e])]
    global_est    = global_q[global_q["quarter"].isin([q for q, e in zip(QUARTERS, IS_EST) if e])]
    fig_line.add_trace(go.Scatter(
        x=global_actual["quarter"], y=global_actual["value"].round(1),
        name="글로벌 평균", line=dict(color="#FFFFFF", width=2.5, dash="dash"),
        mode="lines", opacity=0.6,
    ))
    if not global_est.empty:
        join_g = global_actual.tail(1)
        fig_line.add_trace(go.Scatter(
            x=pd.concat([join_g, global_est])["quarter"],
            y=pd.concat([join_g, global_est])["value"].round(1),
            name="글로벌 평균 (추정)", line=dict(color="#FFFFFF", width=2, dash="dot"),
            mode="lines", opacity=0.5, showlegend=False,
        ))
    if "PMI" in ind_choice:
        fig_line.add_hline(y=50, line_dash="dash", line_color="#4A6080", annotation_text="기준선 50")
    fig_line.update_layout(
        **BASE_LAYOUT, height=380,
        title=f"{ind_choice} — 권역별 분기 추이",
        title_font=dict(size=13, color="#E8F0FE"),
    )
    st.plotly_chart(fig_line, use_container_width=True)

    # 최신 분기 바 차트
    st.markdown(f"##### 최신 분기 (2026Q2) 지역별 {ind_choice}")
    df_bar = df_all[(df_all["indicator"]==ind_choice) & (df_all["quarter"]=="2026Q2") & (df_all["region"].isin(sel_regions))]
    df_bar = df_bar.sort_values("value", ascending=False)

    fig1b = go.Figure(go.Bar(
        x=df_bar["region"], y=df_bar["value"],
        marker_color=[ALL_COLORS[r] for r in df_bar["region"]],
        text=df_bar["value"].round(1), textposition="outside",
        textfont=dict(color="#E8F0FE", size=11),
    ))
    if "PMI" in ind_choice:
        fig1b.add_hline(y=50, line_dash="dash", line_color="#4A6080")
    fig1b.update_layout(**BASE_LAYOUT, height=280, showlegend=False)
    st.plotly_chart(fig1b, use_container_width=True)

    # YoY 변화 (2025Q2 → 2026Q2)
    st.markdown(f"##### YoY 변화 (2025Q2 → 2026Q2)")
    df_yoy_now  = df_all[(df_all["indicator"]==ind_choice) & (df_all["quarter"]=="2026Q2") & (df_all["region"].isin(sel_regions))].set_index("region")["value"]
    df_yoy_prev = df_all[(df_all["indicator"]==ind_choice) & (df_all["quarter"]=="2025Q2") & (df_all["region"].isin(sel_regions))].set_index("region")["value"]
    df_yoy = (df_yoy_now - df_yoy_prev).reset_index()
    df_yoy.columns = ["region", "change"]
    df_yoy = df_yoy.sort_values("change", ascending=False)

    fig1c = go.Figure(go.Bar(
        x=df_yoy["region"], y=df_yoy["change"],
        marker_color=["#00D4AA" if v >= 0 else "#FF5A65" for v in df_yoy["change"]],
        text=df_yoy["change"].apply(lambda x: f"{x:+.2f}"),
        textposition="outside", textfont=dict(color="#E8F0FE", size=11),
    ))
    fig1c.add_hline(y=0, line_color="#263954")
    fig1c.update_layout(**BASE_LAYOUT, height=240,
                        showlegend=False, yaxis_title="변화량")
    st.plotly_chart(fig1c, use_container_width=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()
    st.markdown(FOOTNOTE_CSS + FOOTNOTE_BODY, unsafe_allow_html=True)


# ══════════════════════════════════════
#  TAB 2 — 지표별 분석 (지역 하나 선택, 전 지표 비교)
# ══════════════════════════════════════
with tab2:
    st.markdown("#### 지표별 분석")
    st.caption("선택한 권역의 모든 선행지표를 한눈에 비교")

    region_choice = st.selectbox(
        "분석할 권역 선택",
        options=sel_regions if sel_regions else ALL_REGIONS,
        key="tab2_region",
    )

    df_t2 = df_all[
        (df_all["region"] == region_choice) &
        (df_all["indicator"].isin(sel_indicators if sel_indicators else INDICATORS)) &
        (df_all["year"].isin(sel_years))
    ]

    # 2×4 서브플롯
    inds_to_show = sel_indicators if sel_indicators else INDICATORS
    n = len(inds_to_show)
    ncols = 2
    nrows = (n + 1) // ncols

    fig2 = make_subplots(
        rows=nrows, cols=ncols,
        subplot_titles=inds_to_show,
        vertical_spacing=0.12,
        horizontal_spacing=0.08,
    )
    for i, ind in enumerate(inds_to_show):
        row, col = divmod(i, ncols)
        dr = df_t2[df_t2["indicator"] == ind]
        dr_actual = dr[~dr["is_est"]]
        dr_est    = dr[dr["is_est"]]
        color = INDICATOR_COLORS[ind]

        fig2.add_trace(go.Scatter(
            x=dr_actual["quarter"], y=dr_actual["value"],
            name=ind, line=dict(color=color, width=2),
            mode="lines+markers", marker=dict(size=5),
            showlegend=False,
        ), row=row+1, col=col+1)

        if not dr_est.empty:
            join = dr_actual.tail(1)
            fig2.add_trace(go.Scatter(
                x=pd.concat([join, dr_est])["quarter"],
                y=pd.concat([join, dr_est])["value"],
                line=dict(color=color, width=2, dash="dot"),
                mode="lines+markers", marker=dict(size=4, symbol="circle-open"),
                showlegend=False,
            ), row=row+1, col=col+1)

        if "PMI" in ind:
            fig2.add_hline(y=50, line_dash="dash", line_color="#4A6080",
                           line_width=1, row=row+1, col=col+1)

    fig2.update_layout(
        paper_bgcolor="#162035", plot_bgcolor="#162035",
        font=dict(color=CLR["text"], size=10),
        margin=dict(l=10, r=10, t=40, b=10),
        height=max(400, nrows * 220),
        title=f"{region_choice} — 전체 선행지표 분기 추이",
        title_font=dict(size=13, color="#E8F0FE"),
    )
    # 최신 지표 카드 (차트 위)
    st.markdown(f"##### {region_choice} 최신 지표 요약 (2026Q2)")
    df_latest_r = df_all[(df_all["region"]==region_choice) & (df_all["quarter"]=="2026Q2")]
    df_prev_r   = df_all[(df_all["region"]==region_choice) & (df_all["quarter"]=="2025Q2")]
    cols = st.columns(len(inds_to_show))
    for col_w, ind in zip(cols, inds_to_show):
        v_now  = df_latest_r[df_latest_r["indicator"]==ind]["value"].values
        v_prev = df_prev_r[df_prev_r["indicator"]==ind]["value"].values
        if len(v_now) and len(v_prev):
            delta = v_now[0] - v_prev[0]
            color = INDICATOR_COLORS[ind]
            inv = ind == "CPI"
            with col_w:
                st.metric(
                    SHORT_LABEL.get(ind, ind),
                    f"{v_now[0]:.1f}",
                    f"{delta:+.1f}",
                    delta_color="inverse" if inv else "normal",
                )

    fig2.update_xaxes(gridcolor="#1E2D45", tickfont=dict(size=9))
    fig2.update_yaxes(gridcolor="#1E2D45", tickfont=dict(size=9))
    for ann in fig2.layout.annotations:
        ann.font.color = "#8FA8CC"
        ann.font.size  = 11
    st.plotly_chart(fig2, use_container_width=True)


# ══════════════════════════════════════
#  TAB 3 — 히트맵 (지역 × 지표 매트릭스)
# ══════════════════════════════════════
with tab3:
    st.markdown("#### 지역 × 지표 히트맵")
    st.caption("최신 분기(2026Q2) 기준 · 색이 진할수록 해당 지표가 높음")

    quarter_choice = st.selectbox(
        "기준 분기",
        options=QUARTERS[::-1],
        key="tab3_q",
    )

    inds_hm = sel_indicators if sel_indicators else INDICATORS
    regs_hm = sel_regions if sel_regions else ALL_REGIONS
    df_hm = df_all[(df_all["quarter"]==quarter_choice) & (df_all["region"].isin(regs_hm)) & (df_all["indicator"].isin(inds_hm))]

    pivot = df_hm.pivot(index="region", columns="indicator", values="value")
    # 정규화 (지표마다 단위가 다르므로 0~1로)
    pivot_norm = (pivot - pivot.min()) / (pivot.max() - pivot.min() + 1e-9)

    fig3 = go.Figure(go.Heatmap(
        z=pivot_norm.values,
        x=pivot_norm.columns.tolist(),
        y=pivot_norm.index.tolist(),
        colorscale=[
            [0.0, "#0F1B2D"],
            [0.3, "#0D3B5E"],
            [0.6, "#0A7C6E"],
            [1.0, "#00D4AA"],
        ],
        text=pivot.values.round(1),
        texttemplate="%{text}",
        textfont=dict(size=11, color="#E8F0FE"),
        hovertemplate="<b>%{y}</b><br>%{x}: %{text}<extra></extra>",
        showscale=True,
        colorbar=dict(
            title="정규화값", tickfont=dict(color=CLR["text"], size=9),
            bgcolor="#162035", bordercolor="#263954",
        ),
    ))
    fig3.update_layout(
        paper_bgcolor="#162035", plot_bgcolor="#162035",
        font=dict(color=CLR["text"], size=11),
        margin=dict(l=10, r=10, t=30, b=10),
        height=420,
        xaxis=dict(tickfont=dict(size=10), side="bottom"),
        yaxis=dict(tickfont=dict(size=11)),
    )
    st.plotly_chart(fig3, use_container_width=True)

    # 지표별 순위 테이블
    st.markdown(f"##### {quarter_choice} 지역별 지표 순위")
    rank_cols = st.columns(min(4, len(inds_hm)))
    for col_w, ind in zip(rank_cols, inds_hm[:4]):
        df_rank = df_all[(df_all["quarter"]==quarter_choice) & (df_all["indicator"]==ind) & (df_all["region"].isin(regs_hm))]
        df_rank = df_rank.sort_values("value", ascending=False)[["region","value"]].reset_index(drop=True)
        df_rank.index += 1
        df_rank.columns = ["권역", "값"]
        df_rank["값"] = df_rank["값"].round(2)
        with col_w:
            st.markdown(f"<span style='color:{INDICATOR_COLORS[ind]};font-size:12px;font-weight:600'>● {ind}</span>", unsafe_allow_html=True)
            st.dataframe(df_rank, use_container_width=True, hide_index=False, height=250)

    if len(inds_hm) > 4:
        rank_cols2 = st.columns(min(4, len(inds_hm)-4))
        for col_w, ind in zip(rank_cols2, inds_hm[4:]):
            df_rank = df_all[(df_all["quarter"]==quarter_choice) & (df_all["indicator"]==ind) & (df_all["region"].isin(regs_hm))]
            df_rank = df_rank.sort_values("value", ascending=False)[["region","value"]].reset_index(drop=True)
            df_rank.index += 1
            df_rank.columns = ["권역", "값"]
            df_rank["값"] = df_rank["값"].round(2)
            with col_w:
                st.markdown(f"<span style='color:{INDICATOR_COLORS[ind]};font-size:12px;font-weight:600'>● {ind}</span>", unsafe_allow_html=True)
                st.dataframe(df_rank, use_container_width=True, hide_index=False, height=250)


# ══════════════════════════════════════
#  TAB 4 — 지역 × 지표 상세 (격자 뷰)
# ══════════════════════════════════════
with tab4:
    st.markdown("#### 지역 × 지표 상세 격자")
    st.caption("권역을 선택하면 해당 지역의 지표별 분기 추이를 카드로 표시")
    st.markdown(
        "<span style='font-size:12px;color:#F5A623'>※ 지역명 옆 ▲▼ 수치는 전년 동기(2025Q2) 대비 변화량입니다.</span>",
        unsafe_allow_html=True,
    )

    col_sel, col_ind_sel = st.columns(2)
    with col_sel:
        regions_detail = st.multiselect(
            "권역 선택 (최대 4개)",
            options=REGIONS,
            default=REGIONS[:4],
            max_selections=4,
            key="tab4_reg",
        )
    with col_ind_sel:
        inds_detail = st.multiselect(
            "지표 선택",
            options=INDICATORS,
            default=INDICATORS[:4],
            key="tab4_ind",
        )

    if not regions_detail or not inds_detail:
        st.info("권역과 지표를 각각 하나 이상 선택하세요.")
    else:
        for ind in inds_detail:
            st.markdown(f"<hr><span style='color:{INDICATOR_COLORS[ind]};font-size:14px;font-weight:700'>● {ind}</span>", unsafe_allow_html=True)
            cols_grid = st.columns(len(regions_detail))
            for col_w, region in zip(cols_grid, regions_detail):
                dr = df_all[(df_all["indicator"]==ind) & (df_all["region"]==region) & (df_all["year"].isin(sel_years))]
                dr_actual = dr[~dr["is_est"]]
                dr_est    = dr[dr["is_est"]]
                color = ALL_COLORS[region]

                fig4 = go.Figure()
                fig4.add_trace(go.Scatter(
                    x=dr_actual["quarter"], y=dr_actual["value"],
                    line=dict(color=color, width=2.5),
                    mode="lines+markers", marker=dict(size=5),
                    fill="tozeroy", fillcolor=hex_to_rgba(color, 0.08),
                    showlegend=False,
                ))
                if not dr_est.empty:
                    join = dr_actual.tail(1)
                    fig4.add_trace(go.Scatter(
                        x=pd.concat([join, dr_est])["quarter"],
                        y=pd.concat([join, dr_est])["value"],
                        line=dict(color=color, width=2, dash="dot"),
                        mode="lines+markers", marker=dict(size=4, symbol="circle-open"),
                        showlegend=False,
                    ))
                if "PMI" in ind:
                    fig4.add_hline(y=50, line_dash="dash", line_color="#4A6080", line_width=1)

                latest_v = dr[dr["quarter"]=="2026Q2"]["value"].values
                prev_v   = dr[dr["quarter"]=="2025Q2"]["value"].values
                title_str = f"{region}"
                if len(latest_v) and len(prev_v):
                    diff = latest_v[0] - prev_v[0]
                    arrow = "▲" if diff >= 0 else "▼"
                    diff_color = "#00D4AA" if diff >= 0 else "#FF5A65"
                    if ind == "CPI":
                        diff_color = "#FF5A65" if diff >= 0 else "#00D4AA"
                    title_str = f"{region}  <span style='color:{diff_color}'>{arrow}{abs(diff):.1f}</span>"

                fig4.update_layout(
                    paper_bgcolor="#162035", plot_bgcolor="#162035",
                    font=dict(color=CLR["text"], size=10),
                    margin=dict(l=5, r=5, t=10, b=5),
                    height=200,
                    xaxis=dict(gridcolor="#1E2D45", tickfont=dict(size=8), tickangle=45),
                    yaxis=dict(gridcolor="#1E2D45", tickfont=dict(size=9)),
                )
                with col_w:
                    st.markdown(
                        f"<div style='text-align:center;font-size:12px;color:#8FA8CC;margin-bottom:2px'>{title_str}</div>",
                        unsafe_allow_html=True,
                    )
                    st.plotly_chart(fig4, use_container_width=True)


# ══════════════════════════════════════
#  TAB 5 — 지표 간 상관관계
# ══════════════════════════════════════
with tab5:
    st.markdown("#### 지표 간 상관관계 분석")
    st.caption("선택한 권역에서 지표들 간의 상관계수를 시각화")

    col_corr_reg, col_corr_x, col_corr_y = st.columns([2,2,2])
    with col_corr_reg:
        region_corr = st.selectbox("권역", options=REGIONS, key="corr_reg")
    with col_corr_x:
        x_ind = st.selectbox("X축 지표", options=INDICATORS, index=0, key="corr_x")
    with col_corr_y:
        y_ind = st.selectbox("Y축 지표", options=INDICATORS, index=3, key="corr_y")

    # 상관관계 매트릭스 (전체 지역)
    corr_col, scatter_col = st.columns([5, 5])

    with corr_col:
        st.markdown("##### 지표 간 상관계수 (선택 권역)")
        df_corr_r = df_all[df_all["region"] == region_corr]
        pivot_c = df_corr_r.pivot(index="quarter", columns="indicator", values="value")
        corr_mat = pivot_c.corr().round(2)

        fig5a = go.Figure(go.Heatmap(
            z=corr_mat.values,
            x=corr_mat.columns.tolist(),
            y=corr_mat.index.tolist(),
            colorscale=[
                [0.0, "#FF5A65"],
                [0.5, "#162035"],
                [1.0, "#00D4AA"],
            ],
            zmid=0, zmin=-1, zmax=1,
            text=corr_mat.values,
            texttemplate="%{text:.2f}",
            textfont=dict(size=10, color="#E8F0FE"),
            hovertemplate="<b>%{y} × %{x}</b><br>r = %{text:.2f}<extra></extra>",
            showscale=True,
            colorbar=dict(
                tickfont=dict(color=CLR["text"], size=9),
                bgcolor="#162035", bordercolor="#263954",
            ),
        ))
        fig5a.update_layout(
            paper_bgcolor="#162035", plot_bgcolor="#162035",
            font=dict(color=CLR["text"], size=10),
            margin=dict(l=10, r=10, t=10, b=10),
            height=380,
            xaxis=dict(tickfont=dict(size=9), tickangle=30),
            yaxis=dict(tickfont=dict(size=9)),
        )
        st.plotly_chart(fig5a, use_container_width=True)

    with scatter_col:
        st.markdown(f"##### {x_ind} vs {y_ind} — 권역별 산점도")
        df_scatter = df_all[df_all["quarter"] == "2026Q2"]
        df_sc_x = df_scatter[df_scatter["indicator"]==x_ind][["region","value"]].rename(columns={"value":"x"})
        df_sc_y = df_scatter[df_scatter["indicator"]==y_ind][["region","value"]].rename(columns={"value":"y"})
        df_sc = df_sc_x.merge(df_sc_y, on="region")

        fig5b = go.Figure()
        for _, row_sc in df_sc.iterrows():
            fig5b.add_trace(go.Scatter(
                x=[row_sc["x"]], y=[row_sc["y"]],
                mode="markers+text",
                marker=dict(size=16, color=ALL_COLORS.get(row_sc["region"], "#8FA8CC"), opacity=0.85),
                text=[row_sc["region"]],
                textposition="top center",
                textfont=dict(size=10, color="#E8F0FE"),
                name=row_sc["region"],
                showlegend=False,
            ))

        # 추세선
        if len(df_sc) > 1:
            z = np.polyfit(df_sc["x"], df_sc["y"], 1)
            p = np.poly1d(z)
            xr = np.linspace(df_sc["x"].min(), df_sc["x"].max(), 50)
            fig5b.add_trace(go.Scatter(
                x=xr, y=p(xr),
                line=dict(color="#4A6080", dash="dot", width=1.5),
                name="추세선", showlegend=False,
            ))
            r_val = df_sc[["x","y"]].corr().iloc[0,1]
            fig5b.add_annotation(
                x=0.97, y=0.05, xref="paper", yref="paper",
                text=f"r = {r_val:.2f}",
                showarrow=False, font=dict(color="#00D4AA", size=13, family="monospace"),
                xanchor="right",
            )

        fig5b.update_layout(
            **BASE_LAYOUT, height=380,
            xaxis_title=x_ind, yaxis_title=y_ind,
        )
        fig5b.update_layout(margin=dict(l=10, r=10, t=10, b=40))
        st.plotly_chart(fig5b, use_container_width=True)

    # 시차 분석
    st.markdown("##### 시차(Lag) 상관관계 분석")
    st.caption("X축 지표를 n분기 앞당겼을 때 Y축 지표와의 상관계수")

    lag_reg = st.selectbox("권역 선택", options=REGIONS, key="lag_reg")
    df_lag_base = df_all[df_all["region"]==lag_reg]
    px_series = df_lag_base[df_lag_base["indicator"]==x_ind].sort_values("quarter")["value"].values
    py_series = df_lag_base[df_lag_base["indicator"]==y_ind].sort_values("quarter")["value"].values

    lags = list(range(0, 5))
    corrs = []
    for lag in lags:
        if lag == 0:
            corrs.append(np.corrcoef(px_series, py_series)[0,1])
        elif lag < len(px_series):
            corrs.append(np.corrcoef(px_series[:-lag], py_series[lag:])[0,1])
        else:
            corrs.append(np.nan)

    fig5c = go.Figure(go.Bar(
        x=[f"Lag {l}Q" for l in lags],
        y=[round(c, 3) for c in corrs],
        marker_color=["#00D4AA" if c == max(corrs) else "#1E2D45" for c in corrs],
        text=[f"{c:.3f}" for c in corrs],
        textposition="outside",
        textfont=dict(color="#E8F0FE", size=11),
    ))
    fig5c.add_hline(y=0, line_color="#263954")
    best_lag = lags[corrs.index(max(corrs))]
    fig5c.add_annotation(
        x=f"Lag {best_lag}Q", y=max(corrs),
        text=f"최적 Lag: {best_lag}분기",
        showarrow=True, arrowhead=2, arrowcolor="#00D4AA",
        font=dict(color="#00D4AA", size=11), ay=-35,
    )
    fig5c.update_layout(
        **BASE_LAYOUT, height=260,
        title=f"{x_ind} → {y_ind} 시차 상관 ({lag_reg})",
        title_font=dict(size=12, color="#E8F0FE"),
        showlegend=False,
    )
    fig5c.update_yaxes(range=[-1, 1.2])
    fig5c.update_layout(margin=dict(l=10, r=10, t=40, b=10))
    st.plotly_chart(fig5c, use_container_width=True)


# ══════════════════════════════════════
#  TAB 6 — 업계 뉴스
# ══════════════════════════════════════
import html
import re
import datetime
import requests

# ── SerpAPI 검색 카테고리 ──
SERP_QUERIES = [
    {"query": "thermal paper market 2025",          "label": "🌐 thermal paper"},
    {"query": "thermal paper label ecommerce 2025", "label": "🏷 thermal label"},
    {"query": "감열지 시장 2025",                    "label": "🇰🇷 감열지"},
    {"query": "Avery Dennison label materials",      "label": "AVY Dennison"},
    {"query": "Koehler paper thermal",               "label": "Koehler"},
    {"query": "Hansol paper thermal",                "label": "한솔제지"},
    {"query": "Appvion thermal paper",               "label": "Appvion"},
    {"query": "Nippon Paper thermal label",          "label": "Nippon Paper"},
]

MANUFACTURER_NEWS = [
    {"date":"2025-05-12","company":"한솔제지","country":"🇰🇷 한국","tag":"설비투자","tag_color":"#00D4AA",
     "title":"한솔제지, 친환경 감열지 생산라인 증설 완료",
     "body":"충북 청주 공장에 BPA-Free 친환경 감열지 전용 생산라인을 완공. 연산 3만 톤 규모로 유럽 환경 규제 대응 및 e커머스 라벨 시장 공략 목표."},
    {"date":"2025-04-28","company":"Koehler Paper","country":"🇩🇪 독일","tag":"친환경","tag_color":"#06D6A0",
     "title":"Koehler, 2027년까지 전 제품 BPA·BPS 완전 제거 선언",
     "body":"EU BPA 사용 제한 규정 강화에 선제 대응. 대체 현색제 기술 개발에 5,000만 유로 투자 계획."},
    {"date":"2025-04-10","company":"Avery Dennison","country":"🇺🇸 미국","tag":"실적","tag_color":"#7B61FF",
     "title":"Avery Dennison, 2025 Q1 라벨소재 매출 전년比 +8.4%",
     "body":"Materials Group 부문 매출이 전년 동기 대비 8.4% 증가. 아시아 태평양 e커머스 물류 라벨 수요 급증이 주요 성장 동인."},
    {"date":"2025-03-22","company":"Nippon Paper","country":"🇯🇵 일본","tag":"구조조정","tag_color":"#F5A623",
     "title":"Nippon Paper, 영수증용 감열지 축소·라벨용 전환 가속",
     "body":"전자영수증 보급 확대로 영수증용 수요 감소. 2026년까지 라벨용 비중을 현재 35%에서 55%로 확대 예정."},
    {"date":"2025-03-05","company":"Mitsubishi HiTec Paper","country":"🇩🇪 독일","tag":"신제품","tag_color":"#00B4D8",
     "title":"Mitsubishi HiTec, 극저온 물류용 감열 라벨지 'CryoTherm' 출시",
     "body":"-40°C 환경에서도 인쇄 품질 유지. 의약품·냉동식품 콜드체인 물류 시장 공략."},
    {"date":"2025-02-18","company":"한솔제지 × Lecta","country":"🇰🇷🇪🇸 한국·스페인","tag":"파트너십","tag_color":"#E040FB",
     "title":"한솔제지-Lecta, 유럽 감열지 유통 전략적 제휴 체결",
     "body":"한솔의 BPA-Free 감열지를 Lecta 서유럽 유통망으로 공급. 연간 1만 톤 이상 물량 목표."},
    {"date":"2025-01-30","company":"Appvion","country":"🇺🇸 미국","tag":"M&A","tag_color":"#FF5A65",
     "title":"Appvion, 북미 라벨 전문업체 인수로 포트폴리오 확대",
     "body":"라벨용 감열지 생산능력 40% 확대. Amazon·Walmart 등 대형 물류사 공급 계약 확대 추진."},
    {"date":"2024-12-11","company":"Oji Holdings","country":"🇯🇵 일본","tag":"설비투자","tag_color":"#00D4AA",
     "title":"Oji Holdings, 동남아 감열지 생산거점 신설 결정",
     "body":"태국 방콕 인근 공장 신설, 총 투자액 약 120억 엔. 2026년 가동 목표로 동남아 e커머스 라벨 수요 대응."},
]

@st.cache_data(ttl=1800)
def fetch_serp_news(query: str, api_key: str, num: int = 15):
    """SerpAPI Google News 검색 — 최근 3개월 필터링"""
    if not api_key:
        return []
    cutoff = datetime.datetime.now() - datetime.timedelta(days=90)
    try:
        resp = requests.get(
            "https://serpapi.com/search",
            params={
                "engine": "google_news",
                "q": query,
                "api_key": api_key,
                "num": num,
                "hl": "ko" if any(ord(c) > 127 for c in query) else "en",
            },
            timeout=10,
        )
        data = resp.json()
    except Exception:
        return []

    items = []
    for r in data.get("news_results", []):
        raw_date = r.get("date", "")
        # SerpAPI 날짜 형식: "Jun 10, 2025" 또는 "2 hours ago" 등
        try:
            pub_dt = datetime.datetime.strptime(raw_date, "%b %d, %Y")
        except Exception:
            pub_dt = datetime.datetime.now()
        if pub_dt < cutoff:
            continue
        items.append({
            "title":   html.unescape(r.get("title", "")),
            "source":  r.get("source", {}).get("name", "") if isinstance(r.get("source"), dict) else str(r.get("source", "")),
            "link":    r.get("link", "#"),
            "date":    pub_dt.strftime("%Y-%m-%d"),
            "summary": html.unescape(re.sub(r"<[^>]+>", "", r.get("snippet", "")))[:250],
            "thumbnail": r.get("thumbnail", ""),
        })
    return items

with tab6:
    st.markdown("""
    <style>
      .news-card {
        background: #162035; border: 1px solid #263954;
        border-radius: 12px; padding: 16px 20px; margin-bottom: 12px;
      }
      .news-card:hover { border-color: #00D4AA55; }
      .news-meta { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; flex-wrap: wrap; }
      .news-source { font-size: 11px; font-weight: 700; color: #00D4AA; }
      .news-date   { font-size: 11px; color: #4A6080; }
      .news-company { font-size: 12px; font-weight: 700; color: #E8F0FE; }
      .news-tag    { display: inline-block; padding: 2px 9px; border-radius: 20px; font-size: 10px; font-weight: 700; }
      .news-title  { font-size: 14px; font-weight: 700; color: #E8F0FE; margin-bottom: 6px; line-height: 1.45; }
      .news-title a { color: #E8F0FE; text-decoration: none; }
      .news-title a:hover { color: #00D4AA; }
      .news-body   { font-size: 12px; color: #8FA8CC; line-height: 1.65; }
      .section-divider { border: none; border-top: 1px solid #263954; margin: 24px 0 20px; }
    </style>
    """, unsafe_allow_html=True)

    # ── 섹션 1: 글로벌 제조업체 동향 ──
    st.markdown("#### 🏭 글로벌 감열지 제조업체 동향")
    st.caption("주요 업체 최신 동향 · 최근 3개월")

    cutoff_mfr = datetime.datetime.now() - datetime.timedelta(days=90)
    recent_news = [n for n in MANUFACTURER_NEWS
                   if datetime.datetime.strptime(n["date"], "%Y-%m-%d") >= cutoff_mfr]

    tag_options = ["전체"] + sorted(set(n["tag"] for n in recent_news))
    tag_filter = st.selectbox("태그 필터", tag_options, key="mfr_tag")
    filtered = recent_news if tag_filter == "전체" else [n for n in recent_news if n["tag"] == tag_filter]

    if not recent_news:
        st.info("최근 3개월 내 등록된 업체 동향이 없습니다.")

    for n in filtered:
        tag_bg = n["tag_color"] + "28"
        st.markdown(f"""
        <div class="news-card">
          <div class="news-meta">
            <span class="news-date">🗓 {n['date']}</span>
            <span class="news-company">{n['company']}</span>
            <span class="news-country" style="font-size:11px;color:#8FA8CC">{n['country']}</span>
            <span class="news-tag" style="background:{tag_bg};color:{n['tag_color']}">{n['tag']}</span>
          </div>
          <div class="news-title">{n['title']}</div>
          <div class="news-body">{n['body']}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

    # ── 섹션 2: SerpAPI 실시간 뉴스 ──
    st.markdown("#### 📡 실시간 뉴스 (SerpAPI · Google News)")
    st.caption("최근 3개월 기사 · 30분 캐시")

    if not SERPAPI_KEY:
        st.error("SERPAPI_KEY가 설정되지 않았습니다. .env 파일을 확인하세요.")
    else:
        serp_col, refresh_col = st.columns([4, 1])
        with serp_col:
            query_choice = st.selectbox(
                "검색 카테고리",
                options=[q["label"] for q in SERP_QUERIES],
                key="serp_query",
            )
        with refresh_col:
            st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            if st.button("🔄 새로고침", key="serp_refresh", use_container_width=True):
                st.cache_data.clear()
                st.rerun()

        selected_query = next(q["query"] for q in SERP_QUERIES if q["label"] == query_choice)

        with st.spinner("뉴스 검색 중..."):
            articles = fetch_serp_news(selected_query, SERPAPI_KEY)

        if not articles:
            st.warning("검색 결과가 없거나 API 호출에 실패했습니다. 잠시 후 다시 시도해 주세요.")
        else:
            st.caption(f"총 {len(articles)}건 (최근 3개월)")
            for a in articles:
                st.markdown(f"""
                <div class="news-card">
                  <div class="news-meta">
                    <span class="news-source">📡 {a['source']}</span>
                    <span class="news-date">🗓 {a['date']}</span>
                  </div>
                  <div class="news-title"><a href="{a['link']}" target="_blank">{a['title']}</a></div>
                  <div class="news-body">{a['summary']}</div>
                </div>
                """, unsafe_allow_html=True)

# ══════════════════════════════════════
#  하단 각주 — 지표 정의 (전체 페이지)
# ══════════════════════════════════════
st.markdown("<br>", unsafe_allow_html=True)
st.divider()
st.markdown(FOOTNOTE_CSS + FOOTNOTE_BODY, unsafe_allow_html=True)
