from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import statsmodels.formula.api as smf
from scipy import stats as scipy_stats
import streamlit as st

st.set_page_config(page_title="올림픽 개최국 효과", page_icon="🏅", layout="wide")

HERE = Path(__file__).parent
SEASON_KO = {"Summer": "하계", "Winter": "동계"}
SEASON_EN = {ko: en for en, ko in SEASON_KO.items()}
NO_FOCUS = "(없음)"
SEASON_COLORS = {"하계": "#D55E00", "동계": "#0072B2"}  # 색맹 안전 두 색
BOYCOTT = {(1980, "Summer"), (1984, "Summer")}
INK = "#7B61FF"                    # 주 선·강조 표식 (보라: 하계 주황·동계 파랑과 구분)
MUTED = "#8A8F98"                  # 기준선·오차 막대·지시선
EDGE = "#FFFFFF"                   # 점 테두리
LABEL_BG = "rgba(128,128,128,0.22)" 
LOG_TICKS = [0.5, 0.7, 1, 1.5, 2, 3, 5, 10, 20]     # 배수 축 (차트 ①·②)
SHARE_TICKS = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50]  # 점유율 축 (차트 ④)
CHART_H, MARGIN_T, MARGIN_B = 560, 60, 70
PLOT_PX = CHART_H - MARGIN_T - MARGIN_B   # 그림 영역 높이(px). 가로가 더 좁으면 ④ 정사각형이 줄어듦
# 출전하지 않은 대회: 0%(실력)가 아니라 '자료 없음'으로 처리해 평소 수준 평균에서 뺀다
ABSENT = {
    (1920, "Summer"): ["GER"],                                         # 1차 대전 패전국 초청 제외
    (1924, "Summer"): ["GER"], (1924, "Winter"): ["GER"],
    (1948, "Summer"): ["GER", "JPN"], (1948, "Winter"): ["GER", "JPN"],  # 2차 대전 패전국 초청 제외
    (1980, "Summer"): ["USA", "GER", "CAN", "JPN", "KOR", "NOR", "CHN"],  # 모스크바 보이콧
    (1984, "Summer"): ["RUS"],                                         # LA 보이콧(소련)
    (2024, "Summer"): ["RUS"],                                         # 러시아 출전 정지
    (2026, "Winter"): ["RUS"],                                         # 러시아 출전 정지
}
# 아직 열리지 않은 개최 확정 대회 (hosts.csv에는 이미 열린 대회만 있음)
UPCOMING = [
    (2028, "Summer", "로스앤젤레스", "USA", "미국"),
    (2030, "Winter", "프렌치 알프스", "FRA", "프랑스"),
    (2032, "Summer", "브리즈번", "AUS", "호주"),
    (2034, "Winter", "솔트레이크시티", "USA", "미국"),
]
PRED_LEVEL = 0.80
GDP_LAST = 2022     # GDP 자료(Maddison Project, OWID)의 마지막 연도
REL_YEARS = range(-6, 5)   # 연 단위 참고 차트: 개최 6년 전 ~ 4년 뒤 (유치 결정 ~ 개최 7년 전)
REL_Q = range(-8, 9)       # 분기 차트: 개최 분기 기준 8분기(2년) 전 ~ 8분기 뒤
# OECD 분기 국민계정의 나라 코드 (중국·러시아·유고슬라비아는 이 자료에 없음)
QNA_ISO = {"GBR": "GBR", "FIN": "FIN", "AUS": "AUS", "ITA": "ITA", "JPN": "JPN", "MEX": "MEX", "GER": "DEU", "CAN": "CAN",
           "USA": "USA", "KOR": "KOR", "ESP": "ESP", "GRE": "GRC", "BRA": "BRA", "FRA": "FRA", "SUI": "CHE", "NOR": "NOR", "AUT": "AUT"}
# 개최 분기: 하계 3분기, 동계 1분기가 기본. 예외는 실제 개최 시기 (도쿄 2020은 2021년 7~8월에 열림)
GAMES_Q = {(1956, "Summer"): (1956, 4), (1964, "Summer"): (1964, 4), (1968, "Summer"): (1968, 4), (2020, "Summer"): (2021, 3)}
QNA_LABEL = {"GDP": "gdp", "가계 소비": "hh"}
MEDAL_COLORS = {"금": "#C9A227", "은": "#9EA3A8", "동": "#A66A3F"}
SPORT_KO = {
    "Aeronautics": "항공", "Alpine Skiing": "알파인 스키", "Alpinism": "알피니즘(등반)", "Archery": "양궁",
    "Art Competitions": "예술 경연", "Athletics": "육상", "Badminton": "배드민턴", "Baseball": "야구",
    "Basketball": "농구", "Basque Pelota": "바스크 펠로타", "Biathlon": "바이애슬론", "Bobsleigh": "봅슬레이",
    "Boxing": "복싱", "Breaking": "브레이킹", "Canoeing": "카누", "Cricket": "크리켓", "Croquet": "크로케",
    "Cross Country Skiing": "크로스컨트리 스키", "Curling": "컬링", "Cycling": "사이클", "Diving": "다이빙",
    "Equestrianism": "승마", "Fencing": "펜싱", "Figure Skating": "피겨 스케이팅", "Football": "축구",
    "Freestyle Skiing": "프리스타일 스키", "Golf": "골프", "Gymnastics": "체조", "Handball": "핸드볼",
    "Hockey": "하키", "Ice Hockey": "아이스하키", "Jeu De Paume": "죄 드 폼", "Judo": "유도", "Karate": "가라테",
    "Lacrosse": "라크로스", "Luge": "루지", "Military Ski Patrol": "군사 정찰 스키", "Modern Pentathlon": "근대 5종",
    "Motorboating": "모터보트", "Nordic Combined": "노르딕 복합", "Polo": "폴로", "Racquets": "라켓",
    "Roque": "로크", "Rowing": "조정", "Rugby": "럭비", "Rugby Sevens": "7인제 럭비", "Sailing": "요트",
    "Shooting": "사격", "Short Track Speed Skating": "쇼트트랙", "Skateboarding": "스케이트보드",
    "Skeleton": "스켈레톤", "Ski Jumping": "스키점프", "Ski Mountaineering": "산악스키", "Snowboarding": "스노보드",
    "Softball": "소프트볼", "Speed Skating": "스피드 스케이팅", "Sport Climbing": "스포츠클라이밍",
    "Surfing": "서핑", "Swimming": "수영", "Synchronized Swimming": "아티스틱 스위밍", "Table Tennis": "탁구",
    "Taekwondo": "태권도", "Tennis": "테니스", "Triathlon": "트라이애슬론", "Tug-Of-War": "줄다리기",
    "Volleyball": "배구", "Water Polo": "수구", "Weightlifting": "역도", "Wrestling": "레슬링",
}   # 예측구간 수준: 한 나라 한 대회의 예측이라 폭이 넓어 80%를 쓴다

# ── 0. 화면 단계와 애니메이션 (CSS) ──────────────────────────
# 단계마다 st.container(key="step-…")를 쓰면 Streamlit이 'st-key-step-…' 클래스를 붙인다 → 한 화면 높이로 만든다.
# 애니메이션: 첫 화면은 열릴 때 차례로 떠오르고, 그 아래는 스크롤해서 화면에 들어올 때 제목·차트·카드만 떠오른다.
# 스크롤 연동(animation-timeline)을 지원하지 않는 브라우저는 애니메이션 없이 그대로 보이고,
# '동작 줄이기'를 켠 사용자에게는 모두 끈다.
st.html(f"""
<style>
:root {{ --ink: {INK}; --muted: {MUTED}; --ease: cubic-bezier(.2,.7,.2,1); }}
[data-testid="stMainBlockContainer"] {{ padding-top: 1rem; padding-bottom: 2rem; }}
/* 한글을 낱말 중간에서 줄바꿈하지 않음 (Streamlit이 글자 요소마다 break-word를 직접 걸어 두어 요소에 덮어씀) */
:is([data-testid="stMarkdownContainer"], [data-testid="stHeading"], [data-testid="stCaptionContainer"],
    [data-testid="stMetric"], [data-testid="stWidgetLabel"]) :is(p, li, h1, h2, h3, h4, span, label, div) {{
  word-break: keep-all !important; overflow-wrap: anywhere; }}

[class*="st-key-step-"] {{ min-height: calc(100vh - 3.75rem); justify-content: center; padding: 3rem 0; }}
[class*="st-key-step-"]:not(.st-key-step-hero) {{ border-top: 1px solid rgba(128,128,128,.2); }}
.eyebrow {{ color: var(--ink); font-weight: 700; font-size: .85rem; letter-spacing: .08em; margin: 0 0 -.75rem; }}

.hero-eyebrow {{ color: var(--ink); font-weight: 700; letter-spacing: .12em; font-size: .9rem; margin: 0; }}
.hero-title {{ font-size: clamp(2.4rem, 6vw, 4.2rem) !important; line-height: 1.15 !important;
              font-weight: 800 !important; padding: .4rem 0 1rem !important; }}
.hero-lead {{ font-size: 1.2rem; line-height: 1.7; max-width: 46rem; margin: 0; }}
.scroll-hint {{ display: flex; flex-direction: column; align-items: center; gap: .25rem;
               margin-top: 2.5rem; color: var(--muted); font-size: .9rem; }}
.scroll-hint span {{ font-size: 1.5rem; animation: bob 1.8s ease-in-out infinite; }}
.st-key-step-hero > * {{ animation: rise .8s var(--ease) both; }}
.st-key-step-hero > *:nth-child(2) {{ animation-delay: .12s; }}
.st-key-step-hero > *:nth-child(3) {{ animation-delay: .24s; }}
.st-key-step-hero > *:nth-child(4) {{ animation-delay: .36s; }}
.st-key-step-hero > *:nth-child(5) {{ animation-delay: .48s; }}
.st-key-step-hero > *:nth-child(n+6) {{ animation-delay: .7s; }}

.finding-num {{ font-size: 2.2rem; font-weight: 800; color: var(--ink); line-height: 1; margin: 0; }}
[class*="st-key-finding-"] {{ border-left: 4px solid var(--ink) !important; }}

@keyframes rise {{ from {{ opacity: 0; transform: translateY(28px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes rise-scale {{ from {{ opacity: 0; transform: translateY(40px) scale(.97); }} to {{ opacity: 1; transform: none; }} }}
@keyframes bob {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(7px); }} }}
@keyframes fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}

@supports (animation-timeline: view()) {{
  /* 차트 상자가 떠오른 뒤, 그 안의 점·선·막대가 이어서 서서히 나타남 */
  [data-testid="stPlotlyChart"] {{ view-timeline-name: --chart; }}
  [data-testid="stPlotlyChart"] :is(.scatterlayer, .barlayer) {{
    animation: fade linear both; animation-timeline: --chart; animation-range: entry 60% cover 40%;
  }}
  [class*="st-key-step-"]:not(.st-key-step-hero) :is(h2, .eyebrow),
  [data-testid="stMetric"], [class*="st-key-finding-"] {{
    animation: rise linear both; animation-timeline: view(); animation-range: entry 0% cover 22%;
  }}
  [data-testid="stPlotlyChart"] {{
    animation: rise-scale linear both; animation-timeline: view(); animation-range: entry 0% cover 28%;
  }}
  /* 옆으로 놓인 카드는 조금씩 늦게 → 왼쪽부터 차례로 떠오름 */
  [data-testid="stColumn"]:nth-child(2) :is([data-testid="stMetric"], [class*="st-key-finding-"]) {{ animation-range: entry 6% cover 28%; }}
  [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] {{ animation-range: entry 12% cover 34%; }}
  [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {{ animation-range: entry 18% cover 40%; }}
}}
@media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ animation: none !important; }} }}
</style>
""")


def step_head(eyebrow, title):
    """단계 제목: 작은 안내 문구 + 큰 제목 (제목 옆 링크 아이콘은 뺌)."""
    st.markdown(f"<p class='eyebrow'>{eyebrow}</p>", unsafe_allow_html=True)
    st.header(title, anchor=False)


def finish_layout(fig, height=CHART_H, legend=True):
    """차트 공통: 높이·여백 고정, 범례는 그림 위 가로 한 줄."""
    fig.update_layout(height=height, margin=dict(t=MARGIN_T, b=MARGIN_B))
    if legend:
        fig.update_layout(legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom", title=None))
    if fig.layout.annotations and any(a.yref == "paper" and a.y == 1 for a in fig.layout.annotations):
        # 칸 제목(subplot_titles)이 그림 바로 위를 차지하므로, 범례는 그림 전체의 맨 위로 올리고 여백을 넓힌다
        fig.update_layout(margin=dict(t=MARGIN_T + 10),
                          legend=dict(yref="container", y=1, yanchor="top", x=0, xanchor="left"))
    return fig


# ── 1. 자료와 캐시 ───────────────────────────────────────────
@st.cache_data
def load_data():
    medals = pd.read_csv(HERE / "medals.csv", encoding="utf-8-sig")
    hosts = pd.read_csv(HERE / "hosts.csv", encoding="utf-8-sig")
    return medals, hosts


@st.cache_data
def load_extra():
    """경제 자료(gdp.csv, qna.csv)와 종목별 메달(sport_medals.csv)."""
    gdp = pd.read_csv(HERE / "gdp.csv", encoding="utf-8-sig")
    sport = pd.read_csv(HERE / "sport_medals.csv", encoding="utf-8-sig")
    qna = pd.read_csv(HERE / "qna.csv", encoding="utf-8-sig")
    return gdp, sport, qna


@st.cache_data
def gdp_table(gdp):
    """나라·연도별 1인당 GDP와 실질 GDP 성장률(%), 세계 성장률을 뺀 초과 성장률(%p)."""
    g = gdp.sort_values(["team", "year"]).copy()
    g["growth"] = g.groupby("team")["gdp"].pct_change() * 100
    g.loc[g.groupby("team")["year"].diff() != 1, "growth"] = np.nan       # 연도가 끊긴 곳은 성장률을 만들지 않음
    world = g[g["team"] == "WORLD"].set_index("year")["growth"]
    g = g[g["team"] != "WORLD"].copy()
    g["world_growth"] = g["year"].map(world)
    g["excess"] = g["growth"] - g["world_growth"]
    g["gdppc"] = g["gdp"] / g["population"]
    return g


@st.cache_data
def qna_wide(qna):
    """지표별 (분기 번호 × 나라) 실질 물량지수 표. 분기 번호 = 연도 × 4 + 분기 − 1."""
    q = qna.copy()
    q["t"] = q["quarter"].str[:4].astype(int) * 4 + q["quarter"].str[-1].astype(int) - 1
    return {ind: g.pivot(index="t", columns="iso", values="value") for ind, g in q.groupby("indicator")}


def games_t(year, season_en):
    """개최 분기를 연속된 분기 번호로 (연도 × 4 + 분기 − 1)."""
    y, qq = GAMES_Q.get((year, season_en), (year, 1 if season_en == "Winter" else 3))
    return y * 4 + qq - 1


def event_stats(rows, col, rel_col):
    """상대 시점별 평균과 95% 신뢰구간(t 분포)."""
    s = rows.groupby(rel_col)[col].agg(["mean", "std", "count"]).reset_index()
    s["ci"] = np.where(s["count"] > 1, scipy_stats.t.ppf(0.975, (s["count"] - 1).clip(lower=1)) * s["std"] / np.sqrt(s["count"]), 0)
    return s


@st.cache_data
def share_table(medals, hosts, col):
    """대회마다 나라별 메달 점유율(%). 출전했는데 메달이 없으면 0, 불참이면 빈 값(NaN)."""
    held = hosts[["year", "season"]]
    total = medals.groupby(["year", "season"])[col].sum().rename("all")
    m = medals.merge(total, on=["year", "season"])
    m["share"] = m[col] / m["all"] * 100
    teams = hosts["team"].unique()
    grid = held.merge(pd.DataFrame({"team": teams}), how="cross")
    out = grid.merge(m[["year", "season", "team", col, "share"]], on=["year", "season", "team"], how="left")
    out = out.fillna({col: 0, "share": 0.0})
    for (y, season), teams_out in ABSENT.items():
        hit = (out["year"] == y) & (out["season"] == season) & out["team"].isin(teams_out)
        out.loc[hit, [col, "share"]] = np.nan
    return out


@st.cache_data
def host_effects(shares, hosts, k, drop_boycott):
    """개최 대회 점유율과 '평소 수준'(같은 계절 직전 k개 + 직후 k개 대회 평균)을 비교."""
    h = hosts.copy()
    if drop_boycott:
        h = h[[(y, s) not in BOYCOTT for y, s in zip(h["year"], h["season"])]]
    s = shares.set_index(["year", "season", "team"])["share"]
    rows = []
    for season, g in h.groupby("season"):
        years = sorted(g["year"])
        for _, r in g.iterrows():
            i = years.index(r["year"])
            before, after = years[max(0, i - k):i], years[i + 1:i + 1 + k]
            b_vals = [s[(y, season, r["team"])] for y in before]
            a_vals = [s[(y, season, r["team"])] for y in after]
            b_vals = [v for v in b_vals if pd.notna(v)]      # 불참 대회는 평균에서 뺌
            a_vals = [v for v in a_vals if pd.notna(v)]
            base = b_vals + a_vals
            rows.append({
                "year": r["year"], "season": SEASON_KO[season], "city": r["city"],
                "team": r["team"], "country_ko": r["country_ko"],
                "host_share": s[(r["year"], season, r["team"])],
                "base_share": np.mean(base) if base else np.nan,
                "n_before": len(b_vals), "n_after": len(a_vals),
            })
    e = pd.DataFrame(rows)
    e["diff"] = e["host_share"] - e["base_share"]
    e["ratio"] = np.where(e["base_share"] > 0, e["host_share"] / e["base_share"], np.nan)
    e["label"] = e["year"].astype(str) + " " + e["city"] + " · " + e["country_ko"]
    return e


# 다시 읽기 버튼은 자료를 읽기 전에 처리해야 바로 반영된다. 사이드바에서는 다른 위젯 아래에 보이도록 자리를 먼저 잡아 둔다.
controls = st.sidebar.container()
if st.sidebar.button("CSV 다시 읽기", help="medals.csv·hosts.csv를 고친 뒤 누르면 캐시를 비우고 새로 읽습니다."):
    st.cache_data.clear()
medals, hosts = load_data()
gdp_raw, sport_medals, qna_raw = load_extra()

# ── 2. 위젯 ─────────────────────────────────────────────────
with controls:
    st.header("조건 고르기")
    years = st.slider("기간 (개최 연도)", 1896, 2026, (1948, 2026), step=2)
    season_pick = st.selectbox("대회 종류", ["하계 + 동계", "하계", "동계"])
    medal_pick = st.selectbox("메달 기준", ["전체 메달", "금메달"])
    col = "total" if medal_pick == "전체 메달" else "gold"
    k = st.slider("‘평소 수준’으로 쓸 앞뒤 대회 수", 1, 3, 2,
                  help="2이면 직전 2개 + 직후 2개 대회 점유율의 평균과 비교합니다.")
    drop_boycott = st.checkbox("보이콧 대회(1980 모스크바·1984 LA) 빼기", value=False,
                               help="두 대회를 개최 대회와 비교 대상 모두에서 뺍니다. 경쟁국이 빠져 개최국 점유율이 부풀었을 수 있기 때문입니다.")
    country_names = sorted(hosts["country_ko"].unique())
    focus = st.selectbox("중심 국가", [NO_FOCUS] + country_names, index=1 + country_names.index("대한민국"),
                         help="‘(없음)’을 고르면 차트 ①이 전체 개최 대회의 연도별 효과로 바뀝니다.")
    has_focus = focus != NO_FOCUS
    effect_view = st.selectbox("효과 표시 방식", ["배수 (개최 ÷ 평소)", "차이 (개최 − 평소, %p)"],
                               help="중심 국가를 ‘(없음)’으로 고르면 차트 ①(연도별 개최국 효과)에도 같은 방식이 적용됩니다.")

# ── 3. 첫 화면: 제목·질문·출처·집계 기준 ─────────────────────
with st.container(key="step-hero"):
    st.markdown("<p class='hero-eyebrow'>OLYMPIC HOST EFFECT · 1896–2026</p>", unsafe_allow_html=True)
    st.markdown("<h1 class='hero-title'>올림픽 개최국효과<br>메달 획득과 경제 중심으로.</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p class='hero-lead'>올림픽을 개최한 국가의 메달획득수와 경제성장률은 어떻게 변할까? ",
        unsafe_allow_html=True,
    )
    st.caption(
        "출처: 메달 — GitHub moderndive/olympicAthletes (CC BY 4.0, 원자료 Olympedia·rgriff23) · 2018년 이후 종목별 메달 — Olympedia·olympics.com · 경제 — OECD 분기 국민계정 · Our World in Data (Maddison Project, CC BY 4.0) · "
        "1896\\~2026년 하계 30회·동계 25회 · "
        "왼쪽 사이드바에서 조건을 바꾸면 아래 모든 화면이 함께 바뀝니다."
    )
    with st.expander("데이터와 집계 기준"):
        st.markdown(
            "**출처**\n"
            "- 메달표: `medal_table_summary.csv` — 대회×국가(NOC)별 금·은·동 수\n"
            "- 대회 정보: `edition_metadata.csv` — 개최 도시, 개최국, 메달 종목 수\n"
            "- 저장소: github.com/moderndive/olympicAthletes 의 `data-raw` 폴더에서 CSV를 직접 내려받음 (라이선스 CC BY 4.0)\n"
            "- 종목별 메달: 1896\\~2016년은 같은 폴더의 `athlete_events_through_2026.csv` (선수 × 세부 종목 단위, 원자료 rgriff23/Olympic_history). "
            "2018·2020·2022·2026년은 Olympedia(olympedia.org) 대회별 종목 메달표, 2024년은 olympics.com 메달 목록(GitHub taniki/paris2024-data, 정리 Tam Kien Duong)\n"
            "- 경제: github.com/owid/co2-data 의 `owid-co2-data.csv` 중 GDP·인구 (Our World in Data, 원자료 Maddison Project Database, CC BY 4.0). "
            "GDP는 2011년 국제달러(구매력 기준) 실질 값\n"
            "- 분기 경제: OECD Data Explorer ‘Quarterly GDP and components - expenditure approach - volume and price indices’ (DF_QNA_EXPENDITURE_INDICES) — "
            "GDP와 가계 최종소비지출, 계절조정 실질 물량지수(2020 = 100). 원본 CSV에서 `data-prep/make_qna.py`로 `qna.csv`를 만듦\n\n"
            "**집계 기준**\n"
            "1. 1906년 중간 대회(IOC 비공인) 제외, 1916·1940·1944년 취소 대회 제외\n"
            "2. 1956년 스톡홀름 승마(호주 검역 문제로 분리 개최)는 1956년 하계에 합치고, 개최국은 호주로 봄\n"
            "3. 나라 계보 통합: 독일 = 독일+서독, 러시아 = 소련+독립국가연합(1992)+러시아+ROC (동독과 중립 선수단은 따로)\n"
            "4. 출전했는데 메달을 못 딴 대회는 점유율 0%. 불참한 대회는 0이 아니라 ‘자료 없음’으로 처리해 평균에서 뺌: "
            "1920·1924·1948년 독일, 1948년 일본(전쟁 패전국으로 초청 제외), 1980 모스크바(미국·서독·캐나다·일본·한국·노르웨이·중국 보이콧), "
            "1984 LA(소련 보이콧), 2024 파리·2026 밀라노(러시아 출전 정지). 메달표에는 메달을 딴 나라만 있으므로, 이 목록 밖의 빈칸은 ‘출전했지만 메달 0개’로 봄\n"
            "5. **평소 수준** = 같은 계절 올림픽 중 직전 k개와 직후 k개 대회의 점유율 평균. 그중 불참한 대회는 빼고 평균 (2024·2026은 직후 대회가 아직 없어 직전 대회만 씀)\n"
            "6. **개최국 효과(배수)** = 개최 대회 점유율 ÷ 평소 수준, **차이** = 개최 대회 점유율 − 평소 수준 (%p)\n"
            "7. **종목별 메달**(sport_medals.csv) = 1896\\~2016년은 선수 단위 원자료에서 (대회, 세부 종목, 나라, 메달)이 같은 기록을 1개로 세어 단체전을 메달 1개로 계산. "
            "2018\\~2026년은 위 종목별 메달표를 그대로 쓰며, 나라별 금·은·동 합계가 공식 메달표와 모두 일치함을 확인함. 나라 계보 통합은 3번과 같음\n"
            "8. **경제**(gdp.csv) = 1인당 GDP = GDP ÷ 인구, 성장률 = 전년 대비 실질 GDP 증가율. "
            "**세계 성장률**은 1950\\~2022년 매년 자료가 있는 140개국 GDP 합계로 계산(2022년 세계 GDP의 97%). 서독은 통일 독일, 소련은 러시아 영역의 GDP로 대신하고, 2023년 이후와 유고슬라비아는 자료 없음으로 뺌\n"
            "9. **분기 경제**(qna.csv) = 대회마다 개최 20\\~9분기 전 로그 실질 수준에 직선 추세를 맞춰 연장하고, 실제 값이 추세에서 벗어난 비율(%)을 구함. "
            "같은 분기 다른 나라(이 자료의 개최국 20개국)의 추세 대비 편차 단순 평균을 빼 세계 경기 변동을 지움. "
            "개최 분기는 하계 3분기, 동계 1분기(1956 멜버른·1964 도쿄·1968 멕시코시티는 4분기, 도쿄 2020은 2021년 3분기). 중국·러시아·유고슬라비아는 자료 없음"
        )
    st.markdown("<div class='scroll-hint'>아래로 내려 보기<span>↓</span></div>", unsafe_allow_html=True)

# ── 4. 필터와 빈 선택 ────────────────────────────────────────
shares = share_table(medals, hosts, col)
effects = host_effects(shares, hosts, k, drop_boycott)
view = effects[effects["year"].between(*years)]
if season_pick != "하계 + 동계":
    view = view[view["season"] == season_pick]

if view.empty:
    st.warning("조건에 맞는 개최 대회가 없습니다. 기간을 넓히거나 대회 종류를 바꿔 보세요.")
    st.stop()

# ── 5. 요약: 지표 카드 + 통계 ────────────────────────────────
valid = view[view["ratio"] > 0].copy()
valid["log_ratio"] = np.log(valid["ratio"])
n_up = int((view["diff"] > 0).sum())
med_diff = view["diff"].median()
best = view.loc[view["diff"].idxmax()]      # 점유율이 가장 많이 오른 대회
geo, ci_lo, ci_hi = np.nan, np.nan, np.nan
if len(valid) >= 3:
    model = smf.ols("log_ratio ~ 1", data=valid).fit()   # 로그 배수의 평균 = 기하평균 배수
    geo = np.exp(model.params["Intercept"])
    ci_lo, ci_hi = np.exp(model.conf_int().loc["Intercept"])
mine = view[view["country_ko"] == focus]

with st.container(key="step-summary"):
    step_head("한눈에 보기", f"{years[0]}\\~{years[1]}년 {season_pick} 개최 {len(view)}회 요약")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("평소보다 점유율이 오른 개최국", f"{n_up} / {len(view)}회", border=True)
    c2.metric("개최국 효과 (기하평균)", f"{geo:.2f}배" if np.isfinite(geo) else "계산 불가", border=True,
              help="개최 대회 점유율 ÷ 평소 수준을 로그로 평균한 뒤 되돌린 값. 소수의 극단값에 덜 흔들립니다.")
    c3.metric("점유율 차이 (중앙값)", f"{med_diff:+.2f}%p", border=True)
    if not has_focus:
        c4.metric("점유율이 가장 많이 오른 대회", f"{best['city']} {best['year']}", border=True,
                  delta=f"{best['diff']:+.2f}%p ({best['country_ko']})")
    elif mine.empty:
        c4.metric(f"{focus} 개최 효과", "기간 안에 개최 없음", border=True)
    else:
        my_geo = np.exp(np.log(mine.loc[mine["ratio"] > 0, "ratio"]).mean())
        c4.metric(f"{focus} 개최 효과", f"{my_geo:.2f}배", border=True, delta=f"{mine['diff'].mean():+.2f}%p",
                  help=f"{focus}가 기간 안에 개최한 {len(mine)}회의 기하평균 배수와 평균 점유율 차이")
    if np.isfinite(geo):
        st.caption(f"기하평균 배수의 95% 신뢰구간: {ci_lo:.2f}\\~{ci_hi:.2f}배 (n = {len(valid)}, statsmodels OLS로 로그 배수의 평균을 추정). "
                   "1배는 ‘개최해도 평소와 같다’는 뜻입니다.")

# ── 6. 차트 ① 중심 국가 추이 (또는 연도별 효과) ──────────────
is_ratio = effect_view.startswith("배수")
xcol = "ratio" if is_ratio else "diff"
ref = 1 if is_ratio else 0          # '효과 없음' 기준선

with st.container(key="step-chart1"):
    if not has_focus:
        # 중심 국가가 없으면: 개최 대회마다의 효과를 연도 순으로 → 개최국 효과가 시대에 따라 달라졌는지
        tl = view.dropna(subset=[xcol])
        if is_ratio:
            tl = tl[tl["ratio"] > 0]       # 로그 눈금에 0배는 그릴 수 없음
        step_head("시대에 따라 효과가 달라졌을까?", f"① 연도별 개최국 효과 ({medal_pick}, {len(tl)}회)")
        fig1 = px.scatter(
            tl, x="year", y=xcol, color="season", color_discrete_map=SEASON_COLORS,
            hover_name="label", hover_data={"year": False, "season": False, xcol: ":.2f"},
            labels={"year": "개최 연도", "season": "대회",
                    xcol: "개최 대회 점유율 ÷ 평소 수준 (배, 로그 눈금)" if is_ratio else "개최 대회 점유율 − 평소 수준 (%p)"},
        )
        fig1.update_traces(marker=dict(size=11, line=dict(width=1, color=EDGE)))
        # add_hline의 글자는 로그 축에서 위치가 틀어지므로(Plotly 버그) 글자를 따로 단다. 로그 축 좌표는 log10 값
        fig1.add_hline(y=ref, line_dash="dash", line_color=MUTED)
        fig1.add_annotation(x=1, xref="paper", xanchor="right", y=np.log10(ref) if is_ratio else ref,
                            yanchor="top", text="효과 없음", showarrow=False, font=dict(color=MUTED))
        if is_ratio:
            fig1.update_yaxes(type="log", tickvals=LOG_TICKS)
        st.plotly_chart(finish_layout(fig1), width="stretch")
        st.caption("점 하나가 개최 대회 하나입니다. 기준선보다 위면 평소보다 많이 땄다는 뜻이고, "
                   "오른쪽(최근)으로 갈수록 점이 기준선에 가까워지면 개최국 효과가 줄어든 것입니다. 효과 표시 방식은 차트 ②와 같습니다.")
    else:
        step_head("중심 국가의 메달 추이", f"① {focus}의 {medal_pick} 점유율 추이 (★ = 직접 개최)")
        team = hosts.loc[hosts["country_ko"] == focus, "team"].iloc[0]
        line = shares[(shares["team"] == team) & shares["year"].between(*years)].copy()
        line["season"] = line["season"].map(SEASON_KO)
        if season_pick != "하계 + 동계":
            line = line[line["season"] == season_pick]
        line = line.sort_values("year")
        fig1 = px.line(
            line, x="year", y="share", color="season", markers=True, color_discrete_map=SEASON_COLORS,
            labels={"year": "개최 연도", "share": f"{medal_pick} 점유율 (%)", "season": "대회"},
        )
        fig1.update_traces(line_width=2, marker_size=7)
        hosted = line.merge(hosts.assign(season=hosts["season"].map(SEASON_KO))[["year", "season", "team", "city"]],
                            on=["year", "season", "team"])
        fig1.add_trace(go.Scatter(
            x=hosted["year"], y=hosted["share"], mode="markers+text", name="개최 대회",
            marker=dict(symbol="star", size=15, color=INK, line=dict(width=1, color=EDGE)),
            text=hosted["city"], textposition="top center", hovertemplate="%{text} %{x}<br>%{y:.2f}%",
        ))
        fig1.update_yaxes(rangemode="tozero")
        fig1.update_layout(hovermode="closest")
        st.plotly_chart(finish_layout(fig1), width="stretch")
        st.caption("선이 끊긴 곳은 불참한 대회입니다(예: 한국 1980 하계)")

# ── 7. 차트 ② 개최 대회별 효과 ───────────────────────────────
with st.container(key="step-chart2"):
    bar = view.dropna(subset=[xcol]).sort_values(xcol).copy()   # 막대는 '효과 없음' 선(ref)에서 출발
    step_head("개최 대회마다 얼마나 더 땄나", f"② 개최 대회별 개최국 효과 ({len(bar)}회)")
    # 중심 국가는 축 이름을 굵게 + 강조색(보라, 라이트·다크 모두에서 보이는 중간 밝기)으로 표시
    bar["name"] = np.where(bar["country_ko"] == focus,
                           f"<b><span style='color:{INK}'>▶ " + bar["label"] + "</span></b>", bar["label"])
    fig2 = go.Figure()
    for season, color in SEASON_COLORS.items():
        part = bar[bar["season"] == season]
        if part.empty:
            continue
        fig2.add_trace(go.Bar(
            y=part["name"], x=part[xcol] - ref, base=ref, orientation="h", name=season,
            # 중심 국가가 있으면 나머지를 흐리게, 없으면 모두 진하게
            marker=dict(color=color, opacity=np.where(part["country_ko"] == focus, 1.0, 0.55 if has_focus else 0.9),
                        line=dict(width=np.where(part["country_ko"] == focus, 2, 0), color=INK)),
            customdata=np.stack([part["host_share"], part["base_share"], part[xcol]], axis=1),
            hovertemplate="%{y}<br>개최 대회 %{customdata[0]:.2f}% · 평소 %{customdata[1]:.2f}%"
                          + ("<br>%{customdata[2]:.2f}배" if is_ratio else "<br>%{customdata[2]:+.2f}%p")
                          + "<extra></extra>",
        ))
    # add_vline의 글자는 로그 축에서 위치가 틀어지므로(Plotly 버그) 글자를 따로 단다. 로그 축 좌표는 log10 값
    fig2.add_vline(x=ref, line_dash="dash", line_color=MUTED)
    fig2.add_annotation(x=np.log10(ref) if is_ratio else ref, y=1, yref="paper", yanchor="bottom",
                        text="효과 없음", showarrow=False, font=dict(color=MUTED))
    fig2.update_layout(
        barmode="overlay", bargap=0.25,
        xaxis=dict(title="개최 대회 점유율 ÷ 평소 수준 (배, 로그 눈금)" if is_ratio
                   else "개최 대회 점유율 − 평소 수준 (%p)", type="log" if is_ratio else "linear",
                   tickvals=LOG_TICKS if is_ratio else None),
        yaxis=dict(categoryorder="array", categoryarray=bar["name"].tolist(), tickfont=dict(size=11)),
    )
    st.plotly_chart(finish_layout(fig2, height=max(CHART_H, 20 * len(bar))), width="stretch")
    st.caption("평소 점유율이 작은 나라는 배수가 크게 나오므로(예: 1972 삿포로·일본), ‘차이(%p)’ 보기와 함께 확인하세요.")

# ── 8. 차트 ③ 개최 전후 패턴 ─────────────────────────────────
rel_rows = []
sidx = shares.set_index(["year", "season", "team"])["share"]
for _, r in view.iterrows():
    season_en = SEASON_EN[r["season"]]
    yrs = sorted(hosts.loc[hosts["season"] == season_en, "year"])
    i = yrs.index(r["year"])
    around = {rel: yrs[i + rel] for rel in range(-3, 4) if 0 <= i + rel < len(yrs)}
    others = [sidx[(y, season_en, r["team"])] for rel, y in around.items() if rel != 0]
    others = [v for v in others if pd.notna(v)]
    norm = np.mean(others) if others else np.nan
    if not norm or not np.isfinite(norm):
        continue
    for rel, y in around.items():
        v = sidx[(y, season_en, r["team"])]
        if pd.notna(v):
            rel_rows.append({"rel": rel, "value": v / norm})
stat = pd.DataFrame(rel_rows).groupby("rel")["value"].agg(["mean", "median", "std", "count"]).reset_index()
# 위치마다 사례 수가 달라 자유도(n−1)에 맞는 t 임계값을 쓴다 (n=1이면 구간 없음)
tcrit = scipy_stats.t.ppf(0.975, (stat["count"] - 1).clip(lower=1))
stat["ci"] = np.where(stat["count"] > 1, tcrit * stat["std"] / np.sqrt(stat["count"]), 0)

with st.container(key="step-chart3"):
    step_head("효과는 개최 전후에도 이어질까?", "③ 개최 전후 대회의 점유율 (산술평균·중앙값)")
    fig3 = go.Figure(go.Scatter(
        x=stat["rel"], y=stat["mean"], mode="lines+markers", name="산술평균 (95% 신뢰구간)",
        error_y=dict(type="data", array=stat["ci"], color=MUTED, thickness=1.5, width=6),
        line=dict(color=INK, width=2.5), marker=dict(size=10, color=INK, line=dict(width=1.5, color=EDGE)),
        customdata=stat["count"], hovertemplate="%{x}번째 대회 산술평균: %{y:.2f}배 (n=%{customdata})<extra></extra>",
    ))
    fig3.add_trace(go.Scatter(
        x=stat["rel"], y=stat["median"], mode="lines+markers", name="중앙값",
        line=dict(color=MUTED, width=2, dash="dot"), marker=dict(size=8, color=MUTED, symbol="diamond"),
        customdata=stat["count"], hovertemplate="%{x}번째 대회 중앙값: %{y:.2f}배 (n=%{customdata})<extra></extra>",
    ))
    fig3.add_hline(y=1, line_dash="dash", line_color=MUTED, annotation_text="앞뒤 대회 평균",
                   annotation_position="top left", annotation_font_color=MUTED)
    fig3.update_layout(
        xaxis=dict(title="개최 대회 기준 몇 번째 대회인가 (개최 대회 = 0)", tickmode="linear", dtick=1),
        yaxis=dict(title="앞뒤 3개 대회 평균 대비 (배)", rangemode="tozero"),
    )
    st.plotly_chart(finish_layout(fig3), width="stretch")
    st.caption("산술평균은 평소 점유율이 작은 나라의 큰 배수에 끌려 올라가므로, "
               "두 선의 간격이 크면 소수의 극단값이 평균을 키운 것입니다. "
               "오차 막대는 산술평균의 95% 신뢰구간입니다.")

# ── 9. 차트 ④ 평소 수준 대 개최 대회 ────────────────────────
with st.container(key="step-chart4"):
    step_head("평소 실력과 상관없이 오를까?", "④ 평소 수준 대비 개최 대회 점유율")
    chart_col, text_col = st.columns([3, 2], gap="large", vertical_alignment="center")
    with chart_col:
        fig4 = px.scatter(
            view, x="base_share", y="host_share", color="season", color_discrete_map=SEASON_COLORS,
            hover_name="label", hover_data={"base_share": ":.2f", "host_share": ":.2f", "season": False},
            labels={"base_share": "평소 수준 점유율 (%, 로그 눈금)", "host_share": "개최 대회 점유율 (%, 로그 눈금)", "season": "대회"},
        )
        fig4.update_traces(marker=dict(size=11, line=dict(width=1, color=EDGE)))
        pos = view[(view["base_share"] > 0) & (view["host_share"] > 0)]
        lo = float(min(pos["base_share"].min(), pos["host_share"].min())) * 0.7
        hi = float(max(pos["base_share"].max(), pos["host_share"].max())) * 1.4
        fig4.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="평소와 같음",
                                  line=dict(color=MUTED, dash="dash"), hoverinfo="skip"))
        pts = mine[(mine["base_share"] > 0) & (mine["host_share"] > 0)].sort_values("host_share")
        if not pts.empty:
            # 선택 국가 점에 고리를 둘러 강조
            fig4.add_trace(go.Scatter(x=pts["base_share"], y=pts["host_share"], mode="markers", showlegend=False,
                                      marker=dict(size=20, color="rgba(0,0,0,0)", line=dict(width=2, color=INK)),
                                      hoverinfo="skip"))
            # 이름표는 점 왼쪽(점선 위 빈 공간)에 두고, 각 이름표를 자기 점과 거의 같은 높이에 놓는다.
            # → 지시선이 짧고 거의 수평이라 어느 점을 가리키는지 바로 보인다.
            # 높이가 겹치면 최소 간격만큼 위아래로 밀어 이름표끼리 겹치지 않게 하고, 그림 안에 가둔다.
            L, H = np.log10(lo), np.log10(hi)
            span = H - L
            # 이름표 간격을 픽셀로 정한 뒤 로그 단위로 바꾼다: 이름표 높이(글자 11px + 안쪽 여백 + 테두리 ≈ 22px) + 여유 6px
            gap = 28 / PLOT_PX * span
            px_ = np.log10(pts["base_share"].to_numpy())
            py_ = np.log10(pts["host_share"].to_numpy())         # 이미 낮은 점 → 높은 점 순
            ys = py_.copy()
            for i in range(1, len(ys)):                          # 아래에서 위로 밀어 올리기
                ys[i] = max(ys[i], ys[i - 1] + gap)
            top_y = H - 0.6 * gap
            if len(ys) and ys[-1] > top_y:                       # 위로 넘치면 위에서 아래로 다시 밀기
                ys[-1] = top_y
                for i in range(len(ys) - 2, -1, -1):
                    ys[i] = min(ys[i], ys[i + 1] - gap)
            # 이름표 오른쪽 끝을 한 줄로 맞추되, 이름표 높이대에 있는 모든 점(다른 나라 포함)보다 왼쪽에 둔다
            ax_all, ay_all = np.log10(pos["base_share"].to_numpy()), np.log10(pos["host_share"].to_numpy())
            band = (ay_all > ys.min() - gap) & (ay_all < ys.max() + gap)
            label_x = min(px_.min(), ax_all[band].min()) - 0.05 * span
            label_x = max(label_x, L + 0.4 * span)               # 왼쪽 밖으로 나가지 않게
            for (_, r), x0, y0, yl in zip(pts.iterrows(), px_, py_, ys):
                fig4.add_annotation(
                    x=x0, y=y0, ax=label_x, ay=yl, axref="x", ayref="y",
                    text=f"{r['city']} {r['year']}", xanchor="right", font=dict(size=11),
                    bgcolor=LABEL_BG, bordercolor=INK, borderwidth=1, borderpad=3,
                    showarrow=True, arrowhead=0, arrowwidth=1.2, arrowcolor=INK, standoff=11,
                )
        fig4.update_xaxes(type="log", range=[np.log10(lo), np.log10(hi)], tickvals=SHARE_TICKS)
        fig4.update_yaxes(type="log", range=[np.log10(lo), np.log10(hi)], tickvals=SHARE_TICKS, scaleanchor="x", scaleratio=1)
        st.plotly_chart(finish_layout(fig4), width="stretch")
    with text_col:
        st.markdown(
            "**점선 윗부분 = 평소보다 많이 땀.**\n\n"
            "두 축 모두 같은 로그 눈금이라 점선이 정확히 45도입니다. 점선 위로 떨어진 거리가 배수이므로, "
            "점유율 0.2%인 나라와 20%인 나라를 같은 그림에서 비교할 수 있습니다."
        )
        st.caption("점유율 0%인 경우는 로그 눈금에 그릴 수 없어 뺐습니다.")

# ── 10. 다음 개최국 예측 ────────────────────────────────────
n_base = 2 * k   # '평소 수준'과 같은 개수(앞뒤 k개씩 = 2k개)의 최근 대회를 쓴다
totals = medals.groupby(["year", "season"])[col].sum()
eff_pool = effects[effects["year"].between(*years) & (effects["ratio"] > 0)]
pred_rows = []
for p_year, p_season, p_city, p_team, p_ko in UPCOMING:
    logs = np.log(eff_pool.loc[eff_pool["season"] == SEASON_KO[p_season], "ratio"])
    hosted_yrs = hosts.loc[(hosts["team"] == p_team) & (hosts["season"] == p_season), "year"]
    past = shares[(shares["team"] == p_team) & (shares["season"] == p_season) & ~shares["year"].isin(hosted_yrs)]
    past = past.dropna(subset=["share"]).sort_values("year").tail(n_base)
    if len(logs) < 3 or past.empty:
        continue
    last_year = totals.loc[(slice(None), p_season)].index.max()
    base_cnt = past["share"].mean() / 100 * totals.loc[(last_year, p_season)]
    # 한 대회의 예측구간: 로그 배수의 평균 ± t × 표준편차 × √(1 + 1/n)
    n_e, m_e, s_e = len(logs), logs.mean(), logs.std(ddof=1)
    half = scipy_stats.t.ppf(0.5 + PRED_LEVEL / 2, n_e - 1) * s_e * np.sqrt(1 + 1 / n_e)
    pred_rows.append({
        "label": f"{p_year} {p_city} · {p_ko}", "season": SEASON_KO[p_season],
        "base": base_cnt, "pred": base_cnt * np.exp(m_e),
        "lo": base_cnt * np.exp(m_e - half), "hi": base_cnt * np.exp(m_e + half),
        "effect": np.exp(m_e), "n_eff": n_e, "base_from": f"{past['year'].min()}\\~{past['year'].max()}",
    })

with st.container(key="step-predict"):
    step_head("다음 개최국", "⑤ 다음 개최국은 메달을 몇 개 딸까?")
    st.markdown(
        f"**예측 방법.** 예상 메달 수 = **최근 평소 점유율** × **개최국 효과** × **대회 전체 메달 수**\n"
        f"- 최근 평소 점유율: 같은 계절에서 그 나라가 개최하지 않은 최근 {n_base}개 대회의 {medal_pick} 점유율 평균 (사이드바 k의 2배)\n"
        f"- 개최국 효과: 선택한 기간({years[0]}\\~{years[1]}년)의 같은 계절 개최 대회 배수의 기하평균 (위 요약 카드와 같은 방식)\n"
        f"- 대회 전체 메달 수: 같은 계절 가장 최근 대회의 값을 그대로 씀"
    )
    if not pred_rows:
        st.info("선택한 기간에 같은 계절 개최 대회가 3회 미만이라 예측할 수 없습니다. 기간을 넓혀 보세요.")
    else:
        pred = pd.DataFrame(pred_rows)
        for c, (_, r) in zip(st.columns(len(pred)), pred.iterrows()):
            c.metric(r["label"], f"약 {r['pred']:.0f}개", border=True, delta=f"{r['pred'] - r['base']:+.0f}개 (개최 안 할 때 대비)",
                     help=f"평소 수준 {r['base']:.0f}개 ({r['base_from']}년 대회 기준) × 개최국 효과 {r['effect']:.2f}배 "
                          f"({r['season']} {r['n_eff']}회 기하평균)")
        fig5 = go.Figure()
        fig5.add_trace(go.Scatter(
            x=pred["base"], y=pred["label"], mode="markers", name="개최하지 않을 때 (평소 수준)",
            marker=dict(size=11, symbol="circle-open", color=MUTED, line=dict(width=2)),
            hovertemplate="%{y}<br>평소 수준 %{x:.0f}개<extra></extra>",
        ))
        fig5.add_trace(go.Scatter(
            x=pred["pred"], y=pred["label"], mode="markers", name=f"개최국 예측 ({PRED_LEVEL:.0%} 예측구간)",
            marker=dict(size=12, color=INK, line=dict(width=1.5, color=EDGE)),
            error_x=dict(type="data", symmetric=False, array=pred["hi"] - pred["pred"],
                         arrayminus=pred["pred"] - pred["lo"], color=INK, thickness=1.5, width=6),
            customdata=np.stack([pred["lo"], pred["hi"]], axis=1),
            hovertemplate="%{y}<br>예측 %{x:.0f}개 (%{customdata[0]:.0f}~%{customdata[1]:.0f}개)<extra></extra>",
        ))
        fig5.update_layout(
            xaxis=dict(title=f"{medal_pick} 수 (개)", rangemode="tozero"),
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(finish_layout(fig5, height=140 + 70 * len(pred)), width="stretch")
        st.caption(
            f"⑤ 막대는 {PRED_LEVEL:.0%} 예측구간입니다. 평균 효과의 신뢰구간이 아니라 ‘한 나라가 한 대회에서 얻을 효과’의 범위라 넓습니다. "
            "종목 수 변화(예: LA 2028의 신규 종목), 선수단 규모, 경쟁국 출전 여부는 반영하지 않은 단순 추정입니다. "
            "기간 슬라이더를 최근으로 좁히면 최근 개최국 효과로 예측이 바뀝니다."
        )

# ── 10-1. 차트 ⑥ 경제력과 개최국 효과 ─────────────────────────
gtab = gdp_table(gdp_raw)
pc = gtab.dropna(subset=["gdppc"])[["team", "year", "gdppc"]]
econ_rows = []
for _, r in view.iterrows():
    cand = pc[(pc["team"] == r["team"]) & (pc["year"] == r["year"])]     # 개최 연도 값만 쓴다 (없으면 자료 없음으로 뺌)
    if cand.empty:
        continue
    econ_rows.append({**r.to_dict(), "gdppc": cand["gdppc"].iloc[0], "gdp_year": int(r["year"])})
econ = pd.DataFrame(econ_rows)
econ_fit = None
if not econ.empty:
    fit_df = econ[econ["ratio"] > 0] if is_ratio else econ.dropna(subset=["diff"])
    if len(fit_df) >= 5:
        yv = np.log(fit_df["ratio"]) if is_ratio else fit_df["diff"]
        m_e = smf.ols("y ~ x", data=pd.DataFrame({"y": yv.to_numpy(), "x": np.log10(fit_df["gdppc"]).to_numpy()})).fit()
        econ_fit = dict(b=m_e.params["x"], lo=m_e.conf_int().loc["x", 0], hi=m_e.conf_int().loc["x", 1],
                        p=m_e.pvalues["x"], n=len(fit_df), r=np.sign(m_e.params["x"]) * np.sqrt(m_e.rsquared), model=m_e)

with st.container(key="step-econ1"):
    step_head("경제력이 클수록 효과도 클까?", f"⑥ 개최국의 1인당 GDP와 개최국 효과 ({len(econ)}회)")
    if econ.empty:
        st.info("선택한 조건에 GDP 자료가 있는 개최 대회가 없습니다.")
    else:
        e_plot = econ[econ["ratio"] > 0] if is_ratio else econ
        fig6 = px.scatter(
            e_plot, x="gdppc", y=xcol, color="season", color_discrete_map=SEASON_COLORS, hover_name="label",
            hover_data={"gdppc": ":,.0f", xcol: ":.2f", "season": False, "gdp_year": False},
            labels={"gdppc": "개최국 1인당 GDP (2011년 국제달러, 로그 눈금)", "season": "대회", "gdp_year": "GDP 연도",
                    xcol: "개최국 효과 (배, 로그 눈금)" if is_ratio else "개최국 효과 (%p)"},
        )
        fig6.update_traces(marker=dict(size=11, line=dict(width=1, color=EDGE)))
        if econ_fit:
            xs = np.linspace(np.log10(e_plot["gdppc"].min()), np.log10(e_plot["gdppc"].max()), 50)
            ys = econ_fit["model"].predict(pd.DataFrame({"x": xs}))
            fig6.add_trace(go.Scatter(x=10 ** xs, y=np.exp(ys) if is_ratio else ys, mode="lines", name="회귀선 (최소제곱)",
                                      line=dict(color=INK, width=2), hoverinfo="skip"))
        fig6.add_hline(y=ref, line_dash="dash", line_color=MUTED)
        fig6.update_xaxes(type="log")
        if is_ratio:
            fig6.update_yaxes(type="log", tickvals=LOG_TICKS)
        st.plotly_chart(finish_layout(fig6), width="stretch")
        if econ_fit:
            per10 = (10 ** econ_fit["b"]) if is_ratio else econ_fit["b"]
            lo10 = 10 ** econ_fit["lo"] if is_ratio else econ_fit["lo"]
            hi10 = 10 ** econ_fit["hi"] if is_ratio else econ_fit["hi"]
            eff_txt = (f"1인당 GDP가 10배 높은 개최국일수록 배수가 평균 {per10:.2f}배로 " + ("커지는" if per10 > 1 else "작아지는") + " 방향"
                       if is_ratio else f"1인당 GDP가 10배 높은 개최국일수록 차이가 평균 {per10:+.2f}%p 달라지는 방향")
            no_eff = 1 if is_ratio else 0
            st.caption(f"{eff_txt}이지만, 95% 신뢰구간 {lo10:.2f}\\~{hi10:.2f}" + ("가 ‘관계 없음’(" + ("1배" if is_ratio else "0%p") + ")을 포함해 뚜렷하지 않습니다"
                       if lo10 < no_eff < hi10 else "로 ‘관계 없음’을 벗어납니다")
                       + f" (p = {econ_fit['p']:.2f}, n = {econ_fit['n']}, "
                       f"상관계수 r = {econ_fit['r']:+.2f}). 회귀선은 statsmodels OLS로 log(1인당 GDP)에 대해 "
                       + ("log(배수)" if is_ratio else "차이(%p)") + "를 추정한 것입니다. "
                       f"GDP는 개최 연도 값이며, 자료가 {GDP_LAST}년까지라 그 뒤 대회(2024 파리·2026 밀라노)와 GDP 자료가 없는 유고슬라비아(1984 사라예보)는 ‘자료 없음’으로 뺍니다.")
        else:
            st.caption("회귀선을 그리려면 GDP 자료가 있는 개최 대회가 5회 이상 필요합니다.")

# ── 10-2. 차트 ⑦ 개최 전후 GDP·가계 소비의 '평소 추세' 이탈 ─────────
# GDP·소비는 원래 꾸준히 늘기 때문에 수준을 그대로 보면 올림픽 효과와 구분되지 않는다.
# 1) 나라마다 개최 5년 전 ~ 2년 전(TREND_FIT) 로그 수준에 직선을 맞춰 '올림픽이 없었다면'의 경로로 연장하고
# 2) 실제 값이 그 추세에서 몇 % 벗어났는지(추세 대비 편차)를 구한 뒤
# 3) 같은 분기 다른 나라(비교국)의 추세 대비 편차 평균을 빼 세계 경기 변동을 지운다.
qw = qna_wide(qna_raw)
TREND_FIT = np.arange(-20, -8)          # 추세를 잡는 12분기: 개최 20분기 전 ~ 9분기 전
REL_ARR = np.array(list(REL_Q))
Q_WINDOWS = {"개최 전 2년": (-8, -1), "개최 분기": (0, 0), "개최 후 2년": (1, 8)}


def trend_fit(series):
    """TREND_FIT 구간 로그 값에 직선(절편 a, 기울기 b)을 맞춤. 자료가 8분기 미만이면 None."""
    y = np.log(series.reindex(TREND_FIT).to_numpy(dtype=float))
    ok = ~np.isnan(y)
    if ok.sum() < 8:
        return None
    b, a = np.polyfit(TREND_FIT[ok], y[ok], 1)
    return a, b


def trend_devs(w, t0):
    """개최 분기 t0 기준 나라별 추세 대비 편차(%) 표 (행 = 상대 분기, 열 = 나라)."""
    blk = w.reindex(t0 + np.arange(-20, REL_ARR.max() + 1))
    blk.index = blk.index - t0
    out = {}
    for iso in blk.columns:
        f = trend_fit(blk[iso])
        if f is not None:
            out[iso] = (blk[iso].reindex(REL_ARR).to_numpy() / np.exp(f[0] + f[1] * REL_ARR) - 1) * 100
    return pd.DataFrame(out, index=REL_ARR)


def window_stat(e, col, lo, hi):
    """대회마다 구간 평균을 낸 뒤, 대회 간 평균과 95% 신뢰구간."""
    m = e[(e["rel"] >= lo) & (e["rel"] <= hi)].groupby("label")[col].mean().dropna()
    n = len(m)
    ci = scipy_stats.t.ppf(0.975, n - 1) * m.std() / np.sqrt(n) if n > 1 else np.nan
    return dict(mean=m.mean() if n else np.nan, ci=ci, n=n)


q_rows = []
for _, r in view.iterrows():
    iso = QNA_ISO.get(r["team"])
    if iso is None:
        continue
    t0 = games_t(r["year"], SEASON_EN[r["season"]])
    for ind in ["gdp", "hh"]:
        dv = trend_devs(qw[ind], t0)
        if iso not in dv.columns:
            continue
        peer = dv.drop(columns=iso).mean(axis=1)          # 자기 나라를 뺀 비교국 평균
        for rel in REL_Q:
            h = dv.at[rel, iso]
            if pd.notna(h):
                q_rows.append({"indicator": ind, "rel": rel, "host": h, "peer": peer[rel], "gap": h - peer[rel],
                               "label": r["label"], "season": r["season"], "iso": iso, "t0": t0})
qev = pd.DataFrame(q_rows, columns=["indicator", "rel", "host", "peer", "gap", "label", "season", "iso", "t0"])
q_sum = {}
for ind in ["gdp", "hh"]:
    e = qev[qev["indicator"] == ind]
    q_sum[ind] = dict(rows=e, host=event_stats(e, "host", "rel"), peer=e.groupby("rel")["peer"].mean(),
                      n=e.loc[e["rel"] == 0, "label"].nunique(),
                      win={k: window_stat(e.dropna(subset=["gap"]), "gap", lo, hi) for k, (lo, hi) in Q_WINDOWS.items()})

# 연 단위 참고 (Maddison GDP, 세계 성장률 대비)
grw = gtab.set_index(["team", "year"])["excess"]
ev_rows = []
for _, r in view.iterrows():
    for rel in REL_YEARS:
        v = grw.get((r["team"], r["year"] + rel), np.nan)
        if pd.notna(v):
            ev_rows.append({"rel": rel, "excess": v, "label": r["label"]})
ev = pd.DataFrame(ev_rows, columns=["rel", "excess", "label"])
ev_stat = event_stats(ev, "excess", "rel")
n_ev = ev.loc[ev["rel"] == 0, "label"].nunique()

with st.container(key="step-econ2"):
    step_head("개최는 경제를 키웠을까?", "⑦ 개최 전후 GDP·가계 소비는 평소 추세를 벗어났을까?")
    if qev.empty or not (qev["rel"] == 0).any():
        st.info("선택한 조건에 분기 자료가 있는 개최 대회가 없습니다. 분기 자료는 OECD 회원국 위주이고 나라마다 1947\\~1995년부터 있습니다.")
    else:
        IND_TITLES = ["GDP (실질 국내총생산)", "가계 소비 (실질 최종소비지출)"]
        q_labels = [lb for lb in view["label"] if lb in set(qev.loc[qev["rel"] == 0, "label"])]
        mine_q = [lb for lb in q_labels if lb in set(mine["label"])]
        q_focus = st.selectbox("예시로 볼 대회", q_labels, key="q_focus",
                               index=q_labels.index(mine_q[-1]) if mine_q else len(q_labels) - 1,
                               help="(가) 그림에 이 대회의 실제 값과 평소 추세를 그리고, (나) 그림의 평균 위에도 겹쳐 그립니다.")
        f_row = qev[qev["label"] == q_focus].iloc[0]
        f_color = SEASON_COLORS[f_row["season"]]

        # (가) 대회 하나: 실제 값과 '올림픽이 없었다면'의 추세
        fig7a = make_subplots(rows=1, cols=2, horizontal_spacing=0.08, subplot_titles=IND_TITLES)
        xr = np.arange(-20, REL_ARR.max() + 1)
        for c, ind in enumerate(["gdp", "hh"], start=1):
            w = qw[ind]
            if f_row["iso"] not in w.columns:
                continue
            s = w[f_row["iso"]].reindex(f_row["t0"] + xr)
            s.index = xr
            f = trend_fit(s)
            if f is None or pd.isna(s.get(-1)):
                continue
            base = s[-1]
            first = c == 1
            fig7a.add_trace(go.Scatter(
                x=xr, y=np.exp(f[0] + f[1] * xr) / base * 100, name="평소 추세 (올림픽이 없었다면)",
                legendgroup="trend", showlegend=first, mode="lines", line=dict(color=MUTED, dash="dash", width=2),
                hovertemplate="추세 %{y:.1f}<extra></extra>"), row=1, col=c)
            fig7a.add_trace(go.Scatter(
                x=xr, y=s / base * 100, name="실제 값", legendgroup="actual", showlegend=first,
                mode="lines+markers", line=dict(color=f_color, width=2.5), marker_size=4,
                hovertemplate="실제 %{y:.1f}<extra></extra>"), row=1, col=c)
        fig7a.add_vrect(x0=TREND_FIT[0] - 0.5, x1=TREND_FIT[-1] + 0.5, fillcolor=MUTED, opacity=0.12, line_width=0,
                        annotation_text="추세를 잡은 기간", annotation_position="top left")
        fig7a.add_vline(x=0, line_color=MUTED, line_dash="dot")
        fig7a.update_xaxes(title_text="개최 분기 기준 (0 = 개최 분기)", dtick=4, tickformat="+d")
        fig7a.update_yaxes(title_text="개최 직전 분기 = 100", row=1, col=1)
        fig7a.update_layout(hovermode="x unified")
        st.markdown(f"**(가) {q_focus}: 실제 값과 평소 추세**")
        st.plotly_chart(finish_layout(fig7a, height=420), width="stretch")

        # (나) 모든 대회 평균: 추세 대비 편차
        fig7 = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.05, subplot_titles=IND_TITLES)
        for c, ind in enumerate(["gdp", "hh"], start=1):
            d = q_sum[ind]
            hs, ps = d["host"], d["peer"]
            if hs.empty:
                continue
            first = c == 1
            fig7.add_trace(go.Scatter(
                x=list(hs["rel"]) + list(hs["rel"][::-1]),
                y=list(hs["mean"] + hs["ci"]) + list((hs["mean"] - hs["ci"])[::-1]),
                fill="toself", fillcolor="rgba(123,97,255,0.15)", line=dict(width=0),
                name="개최국 95% 신뢰구간", legendgroup="ci", showlegend=first, hoverinfo="skip"), row=1, col=c)
            fig7.add_trace(go.Scatter(
                x=ps.index, y=ps.values, name="같은 시기 비교국 평균", legendgroup="peer", showlegend=first,
                mode="lines", line=dict(color=MUTED, dash="dash", width=2),
                hovertemplate="비교국 %{y:+.1f}%<extra></extra>"), row=1, col=c)
            fig7.add_trace(go.Scatter(
                x=hs["rel"], y=hs["mean"], name="개최국 평균", legendgroup="host", showlegend=first,
                mode="lines+markers", line=dict(color=INK, width=3), marker_size=6,
                customdata=hs["count"], hovertemplate="개최국 %{y:+.1f}% (n=%{customdata})<extra></extra>"), row=1, col=c)
            one = d["rows"][d["rows"]["label"] == q_focus]
            if len(one):
                fig7.add_trace(go.Scatter(
                    x=one["rel"], y=one["host"], name=q_focus, legendgroup="focus", showlegend=first,
                    mode="lines", line=dict(color=f_color, width=1.5), opacity=0.8,
                    hovertemplate=f"{q_focus} %{{y:+.1f}}%<extra></extra>"), row=1, col=c)
        fig7.add_vrect(x0=-8.5, x1=-0.5, fillcolor=MUTED, opacity=0.1, line_width=0,
                       annotation_text="준비 기간", annotation_position="top left")
        fig7.add_hline(y=0, line_color=MUTED, line_width=1)
        fig7.add_vline(x=0, line_color=MUTED, line_dash="dot")
        fig7.update_xaxes(title_text="개최 분기 기준 (0 = 개최 분기)", tickmode="linear", dtick=2, tickformat="+d")
        fig7.update_yaxes(title_text="평소 추세 대비 편차 (%)", ticksuffix="%", row=1, col=1)
        fig7.update_layout(hovermode="x unified")
        st.markdown(f"**(나) 개최 대회 {q_sum['gdp']['n']}회 평균: 평소 추세에서 얼마나 벗어났나**")
        st.plotly_chart(finish_layout(fig7), width="stretch")

        # 분석 설명
        def _cell(wd):
            if not wd["n"] or pd.isna(wd["ci"]):
                return "—"
            m, ci = wd["mean"], wd["ci"]
            mark = " ▲" if m - ci > 0 else (" ▼" if m + ci < 0 else "")
            return f"**{m:+.2f}%p**{mark}<br><small>({m - ci:+.2f} \\~ {m + ci:+.2f})</small>"
        tbl = ("| 지표 | " + " | ".join(Q_WINDOWS) + " |\n|---|" + "---|" * len(Q_WINDOWS) + "\n"
               + "\n".join(f"| {nm} | " + " | ".join(_cell(q_sum[ind]["win"][k]) for k in Q_WINDOWS) + " |"
                           for nm, ind in [("GDP", "gdp"), ("가계 소비", "hh")]))
        st.markdown("#### 이 분석은 어떻게 읽나")
        st.markdown(
            "**왜 추세를 빼나.** GDP와 가계 소비는 올림픽이 없어도 해마다 늘어납니다. 그래서 수준을 그대로 그리면 "
            "개최국이든 아니든 모두 오른쪽 위로 오르는 선이 되어, 올림픽 때문에 더 늘었는지 알 수 없습니다. "
            "그래서 ‘올림픽이 없었다면 갔을 길’을 먼저 정하고, 실제 값이 그 길에서 얼마나 벗어났는지를 봅니다.\n\n"
            f"1. **평소 추세 정하기.** 대회마다 개최 {-TREND_FIT[0]}분기(5년) 전부터 {-TREND_FIT[-1]}분기(약 2년) 전까지 "
            f"{len(TREND_FIT)}분기의 로그 값에 직선을 맞추고, 이를 개최 2년 뒤까지 늘립니다. (가) 그림의 회색 점선이 이 추세입니다. "
            "준비가 본격화되는 마지막 2년은 일부러 뺐습니다. 이 기간을 넣으면 올림픽 효과가 추세에 섞여 사라지기 때문입니다.\n"
            "2. **추세 대비 편차.** 실제 값 ÷ 추세 값 − 1 (%)입니다. 0이면 평소대로, +1%면 평소 추세보다 1% 많다는 뜻입니다. (나) 그림의 보라색 선이 이 값의 대회 평균입니다.\n"
            "3. **비교국 빼기.** 같은 분기에는 오일쇼크·금융위기·코로나처럼 모든 나라를 함께 흔드는 일이 있습니다. "
            "그래서 이 자료의 다른 나라(최대 19개국)에도 똑같이 추세 대비 편차를 구해 평균했습니다(회색 점선). "
            "**보라색 선과 회색 선의 간격**이 그 시기 세계 경기로는 설명되지 않는, 개최국만의 변화입니다.\n\n"
            f"**결과 (개최국 − 비교국, 대회 {q_sum['gdp']['n']}회 평균, 괄호는 95% 신뢰구간)**"
        )
        st.markdown(tbl, unsafe_allow_html=True)
        q_sig = [(nm, k, wd) for nm, ind in [("GDP", "gdp"), ("가계 소비", "hh")] for k, wd in q_sum[ind]["win"].items()
                 if wd["n"] > 1 and (wd["mean"] - wd["ci"] > 0 or wd["mean"] + wd["ci"] < 0)]
        g_post, h_post = q_sum["gdp"]["win"]["개최 후 2년"]["mean"], q_sum["hh"]["win"]["개최 후 2년"]["mean"]
        if q_sig:
            q_line = "**지금 조건에서는** " + ", ".join(
                f"{k} {nm}가 평소 추세보다 뚜렷하게 {'높았습니다' if wd['mean'] > 0 else '낮았습니다'}({wd['mean']:+.2f}%p)"
                for nm, k, wd in q_sig) + "."
        else:
            q_line = ("**지금 조건에서는** 세 구간 모두 신뢰구간이 0을 포함해, 개최가 GDP·가계 소비를 평소 추세보다 끌어올렸다는 근거는 약합니다. "
                      f"평균만 보면 개최 후 2년에 GDP {g_post:+.2f}%p, 가계 소비 {h_post:+.2f}%p로 "
                      + ("오히려 비교국보다 추세를 밑도는 쪽이었습니다." if g_post < 0 and h_post < 0 else "방향이 엇갈렸습니다."))
        st.markdown(q_line)
        st.markdown(
            "▲·▼는 신뢰구간이 0을 넘지 않아 통계적으로 뚜렷하게 높거나 낮다는 뜻이고, 표시가 없으면 0(효과 없음)과 구분되지 않습니다. "
            "‘개최 전 2년’은 경기장·교통 공사가 몰리는 준비 기간, ‘개최 후 2년’은 흔히 말하는 ‘올림픽 후유증’을 보는 구간입니다.\n\n"
            "**해석할 때 주의할 점**\n"
            "- 올림픽 비용은 개최국 GDP의 1% 안팎이라, 효과가 있더라도 분기 경제 전체에서는 작게 나타납니다. 대회 수(약 20회)도 적어 신뢰구간이 넓습니다.\n"
            "- 추세를 직선으로 늘리므로, 고도성장 끝에 성장이 느려지던 나라(예: 1964 도쿄, 1988 서울)는 올림픽과 상관없이 ‘추세보다 아래’로 나올 수 있습니다. 예시 그림에서 대회별로 확인해 보세요.\n"
            "- 개최지는 7년 전에 정해지고, 경제가 좋은 나라가 유치에 나서는 경향이 있습니다. 그래서 이 차이를 그대로 ‘올림픽 때문’이라고 보기는 어렵습니다(인과가 아닌 비교).\n"
            "- 개최 분기는 하계 3분기, 동계 1분기로 두었습니다(1956 멜버른·1964 도쿄·1968 멕시코시티는 4분기, 도쿄 2020은 실제 개최한 2021년 3분기). "
            "OECD 분기 자료에 중국·러시아·유고슬라비아가 없고, 나라마다 자료가 1947\\~1995년부터 있어 그 전 대회는 빠집니다. "
            "도쿄 2020과, 개최 2년 뒤가 2020년에 걸리는 2018 평창은 코로나 충격이 겹쳐 있습니다(평창 선이 +8분기에 급락하는 이유)."
        )
        with st.expander("연 단위로 보기 (참고: 1951\\~2022년 GDP, 세계 성장률 대비)"):
            if ev_stat.empty:
                st.info("선택한 조건에 1951\\~2022년 GDP 자료가 있는 개최 대회가 없습니다.")
            else:
                fig7b = go.Figure(go.Bar(
                    x=ev_stat["rel"], y=ev_stat["mean"],
                    marker=dict(color=[INK if r == 0 else "#B9AEFF" for r in ev_stat["rel"]]),
                    error_y=dict(type="data", array=ev_stat["ci"], color=MUTED, thickness=1.5, width=6),
                    customdata=ev_stat["count"], hovertemplate="개최 %{x:+d}년: 평균 %{y:+.2f}%p (n=%{customdata})<extra></extra>",
                ))
                fig7b.add_hline(y=0, line_color=MUTED)
                fig7b.update_layout(xaxis=dict(title="개최 연도 기준 몇 년 전·후인가 (개최 연도 = 0)", tickmode="linear", dtick=1),
                                    yaxis=dict(title="실질 GDP 성장률 − 세계 성장률 (%p)"))
                st.plotly_chart(finish_layout(fig7b, height=320, legend=False), width="stretch")
                h0 = ev_stat[ev_stat["rel"] == 0]
                st.caption(
                    f"연 단위 실질 GDP 성장률에서 세계 성장률을 뺀 값의 평균과 95% 신뢰구간입니다 ({n_ev}회). "
                    + (f"개최한 해 {h0['mean'].iloc[0]:+.2f}%p(95% 신뢰구간 {h0['mean'].iloc[0] - h0['ci'].iloc[0]:+.2f}\\~{h0['mean'].iloc[0] + h0['ci'].iloc[0]:+.2f}). " if len(h0) else "")
                    + "한 해 전체로 보면 대회 기간(2\\~3주)의 변화가 묻히기 때문에 위의 분기 차트를 본문으로 삼았습니다. "
                    "GDP는 Maddison Project 자료(Our World in Data)로 1951\\~2022년만 있습니다."
                )

# ── 10-3. 차트 ⑧ 대회별 종목별 메달표 ────────────────────────
games = (hosts.assign(season_ko=hosts["season"].map(SEASON_KO))
              .sort_values(["year", "season"], ascending=[False, True]).reset_index(drop=True))
games["glabel"] = games["year"].astype(str) + " " + games["season_ko"] + " · " + games["city"]
team_ko = dict(zip(hosts["team"], hosts["country_ko"]))
focus_team = hosts.loc[hosts["country_ko"] == focus, "team"].iloc[0] if has_focus else None
g_pick = games[games["year"].between(*years)]
if season_pick != "하계 + 동계":
    g_pick = g_pick[g_pick["season_ko"] == season_pick]
# 대회별 원자료 완전도(종목별 합계 ÷ 공식 메달표)
_cov = (sport_medals.groupby(["year", "season"])["total"].sum() / medals.groupby(["year", "season"])["total"].sum()).fillna(0)
games["cov"] = [_cov.get((y, SEASON_EN[s]), 0) for y, s in zip(games["year"], games["season_ko"])]
if focus_team is not None and (g_pick["team"] == focus_team).any():     # 기본: 중심 국가가 연 대회 중 원자료가 온전한 가장 최근 대회
    mine_g = g_pick[g_pick["team"] == focus_team]
    good = mine_g[games.loc[mine_g.index, "cov"] >= 0.95]
    g_default = (good if not good.empty else mine_g).index[0]
else:
    g_default = g_pick.index[0] if not g_pick.empty else 0

with st.container(key="step-sport"):
    step_head("어떤 종목에서 땄을까?", "⑧ 대회별·나라별 종목 메달표")
    c_g, c_t = st.columns(2)
    g_label = c_g.selectbox("대회", games["glabel"].tolist(), index=int(g_default))
    g_row = games[games["glabel"] == g_label].iloc[0]
    g_season = SEASON_EN[g_row["season_ko"]]
    g_med = medals[(medals["year"] == g_row["year"]) & (medals["season"] == g_season)].sort_values("total", ascending=False)
    t_opts = g_med["team"].tolist()
    t_default = (t_opts.index(focus_team) if focus_team in t_opts else
                 (t_opts.index(g_row["team"]) if g_row["team"] in t_opts else 0))
    t_pick = c_t.selectbox("나라 (메달 수 순)", t_opts, index=t_default,
                           format_func=lambda t: f"{team_ko.get(t, t)} ({t})" if t in team_ko else t)
    sp = sport_medals[(sport_medals["year"] == g_row["year"]) & (sport_medals["season"] == g_season)
                      & (sport_medals["team"] == t_pick)].copy()
    off = g_med[g_med["team"] == t_pick].iloc[0]
    g_cov = (sport_medals[(sport_medals["year"] == g_row["year"]) & (sport_medals["season"] == g_season)]["total"].sum()
             / g_med["total"].sum() * 100)
    who = team_ko.get(t_pick, t_pick)
    is_host = t_pick == g_row["team"]
    m1, m2, m3 = st.columns(3)
    m1.metric(f"{who} 메달 (공식 메달표)", f"{int(off['total'])}개", border=True,
              help=f"금 {int(off['gold'])} · 은 {int(off['silver'])} · 동 {int(off['bronze'])}")
    m2.metric("종목별 합계", f"{int(sp['total'].sum())}개", border=True,
              help="종목별 메달표의 합계 (단체전은 메달 1개)")
    m3.metric("이 대회 종목별 자료 완전도", f"{g_cov:.0f}%", border=True,
              help="종목별로 센 메달 ÷ 공식 메달표 메달 (대회 전체)")
    if sp.empty:
        st.info("이 대회의 종목별 원자료에 이 나라의 메달 기록이 없습니다.")
    else:
        sp["종목"] = sp["sport"].map(SPORT_KO).fillna(sp["sport"])
        sp = sp.sort_values("total")
        y_order = sp["종목"].tolist()
        fig8 = go.Figure()
        for med_ko, med_col in [("금", "gold"), ("은", "silver"), ("동", "bronze")]:
            fig8.add_trace(go.Bar(y=sp["종목"], x=sp[med_col], name=med_ko, orientation="h",
                                  marker=dict(color=MEDAL_COLORS[med_ko], line=dict(width=0)),
                                  hovertemplate="%{y} " + med_ko + " %{x}개<extra></extra>"))
        fig8.update_layout(barmode="stack", legend=dict(traceorder="normal"), xaxis=dict(title="메달 수 (개)", dtick=1 if sp["total"].max() <= 10 else None),
                           yaxis=dict(title=None, categoryorder="array", categoryarray=y_order))
        st.plotly_chart(finish_layout(fig8, height=max(360, 28 * len(sp) + 140)), width="stretch")
    note = (f"{g_label}의 개최국은 {team_ko.get(g_row['team'], g_row['team'])}입니다. " +
            ("지금 고른 나라가 개최국입니다. " if is_host else ""))
    gap = int(off["total"]) - int(sp["total"].sum())
    if gap:
        note += (f"{who}는 종목별 합계가 공식 메달표보다 {abs(gap)}개 {'적습니다' if gap > 0 else '많습니다'}"
                 "(선수 단위 원자료와 공식 메달표의 차이. 도핑으로 메달이 박탈·재배정된 경우 등). ")
    if g_cov < 95:
        note += f"이 대회는 종목별 원자료로 공식 메달의 {g_cov:.0f}%만 확인됩니다. "
    st.caption(note + "단체전은 선수 수와 관계없이 메달 1개로 셉니다. 사이드바의 기간·대회 종류·중심 국가에 따라 처음 고른 대회와 나라가 바뀝니다.")

# ── 11. 결론: 발견 하나 = 카드 하나 ──────────────────────────
pre = stat.loc[stat["rel"] == -1, "mean"]
post = stat.loc[stat["rel"] == 1, "mean"]
peak = stat.loc[stat["rel"] == 0, "mean"]
peak_med = stat.loc[stat["rel"] == 0, "median"]
findings = [(
    "개최국은 대부분 평소보다 메달을 더 땄다",
    f"{years[0]}\\~{years[1]}년 {season_pick} 개최 {len(view)}회 중 **{n_up}회**({n_up / len(view) * 100:.0f}%)에서 "
    f"{medal_pick} 점유율이 평소 수준보다 높았다.",
)]
if np.isfinite(geo):
    findings.append((
        f"크기는 평균 약 {geo:.1f}배다",
        f"개최 대회 점유율은 평소 수준의 기하평균 **{geo:.2f}배**였다(95% 신뢰구간 {ci_lo:.2f}\\~{ci_hi:.2f}배"
        + ("로 1배를 넘는다" if ci_lo > 1 else "로 1배를 포함한다")
        + f"). 점유율로는 중앙값 **{med_diff:+.2f}%p**에 해당한다.",
    ))
if len(peak) and len(pre) and len(post):
    post_ci = stat.loc[stat["rel"] == 1, "ci"]
    lasting = len(post_ci) and post.iloc[0] - post_ci.iloc[0] > 1      # 직후 대회도 신뢰구간이 1배 위인가
    findings.append((
        "효과는 개최 당해에 가장 크고, 직후 대회에는 " + ("일부 남는다" if lasting else "거의 남지 않는다"),
        f"앞뒤 3개 대회 평균을 1로 놓으면 (산술평균 기준) 직전 대회 {pre.iloc[0]:.2f}배 → **개최 대회 {peak.iloc[0]:.2f}배** → "
        f"직후 대회 {post.iloc[0]:.2f}배였다. 중앙값으로는 개최 대회 {peak_med.iloc[0]:.2f}배다.",
    ))
findings.append((
    "가장 크게 오른 대회",
    f"**{best['label']}** 대회로, 평소 {best['base_share']:.2f}%에서 {best['host_share']:.2f}%로 "
    f"**{best['diff']:+.2f}%p** 올랐다."
    + (" 다만 상대 진영이 불참한 보이콧 대회라 점유율이 부풀려진 값이다."
       if (best["year"], SEASON_EN[best["season"]]) in BOYCOTT else ""),
))
if econ_fit:
    if econ_fit["p"] < 0.05:
        t6 = "경제력이 큰 개최국일수록 효과가 " + ("컸다" if econ_fit["b"] > 0 else "작았다")
    else:
        t6 = "경제력과 개최국 효과 사이에 뚜렷한 관계는 없다"
    per10 = (10 ** econ_fit["b"]) if is_ratio else econ_fit["b"]
    findings.append((
        t6,
        (f"1인당 GDP가 10배 높은 개최국일수록 배수가 평균 **{per10:.2f}배로 " + ("커지는" if per10 > 1 else "작아지는") + "** 방향이었다"
         if is_ratio else f"1인당 GDP가 10배 높은 개최국일수록 차이가 평균 **{per10:+.2f}%p** 달라지는 방향이었다")
        + f"(p = {econ_fit['p']:.2f}, n = {econ_fit['n']}). "
        + ("통계적으로 뚜렷한 관계다." if econ_fit["p"] < 0.05 else "다만 통계적으로 뚜렷하지 않아, 잘사는 나라라서 효과가 다르다는 근거는 약하다."),
    ))
if q_sum["gdp"]["n"] and q_sum["hh"]["n"]:
    def _sig(wd):
        if not wd["n"] or pd.isna(wd["ci"]):
            return 0
        return 1 if wd["mean"] - wd["ci"] > 0 else (-1 if wd["mean"] + wd["ci"] < 0 else 0)
    sigs = [(f"{k} {nm}", s) for k in Q_WINDOWS for nm, ind in [("GDP", "gdp"), ("가계 소비", "hh")]
            if (s := _sig(q_sum[ind]["win"][k])) != 0]
    if not sigs:
        t7 = "개최 전후 GDP·가계 소비가 평소 추세를 뚜렷하게 벗어났다는 근거는 약하다"
    else:
        t7 = " · ".join(f"{nm}가 평소 추세보다 {'높았다' if s > 0 else '낮았다'}" for nm, s in sigs)
    findings.append((
        t7,
        "  \n".join(
            f"{nm}: " + " → ".join(
                (f"**{k} {wd['mean']:+.2f}%p**" if k == "개최 분기" else f"{k} {wd['mean']:+.2f}%p")
                for k, wd in q_sum[ind]["win"].items())
            for nm, ind in [("GDP", "gdp"), ("가계 소비", "hh")])
        + f"  \n(평소 추세 대비 편차, 개최국 − 비교국, {q_sum['gdp']['n']}회)",
    ))
if not mine.empty:
    findings.append((
        f"{focus}의 개최 효과",
        "  \n".join(f"{r['city']} {r['year']}: {r['base_share']:.2f}% → **{r['host_share']:.2f}%** ({r['ratio']:.2f}배)"
                    for _, r in mine.sort_values("year").iterrows()),
    ))

with st.container(key="step-conclusion"):
    step_head("결론", "그래서, 개최국은 메달을 더 딸까?")
    for row_start in range(0, len(findings), 2):
        cols = st.columns(2, gap="medium")
        for j, (title, body) in enumerate(findings[row_start:row_start + 2]):
            with cols[j], st.container(border=True, key=f"finding-{row_start + j}"):
                st.markdown(f"<p class='finding-num'>{row_start + j + 1:02d}</p>", unsafe_allow_html=True)
                st.markdown(f"#### {title}")
                st.markdown(body)

# ── 12. 한계 ────────────────────────────────────────────────
with st.container(key="step-limits"):
    step_head("한계", "이 결과를 읽을 때 주의할 점")
    st.markdown(
        "- **인과를 단정할 수 없다.** 같은 나라의 평소와 비교하므로 원래 강한 나라라서 생기는 차이는 걸러지지만, "
        "개최에 맞춘 집중 투자 같은 다른 요인은 함께 섞여 있다. 이 대시보드는 ‘평소보다 많이 땄다’까지만 보여 준다.\n"
        "- **이유를 나누지 못한다.** 홈 관중, 이동·시차가 없는 점, 심판 판정, **개최국 자동 출전권(선수 수 증가)**, "
        "개최국이 고른 신규 종목 등이 섞여 있다. 선수단 규모 자료는 이 데이터에 없다.\n"
        "- **초기 대회는 비교가 어렵다.** 1896\\~1936년에는 참가국이 적고 개최국 선수 비중이 매우 컸다(예: 1904년 미국 점유율 89%). "
        "메달을 못 딴 해가 ‘출전’인지 ‘불참’인지 확인되지 않은 경우도 있다(예: 1904년 세인트루이스에 유럽 나라 상당수 불참). "
        "그래서 기본 기간을 1948년 이후로 두었고, 기간 슬라이더로 직접 바꿔 볼 수 있다.\n"
        "- **보이콧**: 1980년에는 미국 등 60여 개국, 1984년에는 소련 등 동구권이 불참해 개최국 점유율이 부풀었다. 불참한 나라의 그해 값은 평균에서 뺐고, 두 대회 자체도 체크박스로 빼고 비교할 수 있다.\n"
        "- **평소 수준의 정의에 따라 값이 달라진다.** 앞뒤 대회 수(k)를 바꾸면 배수가 바뀌며, 2024 파리·2026 밀라노-코르티나는 직후 대회가 없어 직전 대회만으로 비교했다.\n"
        "- **나라 계보 통합**(서독→독일, 소련→러시아)은 분석을 위한 선택이며, 동독의 메달은 독일에 넣지 않았다. "
        "다만 1956\\~1964년 독일은 동·서독 단일팀이라, 1972 뮌헨(서독)의 평소 수준이 높게 잡혀 효과가 1배 아래로 나온다.\n"
        "- **경제 자료의 한계.** 분기 자료(OECD)는 중국·러시아·유고슬라비아가 없고 나라마다 1947\\~1995년부터 있어, 1948\\~1972년 대회 대부분과 "
        "1992 바르셀로나·베이징·소치·모스크바·사라예보가 빠진다(기본 조건에서 22회). 비교국 평균은 자료가 있는 나라 수가 시기마다 달라(1960년대 약 7개국 → 최근 20개국) "
        "기준이 일정하지 않고, 도쿄 2020(2021년 3분기)은 코로나 방역 영향이 섞여 있다. 1인당 GDP(차트 ⑥)는 연 단위 Maddison 자료라 2022년까지만 있어 "
        "2024·2026 대회와 유고슬라비아는 ‘자료 없음’으로 뺐고, 서독·소련은 통일 독일·러시아 영역 GDP로 대신했다. "
        "차트 ⑦의 ‘평소 추세’는 개최 5\\~2년 전 흐름을 직선으로 늘린 것이라, 그 뒤 경기 순환이나 성장 둔화가 있으면 비교국 평균을 빼도 개최의 경제 효과라고 단정할 수 없다.\n"
        "- **종목별 메달 자료의 한계.** 2018\\~2026년은 나라별 합계가 공식 메달표와 모두 일치하지만, 1896\\~2016년은 선수 단위 원자료에서 다시 센 값이라 "
        "대회 전체로는 공식 메달표의 97\\~106%이고 나라별로는 몇 개씩 다를 수 있다(도핑으로 박탈·재배정된 메달, 초기 대회의 혼성팀 등). 종목별 메달표는 개최국 효과 계산에 쓰지 않았다."
    )

# ── 13. 표와 내려받기 ───────────────────────────────────────
with st.container(key="step-download"):
    step_head("자료", "표와 내려받기")
    # 경제 효과: 개최 연도 1인당 GDP(차트 ⑥)와 구간별 추세 대비 편차, 개최국 − 비교국(차트 ⑦)
    econ_cols = {}
    if not econ.empty:
        econ_cols["1인당 GDP(2011년 국제달러)"] = view["label"].map(econ.set_index("label")["gdppc"]).round(0)
    for nm, ind in [("GDP", "gdp"), ("가계 소비", "hh")]:
        e = qev[qev["indicator"] == ind]
        for k, (lo, hi) in Q_WINDOWS.items():
            per = e[(e["rel"] >= lo) & (e["rel"] <= hi)].groupby("label")["gap"].mean()
            econ_cols[f"{nm} 추세 편차 {k}(%p)"] = view["label"].map(per)
    view_dl = view.assign(**econ_cols)
    table = view_dl.rename(columns={
        "year": "연도", "season": "대회", "city": "개최 도시", "country_ko": "개최국",
        "host_share": "개최 대회 점유율(%)", "base_share": "평소 수준(%)", "diff": "차이(%p)", "ratio": "배수",
        "n_before": "비교한 앞 대회 수", "n_after": "비교한 뒤 대회 수",
    }).drop(columns=["team", "label"]).round(2).sort_values("배수", ascending=False)
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption(
        "메달 효과 열 뒤에 경제 효과 열이 이어집니다. ‘1인당 GDP’는 차트 ⑥의 개최 연도 값(2022년까지), "
        "‘추세 편차’는 차트 ⑦처럼 대회마다 평소 추세에서 벗어난 정도를 구간 평균한 뒤 같은 분기 비교국 평균을 뺀 값입니다(0보다 크면 비교국보다 추세를 웃돎). "
        "빈칸은 자료가 없는 대회입니다(분기 자료는 OECD 회원국 위주, 1인당 GDP는 2022년까지)."
    )
    st.download_button(
        "현재 선택 CSV 저장", data=table.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"host_effect_{years[0]}_{years[1]}.csv", mime="text/csv",
    )
