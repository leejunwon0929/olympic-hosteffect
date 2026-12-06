from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import statsmodels.formula.api as smf
from scipy import stats as scipy_stats
import streamlit as st

st.set_page_config(page_title="올림픽 개최국 효과", page_icon="🏅", layout="wide")

HERE = Path(__file__).parent
SEASON_KO = {"Summer": "하계", "Winter": "동계"}
SEASON_EN = {ko: en for en, ko in SEASON_KO.items()}
SEASON_COLORS = {"하계": "#D55E00", "동계": "#0072B2"}  # 색맹 안전 두 색
BOYCOTT = {(1980, "Summer"), (1984, "Summer")}
INK = "#7B61FF"                    # 주 선·강조 표식 (보라: 하계 주황·동계 파랑과 구분)
MUTED = "#8A8F98"                  # 기준선·오차 막대·지시선
EDGE = "#FFFFFF"                   # 점 테두리
LOG_TICKS = [0.5, 0.7, 1, 1.5, 2, 3, 5, 10, 20]
SHARE_TICKS = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50]
CHART_H, MARGIN_T, MARGIN_B = 540, 60, 70
# 출전하지 않은 대회: 0%(실력)가 아니라 '자료 없음'으로 처리해 평소 수준 평균에서 뺀다
ABSENT = {
    (1920, "Summer"): ["GER"],
    (1924, "Summer"): ["GER"], (1924, "Winter"): ["GER"],
    (1948, "Summer"): ["GER", "JPN"], (1948, "Winter"): ["GER", "JPN"],
    (1980, "Summer"): ["USA", "GER", "CAN", "JPN", "KOR", "NOR", "CHN"],
    (1984, "Summer"): ["RUS"],
    (2024, "Summer"): ["RUS"],
    (2026, "Winter"): ["RUS"],
}
UPCOMING = [
    (2028, "Summer", "로스앤젤레스", "USA", "미국"),
    (2030, "Winter", "프렌치 알프스", "FRA", "프랑스"),
    (2032, "Summer", "브리즈번", "AUS", "호주"),
    (2034, "Winter", "솔트레이크시티", "USA", "미국"),
]
PRED_LEVEL = 0.80
# OECD 분기 국민계정의 나라 코드 (중국·러시아·유고슬라비아는 이 자료에 없음)
QNA_ISO = {"GBR": "GBR", "FIN": "FIN", "AUS": "AUS", "ITA": "ITA", "JPN": "JPN", "MEX": "MEX", "GER": "DEU", "CAN": "CAN",
           "USA": "USA", "KOR": "KOR", "ESP": "ESP", "GRE": "GRC", "BRA": "BRA", "FRA": "FRA", "SUI": "CHE", "NOR": "NOR", "AUT": "AUT"}
ISO_KO = {"AUS": "호주", "AUT": "오스트리아", "BEL": "벨기에", "BRA": "브라질", "CAN": "캐나다", "CHE": "스위스", "DEU": "독일",
          "ESP": "스페인", "FIN": "핀란드", "FRA": "프랑스", "GBR": "영국", "GRC": "그리스", "ITA": "이탈리아", "JPN": "일본",
          "KOR": "대한민국", "MEX": "멕시코", "NLD": "네덜란드", "NOR": "노르웨이", "SWE": "스웨덴", "USA": "미국"}
# 개최 분기: 하계 3분기, 동계 1분기가 기본. 예외는 실제 개최 시기 (도쿄 2020은 2021년 7~8월에 열림)
GAMES_Q = {(1956, "Summer"): (1956, 4), (1964, "Summer"): (1964, 4), (1968, "Summer"): (1968, 4), (2020, "Summer"): (2021, 3)}
INDICATORS = {"GDP": "gdp", "가계 소비": "hh", "투자 (총고정자본형성)": "gfcf"}
IND_SHORT = {"gdp": "GDP", "hh": "가계 소비", "gfcf": "투자"}
MIN_PEERS = 5                      # 경제 비교에 필요한 최소 비교국 수
PRE, POST = (-9, -1), (0, 8)      # 개최 전 2년: 9분기 전 → 1분기 전, 개최 후 2년: 개최 분기 → 8분기 뒤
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
}

# ── 0. 화면 스타일 ───────────────────────────────────────────
st.html(f"""
<style>
:root {{ --ink: {INK}; --muted: {MUTED}; --ease: cubic-bezier(.2,.7,.2,1); }}
[data-testid="stMainBlockContainer"] {{ padding-top: 1.5rem; padding-bottom: 3rem; }}
/* 한글을 낱말 중간에서 줄바꿈하지 않음 */
:is([data-testid="stMarkdownContainer"], [data-testid="stHeading"], [data-testid="stCaptionContainer"],
    [data-testid="stMetric"], [data-testid="stWidgetLabel"]) :is(p, li, h1, h2, h3, h4, span, label, div) {{
  word-break: keep-all !important; overflow-wrap: anywhere; }}
.eyebrow {{ color: var(--ink); font-weight: 700; font-size: .85rem; letter-spacing: .08em; margin: 1.2rem 0 -.75rem; }}
.hero-eyebrow {{ color: var(--ink); font-weight: 700; letter-spacing: .12em; font-size: .9rem; margin: 0; }}
.hero-title {{ font-size: clamp(1.9rem, 3.6vw, 2.8rem) !important; line-height: 1.15 !important;
              font-weight: 800 !important; padding: .4rem 0 .8rem !important; }}
.hero-lead {{ font-size: 1.15rem; line-height: 1.7; max-width: 50rem; margin: 0 0 .4rem; }}
.finding-num {{ font-size: 2rem; font-weight: 800; color: var(--ink); line-height: 1; margin: 0; }}
[class*="st-key-finding-"] {{ border-left: 4px solid var(--ink) !important; }}
[data-testid="stTabs"] button p {{ font-size: 1.05rem; font-weight: 600; }}
.st-key-page-nav [data-testid="stPageLink"] a {{ border: 1px solid rgba(128,128,128,.35); border-radius: .6rem;
  padding: .7rem 1rem; justify-content: center; }}
.st-key-page-nav [data-testid="stPageLink"] a p {{ font-size: 1.05rem; font-weight: 700; }}
@keyframes rise {{ from {{ opacity: 0; transform: translateY(20px); }} to {{ opacity: 1; transform: none; }} }}
.st-key-hero > * {{ animation: rise .7s var(--ease) both; }}
.st-key-hero > *:nth-child(2) {{ animation-delay: .1s; }}
.st-key-hero > *:nth-child(3) {{ animation-delay: .2s; }}
.st-key-hero > *:nth-child(n+4) {{ animation-delay: .3s; }}
@media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ animation: none !important; }} }}
</style>
""")


def step_head(eyebrow, title):
    """차트 제목: 작은 안내 문구 + 제목."""
    st.markdown(f"<p class='eyebrow'>{eyebrow}</p>", unsafe_allow_html=True)
    st.subheader(title, anchor=False)


def finish_layout(fig, height=CHART_H, legend=True):
    """차트 공통: 높이·여백 고정, 범례는 그림 위 가로 한 줄."""
    fig.update_layout(height=height, margin=dict(t=MARGIN_T, b=MARGIN_B))
    if legend:
        fig.update_layout(legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom", title=None))
    return fig


# ── 1. 자료 ─────────────────────────────────────────────────
@st.cache_data
def load_data():
    medals = pd.read_csv(HERE / "medals.csv", encoding="utf-8-sig")
    hosts = pd.read_csv(HERE / "hosts.csv", encoding="utf-8-sig")
    gdp = pd.read_csv(HERE / "gdp.csv", encoding="utf-8-sig")
    sport = pd.read_csv(HERE / "sport_medals.csv", encoding="utf-8-sig")
    qna = pd.read_csv(HERE / "qna.csv", encoding="utf-8-sig")
    return medals, hosts, gdp, sport, qna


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
            b_vals = [v for v in (s[(y, season, r["team"])] for y in before) if pd.notna(v)]
            a_vals = [v for v in (s[(y, season, r["team"])] for y in after) if pd.notna(v)]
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


def ann_growth(w, iso, t_from, t_to):
    """분기 t_from → t_to 실질 물량지수의 연율 환산 성장률(%). 양 끝 중 하나라도 없으면 NaN."""
    if iso not in w.columns:
        return np.nan
    a, b = w[iso].get(t_from), w[iso].get(t_to)
    if pd.isna(a) or pd.isna(b):
        return np.nan
    return (np.exp(np.log(b / a) * 4 / (t_to - t_from)) - 1) * 100


def peer_isos(w, iso, t0):
    """비교국: 개최국을 뺀 나라 중 개최 9분기 전(t0 + PRE[0]) 자료가 있는 나라."""
    row = w.reindex([t0 + PRE[0]])
    return [c for c in w.columns if c != iso and row[c].notna().all()]


@st.cache_data
def growth_table(qna, view_keys, ind):
    """개최국별: 개최 전 2년·개최 후 2년 연 성장률과, 같은 기간 비교국 평균 성장률.
    비교국 = 개최국을 뺀 나라 중 개최 9분기 전 자료가 있는 나라 (‘대회 하나 자세히’ 차트의 비교국과 같은 기준)."""
    w = qna_wide(qna)[ind]
    rows = []
    for label, year, season, team in view_keys:
        iso = QNA_ISO.get(team)
        if iso is None or iso not in w.columns:
            continue
        t0 = games_t(year, SEASON_EN[season])
        peers = peer_isos(w, iso, t0)
        if len(peers) < MIN_PEERS:   # 비교국이 너무 적으면 ‘비교국 평균’이 의미가 없어 뺀다 (1960 스쿼밸리: 1개국)
            continue
        r = {"label": label, "year": year, "season": season, "iso": iso, "t0": t0}
        for nm, (a, b) in {"pre": PRE, "post": POST}.items():
            r[f"{nm}_host"] = ann_growth(w, iso, t0 + a, t0 + b)
            pv = [v for v in (ann_growth(w, c, t0 + a, t0 + b) for c in peers) if pd.notna(v)]
            r[f"{nm}_peer"] = np.mean(pv) if pv else np.nan
            r[f"{nm}_gap"] = r[f"{nm}_host"] - r[f"{nm}_peer"]
        rows.append(r)
    g = pd.DataFrame(rows, columns=["label", "year", "season", "iso", "t0", "pre_host", "pre_peer", "pre_gap",
                                    "post_host", "post_peer", "post_gap"])
    g = g.dropna(subset=["pre_gap"])
    g["change"] = g["post_gap"] - g["pre_gap"]
    return g


# ── 2. 위젯 (사이드바: 모든 페이지 공통) ─────────────────────────────────────────────────
medals, hosts, gdp_raw, sport_medals, qna_raw = load_data()
with st.sidebar:
    st.header("조건 고르기")
    years = st.slider("기간 (개최 연도)", 1896, 2026, (1948, 2026), step=2)
    season_pick = st.selectbox("대회 종류", ["하계 + 동계", "하계", "동계"])
    medal_pick = st.selectbox("메달 기준", ["전체 메달", "금메달"])
    col = "total" if medal_pick == "전체 메달" else "gold"
    k = st.slider("‘평소 수준’으로 쓸 앞뒤 대회 수", 1, 3, 2,
                  help="2이면 직전 2개 + 직후 2개 대회 점유율의 평균과 비교합니다.")
    drop_boycott = st.checkbox("보이콧 대회(1980 모스크바·1984 LA) 빼기", value=False,
                               help="두 대회를 개최 대회와 비교 대상 모두에서 뺍니다. 경쟁국이 빠져 개최국 점유율이 부풀었을 수 있기 때문입니다.")
    effect_view = st.selectbox("메달 효과 표시 방식", ["배수 (개최 ÷ 평소)", "차이 (개최 − 평소, %p)"])
    country_names = sorted(hosts["country_ko"].unique())
    focus_name = st.selectbox("중심 국가", ["(없음)"] + country_names, index=1 + country_names.index("대한민국"),
                              help="고른 나라를 모든 차트에서 ★로 강조하고, 나라별 차트(나라별 메달 추이·종목별 메달·세 지표 한눈에)의 나라로 씁니다.")
    st.caption("차트 종류와 경제 지표는 각 페이지 안에서 고릅니다.")
focus_team = None if focus_name == "(없음)" else hosts.loc[hosts["country_ko"] == focus_name, "team"].iloc[0]

shares = share_table(medals, hosts, col)
effects = host_effects(shares, hosts, k, drop_boycott)
view = effects[effects["year"].between(*years)]
if season_pick != "하계 + 동계":
    view = view[view["season"] == season_pick]
is_ratio = effect_view.startswith("배수")
xcol = "ratio" if is_ratio else "diff"
ref = 1 if is_ratio else 0          # '효과 없음' 기준선

# ── 3. 첫 화면: 질문·대상·출처 ───────────────────────────────
with st.container(key="hero"):
    st.markdown("<p class='hero-eyebrow'>OLYMPIC HOST EFFECT · 1896–2026</p>", unsafe_allow_html=True)
    st.markdown("<h1 class='hero-title'>올림픽 개최국 효과: 메달 획득과 경제 중심으로</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p class='hero-lead'><b>올림픽을 개최하면 메달 획득과 경제(GDP·가계 소비·투자)가 그 나라의 평소보다 커질까?</b><br>"
        "다른 나라와 그냥 비교하면 원래 강한 나라가 앞서 보이므로, 메달은 <b>같은 나라의 평소 수준</b>과, "
        "경제는 <b>같은 나라의 개최 전후</b>를 같은 기간 다른 나라와 견주어 비교합니다.</p>",
        unsafe_allow_html=True,
    )
    st.caption(
        "대상: 올림픽 유치를 놓고 ‘개최하면 무엇을 얻나’를 따져 보려는 시민·학생과 스포츠 기자 · "
        "왼쪽 사이드바에서 조건을 바꾸면 모든 페이지의 숫자와 차트가 함께 바뀝니다."
    )
    with st.expander("데이터 출처와 집계 기준"):
        st.markdown(
            "**출처**\n"
            "- 메달표·대회 정보: GitHub moderndive/olympicAthletes 의 `data-raw` 폴더 (`medal_table_summary.csv`, `edition_metadata.csv`, CC BY 4.0, 원자료 Olympedia·rgriff23)\n"
            "- 종목별 메달: 1896\\~2016년은 같은 폴더의 `athlete_events_through_2026.csv`(선수 × 세부 종목). "
            "2018·2020·2022·2026년은 Olympedia 대회별 종목 메달표, 2024년은 olympics.com 메달 목록(GitHub taniki/paris2024-data)\n"
            "- 1인당 GDP: GitHub owid/co2-data 의 `owid-co2-data.csv` 중 GDP·인구 (Our World in Data, 원자료 Maddison Project, CC BY 4.0, 2011년 국제달러)\n"
            "- 분기 경제: OECD Data Explorer ‘Quarterly GDP and components - expenditure approach - volume and price indices’ "
            "(DF_QNA_EXPENDITURE_INDICES). GDP(B1GQ)·가계 최종소비지출·총고정자본형성(P51G), "
            "분기, 계절·근무일 조정, 연쇄 실질 물량지수(2020 = 100), 20개국\n\n"
            "**집계 기준**\n"
            "1. 1906년 중간 대회(IOC 비공인)와 1916·1940·1944년 취소 대회 제외\n"
            "2. 1956년 스톡홀름 승마(호주 검역 문제로 분리 개최)는 1956년 하계에 합치고, 개최국은 호주로 봄\n"
            "3. 나라 계보 통합: 독일 = 독일+서독, 러시아 = 소련+독립국가연합(1992)+러시아+ROC (동독과 중립 선수단은 따로)\n"
            "4. 메달을 못 딴 대회는 점유율 0%. 불참한 대회는 0이 아니라 ‘자료 없음’: 1920·1924·1948년 독일, 1948년 일본, "
            "1980 모스크바(미국·서독·캐나다·일본·한국·노르웨이·중국 보이콧), 1984 LA(소련 보이콧), 2024 파리·2026 밀라노(러시아 출전 정지)\n"
            "5. **평소 수준** = 같은 계절 직전 k개 + 직후 k개 대회 메달 점유율 평균 (불참 대회 제외, 2024·2026은 직후 대회가 없어 직전만)\n"
            "6. **메달 효과** = 개최 대회 메달 점유율 ÷ 평소 수준(배), 또는 개최 대회 점유율 − 평소 수준(%p)\n"
            "7. **경제 효과** = 개최국마다 ‘개최 전 2년(9분기 전 → 1분기 전)’과 ‘개최 후 2년(개최 분기 → 8분기 뒤)’의 "
            "연율 성장률을 구하고, 같은 기간 비교국(개최국을 뺀 나라 중 개최 9분기 전부터 자료가 있는 나라, 최대 19개국. 5개국 미만인 대회는 제외) 평균 성장률을 뺀 값"
            "(성장률 격차 = 개최국 − 비교국)을 개최 전후로 비교. "
            "개최 분기는 하계 3분기, 동계 1분기(1956 멜버른·1964 도쿄·1968 멕시코시티는 4분기, 도쿄 2020은 2021년 3분기)\n"
            "8. **1인당 GDP** = GDP ÷ 인구(개최 연도). 2023년 이후와 유고슬라비아는 자료 없음\n"
            "9. **종목별 메달**: 단체전은 메달 1개."
        )

if view.empty:
    st.warning("조건에 맞는 개최 대회가 없습니다. 기간을 넓히거나 대회 종류를 바꿔 보세요.")
    st.stop()

# ── 4. 요약 숫자 (메달 2개 + 경제 2개) ──────────────────────
valid = view[view["ratio"] > 0].copy()
valid["log_ratio"] = np.log(valid["ratio"])
n_up = int((view["diff"] > 0).sum())
med_diff = view["diff"].median()
geo, ci_lo, ci_hi = np.nan, np.nan, np.nan
if len(valid) >= 3:
    model = smf.ols("log_ratio ~ 1", data=valid).fit()   # 로그 배수의 평균 = 기하평균 배수
    geo = np.exp(model.params["Intercept"])
    ci_lo, ci_hi = np.exp(model.conf_int().loc["Intercept"])
view_keys = tuple(zip(view["label"], view["year"], view["season"], view["team"]))
grow = {ind: growth_table(qna_raw, view_keys, ind) for ind in INDICATORS.values()}


def econ_summary(g):
    gg = g.dropna(subset=["change"])
    return dict(n=len(gg), worse=int((gg["change"] < 0).sum()), med=gg["change"].median() if len(gg) else np.nan,
                faster=int((g["pre_gap"] > 0).sum()), n_pre=len(g))


esum = {ind: econ_summary(g) for ind, g in grow.items()}


def econ_dir(worse, n):
    """나빠진 대회 비율에 따라 방향을 말로: 3분의 2 이상이면 한쪽으로 기운 것으로 본다."""
    if not n:
        return "자료 없음"
    if worse / n >= 2 / 3:
        return "대체로 나빠졌습니다"
    if worse / n <= 1 / 3:
        return "대체로 좋아졌습니다"
    return "방향이 일정하지 않습니다"


econ_worse_all = sum(esum[i]["worse"] for i in esum)
econ_n_all = sum(esum[i]["n"] for i in esum)

c1, c2, c3, c4 = st.columns(4)
c1.metric("메달 점유율 오른 개최국", f"{n_up} / {len(view)}회", border=True)
c2.metric("메달 효과 (기하평균)", f"{geo:.2f}배" if np.isfinite(geo) else "계산 불가", border=True,
          help="개최 대회 점유율 ÷ 평소 수준을 로그로 평균한 뒤 되돌린 값" +
               (f". 95% 신뢰구간 {ci_lo:.2f}~{ci_hi:.2f}배, n = {len(valid)}" if np.isfinite(geo) else ""))
for c, ind in [(c3, "gdp"), (c4, "gfcf")]:
    s = esum[ind]
    c.metric(f"{IND_SHORT[ind]}: 개최 후 둔화", f"{s['worse']} / {s['n']}회" if s["n"] else "자료 없음", border=True,
             help="성장률 격차(개최국 − 비교국 평균 연 성장률)가 개최 전 2년보다 개최 후 2년에 작아진 대회 수 (경제 페이지 ‘세 지표 한눈에’의 주황 칸)")
if np.isfinite(geo):
    st.caption(f"메달 효과의 95% 신뢰구간은 {ci_lo:.2f}\\~{ci_hi:.2f}배로, "
               + ("구간 전체가 ‘효과 없음’(1배)보다 위에 있습니다. " if ci_lo > 1 else "‘효과 없음’(1배)을 포함합니다. ")
               + (f"경제는 개최 전후 비교가 가능한 {esum['gdp']['n']}회 중 GDP {esum['gdp']['worse']}회, 투자 {esum['gfcf']['worse']}회에서 "
                  f"개최 후 성장이 나빠져, 세 지표를 합쳐 보면 {econ_dir(econ_worse_all, econ_n_all)}." if esum["gdp"]["n"] else ""))
nav_slot = st.container(key="page-nav")   # 페이지 이동 버튼은 숫자 박스 아래에 (맨 아래에서 채움)


# ── 5. 페이지들이 함께 쓰는 계산 ────────────────────────────
# A2: 개최 전후 대회 패턴 (앞뒤 3개 대회 평균 = 1)
rel_rows = []
sidx = shares.set_index(["year", "season", "team"])["share"]
for _, r in view.iterrows():
    season_en = SEASON_EN[r["season"]]
    yrs = sorted(hosts.loc[hosts["season"] == season_en, "year"])
    i = yrs.index(r["year"])
    around = {rel: yrs[i + rel] for rel in range(-3, 4) if 0 <= i + rel < len(yrs)}
    others = [v for v in (sidx[(y, season_en, r["team"])] for rel, y in around.items() if rel != 0) if pd.notna(v)]
    norm = np.mean(others) if others else np.nan
    if not norm or not np.isfinite(norm):
        continue
    for rel, y in around.items():
        v = sidx[(y, season_en, r["team"])]
        if pd.notna(v):
            rel_rows.append({"rel": rel, "value": v / norm})
stat = pd.DataFrame(rel_rows, columns=["rel", "value"]).groupby("rel")["value"].agg(["mean", "median", "std", "count"]).reset_index()
stat["ci"] = np.where(stat["count"] > 1, scipy_stats.t.ppf(0.975, (stat["count"] - 1).clip(lower=1)) * stat["std"] / np.sqrt(stat["count"]), 0)
pk = stat.set_index("rel")
has_pk = {-1, 0, 1} <= set(pk.index)


def rel_name(rel):
    return "개최 대회" if rel == 0 else f"개최 {abs(rel)}회 {'전' if rel < 0 else '후'}"


# 직후 대회에 효과가 얼마나 남는지: 개최 대회 효과(1배 초과분)의 3분의 1 미만이면 ‘거의 남지 않음’
after_txt = ""
if has_pk:
    _peak, _after = pk.at[0, "mean"] - 1, pk.at[1, "mean"] - 1
    after_txt = ("직후 대회에는 거의 남지 않습니다" if _peak > 0 and _after < _peak / 3
                 else "직후 대회에도 일부 남습니다")

# A3: 평소 수준과 개최 대회 점유율의 관계 (로그-로그 회귀)
pos = view[(view["base_share"] > 0) & (view["host_share"] > 0)].copy()
fit3, r_lr, big_geo, n_big = None, np.nan, np.nan, 0
if len(pos) >= 5:
    fit3 = smf.ols("ly ~ lx", data=pd.DataFrame({"lx": np.log(pos["base_share"]), "ly": np.log(pos["host_share"])})).fit()
    r_lr = scipy_stats.pearsonr(np.log(pos["base_share"]), np.log(pos["host_share"] / pos["base_share"]))[0]
    big = pos[pos["base_share"] >= 5]
    n_big = len(big)
    big_geo = np.exp(np.log(big["host_share"] / big["base_share"]).mean()) if n_big else np.nan

team_ko = dict(zip(hosts["team"], hosts["country_ko"]))


def pick_country(key):
    """나라별 차트의 나라: 사이드바 ‘중심 국가’를 쓰고, ‘(없음)’이면 이 자리에서 고른다."""
    if focus_team is not None:
        st.caption(f"나라: **{focus_name}** (사이드바 ‘중심 국가’에서 바꿀 수 있습니다)")
        return focus_name, focus_team
    name = st.selectbox("나라", country_names, index=country_names.index("대한민국"), key=key)
    return name, hosts.loc[hosts["country_ko"] == name, "team"].iloc[0]


def rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


# ══ 메달 차트들 ═════════════════════════════════════════════
def chart_a1():
    d = view.dropna(subset=[xcol]).sort_values(xcol).copy()
    if is_ratio:
        d = d[d["ratio"] > 0]
    has_focus = focus_team is not None and (d["team"] == focus_team).any()
    d["ylab"] = np.where(d["team"] == focus_team, "★ " + d["label"], d["label"])
    step_head("얼마나 더 땄나", f"개최 대회별 메달 효과 ({len(d)}회)")
    fig = go.Figure()
    for season, color in SEASON_COLORS.items():
        part = d[d["season"] == season]
        if part.empty:
            continue
        # 막대 대신 ‘효과 없음’ 선에서 값까지 잇는 굵은 선 (로그 눈금에서도 항상 그려짐). 중심 국가가 있으면 나머지는 흐리게
        for is_f, sub in [(False, part[part["team"] != focus_team]), (True, part[part["team"] == focus_team])]:
            if sub.empty:
                continue
            xs, ys = [], []
            for _, r in sub.iterrows():
                xs += [ref, r[xcol], None]
                ys += [r["ylab"], r["ylab"], None]
            c_ = color if (is_f or not has_focus) else rgba(color, 0.35)
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=c_, width=9), name=season,
                                     legendgroup=season, showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", line=dict(color=color, width=9), name=season,
                                 legendgroup=season))   # 범례는 진한 색으로
        fig.add_trace(go.Scatter(
            x=part[xcol], y=part["ylab"], mode="markers", showlegend=False, legendgroup=season,
            marker=dict(size=np.where(part["team"] == focus_team, 13, 9), symbol=np.where(part["team"] == focus_team, "star", "circle"),
                        color=color, line=dict(width=1, color=EDGE)),
            customdata=np.stack([part["host_share"], part["base_share"]], axis=1),
            hovertemplate="%{y}<br>개최 대회 %{customdata[0]:.2f}% · 평소 %{customdata[1]:.2f}%"
                          + ("<br>%{x:.2f}배" if is_ratio else "<br>%{x:+.2f}%p") + "<extra></extra>"))
    fig.add_vline(x=ref, line_dash="dash", line_color=MUTED)
    fig.add_annotation(x=np.log10(ref) if is_ratio else ref, y=1, yref="paper", yanchor="bottom",
                       text="효과 없음", showarrow=False, font=dict(color=MUTED))
    fig.update_layout(
        xaxis=dict(title="개최 대회 점유율 ÷ 평소 수준 (배, 로그 눈금)" if is_ratio else "개최 대회 점유율 − 평소 수준 (%p)",
                   type="log" if is_ratio else "linear", tickvals=LOG_TICKS if is_ratio else None),
        yaxis=dict(categoryorder="array", categoryarray=d["ylab"].tolist(), tickfont=dict(size=11)),
    )
    st.plotly_chart(finish_layout(fig, height=max(CHART_H, 21 * len(d) + 120)), width="stretch")
    st.caption(f"{len(view)}회 중 {n_up}회에서 점유율이 평소보다 높았고, 점유율 차이의 중앙값은 {med_diff:+.2f}%p입니다. "
               "평소 점유율이 작은 나라는 배수가 크게 나오므로(예: 1972 삿포로·일본), 사이드바에서 ‘차이(%p)’ 보기와 함께 확인하세요.")


def chart_a2():
    step_head("언제 나타나나", "개최 전후 대회의 메달 점유율")
    fig = go.Figure(go.Scatter(
        x=stat["rel"], y=stat["mean"], mode="lines+markers", name="산술평균 (95% 신뢰구간)",
        error_y=dict(type="data", array=stat["ci"], color=MUTED, thickness=1.5, width=6),
        line=dict(color=INK, width=2.5), marker=dict(size=10, color=INK, line=dict(width=1.5, color=EDGE)),
        text=stat["rel"].map(rel_name), customdata=stat["count"],
        hovertemplate="%{text} 산술평균: %{y:.2f}배 (n=%{customdata})<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=stat["rel"], y=stat["median"], mode="lines+markers", name="중앙값",
        line=dict(color=MUTED, width=2, dash="dot"), marker=dict(size=8, color=MUTED, symbol="diamond"),
        text=stat["rel"].map(rel_name), customdata=stat["count"],
        hovertemplate="%{text} 중앙값: %{y:.2f}배 (n=%{customdata})<extra></extra>"))
    fig.add_hline(y=1, line_dash="dash", line_color=MUTED, annotation_text="앞뒤 대회 평균",
                  annotation_position="top left", annotation_font_color=MUTED)
    fig.update_layout(xaxis=dict(title="개최 대회 기준 몇 번째 대회인가 (개최 대회 = 0)", tickmode="linear", dtick=1),
                      yaxis=dict(title="앞뒤 3개 대회 평균 대비 (배)", rangemode="tozero"))
    st.plotly_chart(finish_layout(fig, height=600), width="stretch")
    if has_pk:
        st.caption(f"직전 대회 {pk.at[-1, 'mean']:.2f}배 → 개최 대회 {pk.at[0, 'mean']:.2f}배(중앙값 {pk.at[0, 'median']:.2f}배) → "
                   f"직후 대회 {pk.at[1, 'mean']:.2f}배. 효과는 개최한 그 대회에 가장 크고, {after_txt}. "
                   "산술평균이 중앙값보다 높으면 소수의 큰 배수가 평균을 끌어올린 것입니다.")


def chart_a3():
    step_head("누구에게 나타나나", "평소 수준 대비 개최 대회 메달 점유율")
    if pos.empty:
        st.info("점유율이 0보다 큰 개최 대회가 없습니다.")
        return
    chart_col, text_col = st.columns([3, 2], gap="large", vertical_alignment="center")
    with chart_col:
        fig = px.scatter(pos, x="base_share", y="host_share", color="season", color_discrete_map=SEASON_COLORS,
                         hover_name="label", hover_data={"base_share": ":.2f", "host_share": ":.2f", "season": False},
                         labels={"base_share": "평소 수준 점유율 (%, 로그 눈금)", "host_share": "개최 대회 점유율 (%, 로그 눈금)", "season": "대회"})
        fig.update_traces(marker=dict(size=11, line=dict(width=1, color=EDGE)))
        lo = float(min(pos["base_share"].min(), pos["host_share"].min())) * 0.7
        hi = float(max(pos["base_share"].max(), pos["host_share"].max())) * 1.4
        fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="평소와 같음",
                                 line=dict(color=MUTED, dash="dash"), hoverinfo="skip"))
        fp = pos[pos["team"] == focus_team]
        if not fp.empty:
            fig.add_trace(go.Scatter(x=fp["base_share"], y=fp["host_share"], mode="markers", name=focus_name,
                                     marker=dict(symbol="star", size=18, color=INK, line=dict(width=1, color=EDGE)),
                                     text=fp["city"] + " " + fp["year"].astype(str),
                                     hovertemplate="%{text}<br>평소 %{x:.2f}% → 개최 %{y:.2f}%<extra></extra>"))
            # 라벨은 점 위에 얹지 않고, 점이 없는 오른쪽 아래 구석(점선 한참 아래)에 한 줄씩 쌓아 지시선으로 잇는다.
            # 위치를 축 좌표로 고정해 어느 나라를 골라도(점이 오른쪽 위에 몰린 미국 등) 그림 밖으로 잘리지 않는다.
            # 글자색은 지정하지 않아 라이트·다크 테마 글자색을 그대로 따르고, 지시선은 두 테마 모두에서 보이는 회색.
            span = np.log10(hi) - np.log10(lo)
            for i, (_, r) in enumerate(fp.sort_values("host_share").iterrows()):
                fig.add_annotation(x=np.log10(r["base_share"]), y=np.log10(r["host_share"]),
                                   text=f"<b>{r['city']} {r['year']}</b>", showarrow=True,
                                   arrowhead=0, arrowwidth=1.2, arrowcolor=MUTED, standoff=9,
                                   axref="x", ayref="y", ax=np.log10(hi) - 0.02 * span,
                                   ay=np.log10(lo) + (0.05 + 0.055 * i) * span,
                                   xanchor="right", yanchor="middle")
        if fit3 is not None:
            xs = np.linspace(np.log(pos["base_share"].min()), np.log(pos["base_share"].max()), 40)
            fig.add_trace(go.Scatter(x=np.exp(xs), y=np.exp(fit3.params["Intercept"] + fit3.params["lx"] * xs), mode="lines",
                                     name="회귀선 (최소제곱)", line=dict(color=INK, width=2), hoverinfo="skip"))
        fig.update_xaxes(type="log", range=[np.log10(lo), np.log10(hi)], tickvals=SHARE_TICKS)
        fig.update_yaxes(type="log", range=[np.log10(lo), np.log10(hi)], tickvals=SHARE_TICKS, scaleanchor="x", scaleratio=1)
        st.plotly_chart(finish_layout(fig, height=620), width="stretch")
    with text_col:
        st.markdown("**점선 위 = 평소보다 메달 점유율이 높음.** 두 축이 같은 로그 눈금이라, 점선에서 위로 떨어진 거리가 배수를 나타냅니다.")
        if fit3 is not None:
            st.markdown(
                f"거의 모든 점이 점선 위에 있습니다. 하지만 회귀선 기울기가 1보다 작은 {fit3.params['lx']:.2f}이라, "
                "**평소에 강한 나라일수록 점선에 가까워집니다.**")
            st.markdown(
                f"평소 점유율이 높을수록 배수가 작아지는 경향이 뚜렷합니다(상관계수 r = {r_lr:+.2f}, {len(pos)}회)."
                + (f" 평소 점유율이 5% 이상인 강국의 개최 {n_big}회만 따로 보면 기하평균 **{big_geo:.2f}배**로, "
                   f"전체 기하평균 {geo:.2f}배"
                   + ("보다 작지만 여전히 1배를 넘습니다." if big_geo < geo and big_geo > 1
                      else "보다 작고 1배에 가깝습니다." if big_geo < geo
                      else "와 비슷하거나 큽니다.") if n_big else ""))
        st.caption("작은 분모(평소 점유율이 낮은 나라)에서 배수가 크게 튀는 효과도 섞여 있습니다. 점유율 0%인 경우는 로그 눈금에 그릴 수 없어 뺐습니다.")


def chart_a4():
    focus, team = pick_country("focus")
    step_head("나라 하나", f"{focus}의 {medal_pick} 점유율 추이 (★ = 직접 개최)")
    line = shares[(shares["team"] == team) & shares["year"].between(*years)].copy()
    line["season"] = line["season"].map(SEASON_KO)
    if season_pick != "하계 + 동계":
        line = line[line["season"] == season_pick]
    line = line.sort_values("year")
    fig = px.line(line, x="year", y="share", color="season", markers=True, color_discrete_map=SEASON_COLORS,
                  labels={"year": "개최 연도", "share": f"{medal_pick} 점유율 (%)", "season": "대회"})
    fig.update_traces(line_width=2, marker_size=7)
    hosted = line.merge(hosts.assign(season=hosts["season"].map(SEASON_KO))[["year", "season", "team", "city"]],
                        on=["year", "season", "team"])
    fig.add_trace(go.Scatter(x=hosted["year"], y=hosted["share"], mode="markers+text", name="개최 대회",
                             marker=dict(symbol="star", size=16, color=INK, line=dict(width=1, color=EDGE)),
                             text=hosted["city"], textposition="top center", hovertemplate="%{text} %{x}<br>%{y:.2f}%"))
    fig.update_yaxes(rangemode="tozero")
    st.plotly_chart(finish_layout(fig, height=560), width="stretch")
    mine = view[view["team"] == team].sort_values("year")
    if mine.empty:
        st.caption(f"선택한 기간·대회 종류에 {focus}의 개최 대회가 없습니다. 선이 끊긴 곳은 불참한 대회입니다.")
    else:
        cols = st.columns(min(len(mine), 4))
        for c, (_, r) in zip(cols * 4, mine.iterrows()):
            c.metric(f"{r['city']} {r['year']}", f"{r['ratio']:.2f}배" if pd.notna(r["ratio"]) else "—", border=True,
                     delta=f"{r['diff']:+.2f}%p" if pd.notna(r["diff"]) else None,
                     help=f"평소 {r['base_share']:.2f}% → 개최 대회 {r['host_share']:.2f}%")
        st.caption("선이 끊긴 곳은 불참한 대회입니다.")


def chart_a5():
    games = (hosts.assign(season_ko=hosts["season"].map(SEASON_KO))
                  .sort_values(["year", "season"], ascending=[False, True]).reset_index(drop=True))
    games["glabel"] = games["year"].astype(str) + " " + games["season_ko"] + " · " + games["city"]
    _cov = (sport_medals.groupby(["year", "season"])["total"].sum() / medals.groupby(["year", "season"])["total"].sum()).fillna(0)
    games["cov"] = [_cov.get((y, SEASON_EN[s]), 0) for y, s in zip(games["year"], games["season_ko"])]
    c0, cg, ct = st.columns(3)
    with c0:
        focus, team = pick_country("focus")
    own = games[(games["team"] == team) & (games["cov"] >= 0.95)]
    g_default = int(own.index[0]) if not own.empty else 0
    g_label = cg.selectbox("대회", games["glabel"].tolist(), index=g_default, key=f"sport_game_{team}")
    g_row = games[games["glabel"] == g_label].iloc[0]
    g_season = SEASON_EN[g_row["season_ko"]]
    g_med = medals[(medals["year"] == g_row["year"]) & (medals["season"] == g_season)].sort_values("total", ascending=False)
    t_opts = g_med["team"].tolist()
    t_default = t_opts.index(team) if team in t_opts else (t_opts.index(g_row["team"]) if g_row["team"] in t_opts else 0)
    t_pick = ct.selectbox("메달을 볼 나라 (메달 수 순)", t_opts, index=t_default, key=f"sport_team_{g_label}_{team}",
                          format_func=lambda t: f"{team_ko.get(t, t)} ({t})" if t in team_ko else t)
    who = team_ko.get(t_pick, t_pick)
    step_head("어떤 종목에서", f"{g_label} · {who}의 종목별 메달")
    sp = sport_medals[(sport_medals["year"] == g_row["year"]) & (sport_medals["season"] == g_season)
                      & (sport_medals["team"] == t_pick)].copy()
    off = g_med[g_med["team"] == t_pick].iloc[0]
    # 같은 나라의 같은 계절 직전·직후 대회와 비교해, 이 대회에서만 메달이 나온 종목을 표시
    yrs = sorted(hosts.loc[hosts["season"] == g_season, "year"])
    i = yrs.index(g_row["year"])
    nb = [y for y in (yrs[i - 1] if i > 0 else None, yrs[i + 1] if i + 1 < len(yrs) else None) if y]
    other = set(sport_medals[(sport_medals["season"] == g_season) & sport_medals["year"].isin(nb)
                             & (sport_medals["team"] == t_pick)]["sport"])
    mm1, mm2, mm3 = st.columns(3)
    mm1.metric(f"{who} 메달 (공식 메달표)", f"{int(off['total'])}개", border=True,
               help=f"금 {int(off['gold'])} · 은 {int(off['silver'])} · 동 {int(off['bronze'])}")
    mm2.metric("메달을 딴 종목 수", f"{sp['sport'].nunique()}개", border=True)
    new_sp = sorted(set(sp["sport"]) - other) if nb else []
    mm3.metric("앞뒤 대회에는 메달이 없던 종목", f"{len(new_sp)}개" if nb else "—", border=True,
               help=("비교한 대회: " + ", ".join(map(str, nb))) if nb else None)
    if sp.empty:
        st.info("이 대회의 종목별 원자료에 이 나라의 메달 기록이 없습니다.")
    else:
        sp["종목"] = sp["sport"].map(SPORT_KO).fillna(sp["sport"])
        sp["종목"] = np.where(sp["sport"].isin(new_sp), sp["종목"] + " ★", sp["종목"])
        sp = sp.sort_values("total")
        fig = go.Figure()
        for med_ko, med_col in [("금", "gold"), ("은", "silver"), ("동", "bronze")]:
            fig.add_trace(go.Bar(y=sp["종목"], x=sp[med_col], name=med_ko, orientation="h",
                                 marker=dict(color=MEDAL_COLORS[med_ko], line=dict(width=0)),
                                 hovertemplate="%{y} " + med_ko + " %{x}개<extra></extra>"))
        fig.update_layout(barmode="stack", legend=dict(traceorder="normal"),
                          xaxis=dict(title="메달 수 (개)", dtick=1 if sp["total"].max() <= 10 else None),
                          yaxis=dict(title=None, categoryorder="array", categoryarray=sp["종목"].tolist()))
        st.plotly_chart(finish_layout(fig, height=max(420, 30 * len(sp) + 160)), width="stretch")
    gap_n = int(off["total"]) - int(sp["total"].sum())
    st.caption(f"{g_label}의 개최국은 {team_ko.get(g_row['team'], g_row['team'])}입니다. "
               + ("★ = 같은 계절 직전·직후 대회(" + ", ".join(map(str, nb)) + ")에서는 이 나라가 메달을 따지 못한 종목. " if nb else "")
               + (f"종목별 합계({int(sp['total'].sum())}개)가 공식 메달표와 {abs(gap_n)}개 다릅니다(선수 단위 원자료와 공식 메달표의 차이). " if gap_n else "")
               + "단체전은 선수 수와 관계없이 메달 1개로 셉니다.")


def chart_a6():
    step_head("다음 개최국", "다음 개최국은 메달을 몇 개 딸까?")
    n_base = 2 * k
    totals = medals.groupby(["year", "season"])[col].sum()
    pool = effects[effects["year"].between(*years) & (effects["ratio"] > 0) & (effects["base_share"] > 0)]
    rows = []
    for p_year, p_season, p_city, p_team, p_ko in UPCOMING:
        pp = pool[pool["season"] == SEASON_KO[p_season]]
        hosted_yrs = hosts.loc[(hosts["team"] == p_team) & (hosts["season"] == p_season), "year"]
        past = shares[(shares["team"] == p_team) & (shares["season"] == p_season) & ~shares["year"].isin(hosted_yrs)]
        past = past.dropna(subset=["share"]).sort_values("year").tail(n_base)
        if len(pp) < 5 or past.empty or past["share"].mean() <= 0:
            continue
        mp = smf.ols("ly ~ lx", data=pd.DataFrame({"ly": np.log(pp["ratio"]), "lx": np.log(pp["base_share"])})).fit()
        base_sh = past["share"].mean()
        fr = mp.get_prediction(pd.DataFrame({"lx": [np.log(base_sh)]})).summary_frame(alpha=1 - PRED_LEVEL)
        last_year = totals.loc[(slice(None), p_season)].index.max()
        base_cnt = base_sh / 100 * totals.loc[(last_year, p_season)]
        rows.append({"label": f"{p_year} {p_city} · {p_ko}", "season": SEASON_KO[p_season], "base": base_cnt,
                     "mult": np.exp(fr["mean"].iloc[0]), "pred": base_cnt * np.exp(fr["mean"].iloc[0]),
                     "lo": base_cnt * np.exp(fr["obs_ci_lower"].iloc[0]), "hi": base_cnt * np.exp(fr["obs_ci_upper"].iloc[0]),
                     "base_from": f"{past['year'].min()}~{past['year'].max()}", "n": len(pp)})
    if not rows:
        st.info("선택한 기간에 같은 계절 개최 대회가 5회 미만이라 예측하지 않습니다. 기간을 넓혀 보세요.")
        return
    pred = pd.DataFrame(rows)
    for c, (_, r) in zip(st.columns(len(pred)), pred.iterrows()):
        c.metric(r["label"], f"약 {r['pred']:.0f}개", border=True, delta=f"{r['pred'] - r['base']:+.0f}개 (개최 안 할 때 대비)",
                 help=f"평소 수준 {r['base']:.0f}개({r['base_from']}년 대회 기준) × 적용 배수 {r['mult']:.2f}배")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=pred["base"], y=pred["label"], mode="markers", name="개최하지 않을 때 (평소 수준)",
                             marker=dict(size=13, symbol="circle-open", color=MUTED, line=dict(width=2)),
                             hovertemplate="%{y}<br>평소 수준 %{x:.0f}개<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=pred["pred"], y=pred["label"], mode="markers", name=f"개최국 예측 ({PRED_LEVEL:.0%} 예측구간)",
        marker=dict(size=15, color=INK, line=dict(width=1.5, color=EDGE)),
        error_x=dict(type="data", symmetric=False, array=pred["hi"] - pred["pred"], arrayminus=pred["pred"] - pred["lo"],
                     color=INK, thickness=2, width=8),
        customdata=np.stack([pred["lo"], pred["hi"], pred["mult"]], axis=1),
        hovertemplate="%{y}<br>예측 %{x:.0f}개 (%{customdata[0]:.0f}~%{customdata[1]:.0f}개)<br>적용 배수 %{customdata[2]:.2f}배<extra></extra>"))
    fig.update_layout(xaxis=dict(title=f"{medal_pick} 수 (개)", rangemode="tozero"), yaxis=dict(autorange="reversed", tickfont=dict(size=13)))
    st.plotly_chart(finish_layout(fig, height=520), width="stretch")
    st.caption(
        f"예상 메달 = 평소 수준(개최하지 않은 최근 {n_base}개 같은 계절 대회의 {medal_pick} 점유율 평균 × 가장 최근 대회의 전체 메달 수) × 적용 배수. "
        "적용 배수는 모든 나라에 같은 평균을 곱하지 않고, ‘평소 실력 대비’ 차트의 ‘평소 점유율이 클수록 배수가 작다’는 관계로 그 나라의 평소 수준에 맞춰 정했습니다. "
        f"가로 오차 막대는 한 나라 한 대회의 {PRED_LEVEL:.0%} 예측구간이라 넓습니다. 종목 수 변화(예: LA 2028의 신규 종목), 선수단 규모, 경쟁국 출전 여부는 반영하지 않은 단순 추정입니다.")


def chart_a7():
    step_head("경제력과 메달 효과", "개최국의 1인당 GDP와 메달 효과")
    gt = gdp_raw.assign(gdppc=gdp_raw["gdp"] / gdp_raw["population"]).set_index(["team", "year"])["gdppc"]
    econ = view.assign(gdppc=[gt.get((t, y), np.nan) for t, y in zip(view["team"], view["year"])]).dropna(subset=["gdppc"])
    e_plot = econ[econ["ratio"] > 0] if is_ratio else econ.dropna(subset=["diff"])
    if len(e_plot) < 5:
        st.info("1인당 GDP 자료가 있는 개최 대회가 5회 미만입니다.")
        return
    yv = np.log(e_plot["ratio"]) if is_ratio else e_plot["diff"]
    m6 = smf.ols("y ~ x", data=pd.DataFrame({"y": yv.to_numpy(), "x": np.log10(e_plot["gdppc"]).to_numpy()})).fit()
    fig = px.scatter(e_plot, x="gdppc", y=xcol, color="season", color_discrete_map=SEASON_COLORS, hover_name="label",
                     labels={"gdppc": "개최 연도 1인당 GDP (2011년 국제달러, 로그 눈금)", "season": "대회",
                             xcol: "메달 효과 (배, 로그 눈금)" if is_ratio else "메달 효과 (%p)"})
    fig.update_traces(marker=dict(size=11, line=dict(width=1, color=EDGE)))
    xs = np.linspace(np.log10(e_plot["gdppc"].min()), np.log10(e_plot["gdppc"].max()), 40)
    ys = m6.predict(pd.DataFrame({"x": xs}))
    fig.add_trace(go.Scatter(x=10 ** xs, y=np.exp(ys) if is_ratio else ys, mode="lines", name="회귀선 (최소제곱)",
                             line=dict(color=INK, width=2), hoverinfo="skip"))
    fig.add_hline(y=ref, line_dash="dash", line_color=MUTED)
    fig.update_xaxes(type="log")
    if is_ratio:
        fig.update_yaxes(type="log", tickvals=LOG_TICKS)
    st.plotly_chart(finish_layout(fig, height=580), width="stretch")
    b, (blo, bhi), p6 = m6.params["x"], m6.conf_int().loc["x"], m6.pvalues["x"]
    f = (lambda v: f"{10 ** v:.2f}배") if is_ratio else (lambda v: f"{v:+.2f}%p")
    if is_ratio:
        head = (f"1인당 GDP가 10배 높으면 메달 효과(배수)는 약 {10 ** b:.2f}배로 "
                f"{'줄어드는' if b < 0 else '늘어나는'} 경향입니다. ")
    else:
        head = (f"1인당 GDP가 10배 높으면 메달 효과는 약 {abs(b):.2f}%p "
                f"{'줄어드는' if b < 0 else '늘어나는'} 경향입니다. ")
    st.caption(
        head
        + f"하지만 95% 신뢰구간이 {f(blo)}\\~{f(bhi)}로 ‘차이 없음’({'1배' if is_ratio else '0%p'})"
        + ("을 포함하고" if (blo < 0 < bhi) else "을 벗어나고")
        + f" p = {p6:.2f}라, "
        + ("통계적으로 뚜렷한 관계는 아닙니다" if p6 >= 0.05 else "통계적으로 뚜렷한 관계입니다")
        + f"({len(e_plot)}회). 잘사는 나라는 대체로 평소 메달 점유율도 높아서, 이 기울기에는 "
          "‘강국일수록 배수가 작다’(‘평소 실력 대비’ 차트)는 효과가 섞여 있습니다. "
          "1인당 GDP 자료가 없는 2024 파리·2026 밀라노(자료가 2022년까지)와 1984 사라예보(유고슬라비아)는 뺐습니다."
    )


MEDAL_CHARTS = {
    "대회별 메달 효과": chart_a1,
    "개최 전후 대회": chart_a2,
    "평소 실력 대비": chart_a3,
    "나라별 메달 추이": chart_a4,
    "종목별 메달": chart_a5,
    "다음 개최국 예측": chart_a6,
    "경제력과 메달 효과": chart_a7,
}


# ══ 경제 차트들 ═════════════════════════════════════════════
def chart_b2(ind, ind_label):
    g = grow[ind]
    step_head("대회 하나 자세히", f"개최국과 비교국의 실제 {ind_label} 흐름")
    labels = g.sort_values("year")["label"].tolist()
    f_iso = QNA_ISO.get(focus_team) if focus_team else None
    own = g[g["iso"] == f_iso].sort_values("year")["label"].tolist() if f_iso else []
    if own:
        default = labels.index(own[0])
    else:
        default = labels.index("1988 서울 · 대한민국") if "1988 서울 · 대한민국" in labels else len(labels) - 1
    pick = st.selectbox("대회", labels, index=default, key=f"econ_game_{focus_name}")
    r = g[g["label"] == pick].iloc[0]
    w = qna_wide(qna_raw)[ind]
    rel = np.arange(PRE[0], POST[1] + 1)
    blk = w.reindex(int(r["t0"]) + rel)
    blk.index = rel
    normed = blk / blk.loc[PRE[0]] * 100
    host_line = normed[r["iso"]]
    peers = normed[peer_isos(w, r["iso"], int(r["t0"]))]
    peer_line = peers.mean(axis=1)
    peer_names = sorted(ISO_KO.get(c, c) for c in peers.columns)
    st.markdown(f"**비교국** = 개최국을 뺀 나라 중 개최 9분기 전부터 OECD 분기 자료가 있는 **{len(peer_names)}개국**의 단순 평균"
                " (아래 설명의 성장률, 결론·자료 표의 경제 값도 같은 나라들로 계산)  \n"
                f"<span style='opacity:0.75'>{' · '.join(peer_names)}</span>", unsafe_allow_html=True)
    st.info(f"**세로축은 {ind_label}의 크기(금액)가 아니라, 각 나라의 개최 9분기 전 값을 100으로 놓은 증감 지수입니다.** "
            "110이면 그 나라가 9분기 전보다 10% 늘었다는 뜻이고, 두 선의 높이 차이는 경제 규모가 아니라 늘어난 속도의 차이입니다. "
            "모든 선이 왼쪽 끝에서 100으로 같이 출발하는 것도 이 때문입니다.", icon=":material/info:")
    fig = go.Figure()
    fig.add_vrect(x0=PRE[0], x1=PRE[1], fillcolor=MUTED, opacity=0.10, line_width=0,
                  annotation_text="개최 전 2년", annotation_position="top left")
    fig.add_vrect(x0=POST[0], x1=POST[1], fillcolor=INK, opacity=0.07, line_width=0,
                  annotation_text="개최 후 2년", annotation_position="top left")
    fig.add_trace(go.Scatter(x=rel, y=peer_line, name="비교국 평균", mode="lines", line=dict(color=MUTED, dash="dash", width=2),
                             customdata=peer_line - 100, hovertemplate="비교국 %{y:.1f} (9분기 전보다 %{customdata:+.1f}%)<extra></extra>"))
    fig.add_trace(go.Scatter(x=rel, y=host_line, name=r["label"].split(" · ")[1], mode="lines+markers",
                             line=dict(color=SEASON_COLORS[r["season"]], width=3), marker_size=6,
                             customdata=host_line - 100, hovertemplate="개최국 %{y:.1f} (9분기 전보다 %{customdata:+.1f}%)<extra></extra>"))
    fig.update_layout(hovermode="x unified", xaxis=dict(title="개최 분기 기준 (0 = 개최 분기)", dtick=1, tickformat="+d"),
                      yaxis=dict(title=f"{ind_label} 증감 지수 (각 나라의 개최 9분기 전 = 100)"))
    st.plotly_chart(finish_layout(fig, height=560), width="stretch")
    post_txt = (f"개최 후 2년에는 개최국 연 {r['post_host']:.1f}% · 비교국 {r['post_peer']:.1f}% (격차 {r['post_gap']:+.1f}%p)로, "
                f"격차 변화는 {r['change']:+.1f}%p입니다." if pd.notna(r["post_gap"]) else "개최 후 2년 자료는 아직 없습니다.")
    st.caption(f"개최 전 2년에 개최국은 연 {r['pre_host']:.1f}%, 비교국 평균은 {r['pre_peer']:.1f}% 성장했습니다 (격차 = 개최국 − 비교국 = {r['pre_gap']:+.1f}%p). "
               + post_txt
               + ("" if pd.isna(r["change"]) else
                  f" 개최 후 격차가 {'줄었지만' if r['change'] < 0 else '커졌지만'}, 올림픽 때문인지 그 나라의 경기 순환"
                  "(고성장 둔화, 경기침체 회복 등) 때문인지는 이 자료만으로 가릴 수 없습니다."))


def chart_b3():
    step_head("세 지표 한눈에", "개최국별 비교국과의 성장률 격차 변화: GDP · 가계 소비 · 투자")
    tbl = pd.concat({IND_SHORT[i]: grow[i].set_index("label")["change"] for i in INDICATORS.values()}, axis=1)
    order = view.sort_values("year")["label"]
    tbl = tbl.reindex([lb for lb in order if lb in tbl.index]).dropna(how="all")
    if tbl.empty:
        st.info("선택한 조건에 분기 경제 자료가 있는 개최 대회가 없습니다.")
        return
    lim = float(np.nanmax(np.abs(tbl.to_numpy()))) if np.isfinite(np.nanmax(np.abs(tbl.to_numpy()))) else 1
    # 중심 국가의 개최 대회: 행 이름에 ★ + 굵게, 행 전체를 보라 테두리로 감싼다
    label_team = dict(zip(view["label"], view["team"]))
    is_f = [focus_team is not None and label_team.get(lb) == focus_team for lb in tbl.index]
    ylab = [f"<b>★ {lb}</b>" if f_ else lb for lb, f_ in zip(tbl.index, is_f)]
    fig = go.Figure(go.Heatmap(
        z=tbl.to_numpy(), x=tbl.columns, y=ylab, zmid=0, zmin=-lim, zmax=lim,
        colorscale=[[0, "#B35806"], [0.5, "#F7F7F7"], [1, "#542788"]],
        text=np.where(np.isnan(tbl.to_numpy()), "자료 없음", np.round(tbl.to_numpy(), 1).astype(str)),
        texttemplate="%{text}", hovertemplate="%{y}<br>%{x} 격차 변화 %{z:+.1f}%p<extra></extra>",
        colorbar=dict(title="%p", thickness=12)))
    # 테두리는 검정(바깥) + 흰색(안쪽) 두 겹: 주황·보라·흰 칸 어디에 겹쳐도, 라이트·다크 테마 어디서도 보인다
    for j, f_ in enumerate(is_f):
        if f_:
            x1 = len(tbl.columns) - 0.5
            fig.add_shape(type="rect", xref="x", yref="y", x0=-0.5, x1=x1, y0=j - 0.5, y1=j + 0.5,
                          line=dict(color="#111111", width=5), fillcolor="rgba(0,0,0,0)", layer="above")
            fig.add_shape(type="rect", xref="x", yref="y", x0=-0.5, x1=x1, y0=j - 0.5, y1=j + 0.5,
                          line=dict(color="#FFFFFF", width=1.5), fillcolor="rgba(0,0,0,0)", layer="above")
    fig.update_layout(yaxis=dict(autorange="reversed", tickfont=dict(size=12)), xaxis=dict(side="top"))
    st.plotly_chart(finish_layout(fig, height=max(520, 30 * len(tbl) + 120), legend=False), width="stretch")
    if any(is_f):
        st.caption(f"★ 굵은 테두리 = 중심 국가({focus_name})의 개최 대회")
    vals = tbl.to_numpy()[np.isfinite(tbl.to_numpy())]
    n_worse, n_cell = int((vals < 0).sum()), len(vals)
    verdict = econ_dir(n_worse, n_cell)
    st.caption("**칸의 값 = 개최 후 2년 격차 − 개최 전 2년 격차 (%p).** 여기서 **격차 = 그 2년 동안 개최국의 연 성장률 − 같은 기간 비교국 평균 연 성장률**입니다. "
               "보라는 개최 후 격차가 커짐(좋아짐), 주황은 작아짐(나빠짐). "
               f"값이 있는 {n_cell}칸 중 {n_worse}칸이 주황으로, "
               + ("대회·지표마다 방향이 엇갈려 올림픽이 경제를 한쪽으로 움직였다는 패턴은 보이지 않습니다."
                  if verdict == "방향이 일정하지 않습니다" else
                  f"{verdict.replace('습니다', '고')}, 다만 경기 순환 등 다른 원인이 섞여 있어 올림픽 때문이라고 단정할 수는 없습니다."))
    with st.expander("왜 이 값을 쓰나: 두 번 빼는 이유"):
        gx = grow["gdp"].dropna(subset=["change"]).set_index("label")
        ex_lab = "1988 서울 · 대한민국" if "1988 서울 · 대한민국" in gx.index else (gx.index[0] if len(gx) else None)
        ex = ""
        if ex_lab is not None:
            e_ = gx.loc[ex_lab]
            ex = (f"\n\n**예: {ex_lab} (GDP)** · 개최 전 2년 개최국 연 {e_['pre_host']:.1f}% − 비교국 {e_['pre_peer']:.1f}% = **{e_['pre_gap']:+.1f}%p**, "
                  f"개최 후 2년 {e_['post_host']:.1f}% − {e_['post_peer']:.1f}% = **{e_['post_gap']:+.1f}%p** → "
                  f"칸의 값 {e_['post_gap']:+.1f} − ({e_['pre_gap']:+.1f}) = **{e_['change']:+.1f}%p**. "
                  "개최국 성장률만 보면 매우 높지만, 원래 빨리 크던 나라라는 점을 빼면 개최 뒤 비교국과의 격차는 오히려 줄었다는 뜻입니다."
                  if e_["change"] < 0 else
                  f"칸의 값 {e_['post_gap']:+.1f} − ({e_['pre_gap']:+.1f}) = **{e_['change']:+.1f}%p**.")
        st.markdown(
            "개최 후 성장률을 그대로 보면 두 가지가 섞여 올림픽의 몫을 가릴 수 없습니다.\n"
            "1. **같은 시기 세계 경기**: 석유파동·금융위기·코로나처럼 모든 나라가 함께 겪은 호황과 불황\n"
            "2. **그 나라의 원래 성장 속도**: 1980년대 한국처럼 개최와 무관하게 원래 빨리 크던 나라는 언제 재도 높게 나옴\n\n"
            "그래서 두 번 뺍니다.\n"
            "- **① 같은 기간 비교국 평균을 뺌** → 세계 경기(1번)를 걷어냄. 남는 값 = **격차**(개최국이 비교국보다 얼마나 빨리 컸나)\n"
            "- **② 개최 후 2년 격차에서 개최 전 2년 격차를 뺌** → 그 나라의 원래 속도(2번)를 걷어냄. 남는 값 = ‘개최를 사이에 두고 상대 성장 속도가 얼마나 바뀌었나’\n\n"
            "같은 나라를 개최 전과 비교하므로 나라마다 다른 경제 구조·발전 단계도 상쇄됩니다. "
            + ex +
            "\n\n**이 값이 걸러내지 못하는 것**\n"
            "- 개최 시기에만 그 나라에 겹친 일(자체 경기 순환, 정책 변화)\n"
            "- 평균회귀: 개최 전에 유난히 빨랐던 나라는 개최와 무관하게 다음 2년에 느려지기 쉬움 → 값이 마이너스로 기울 수 있음\n"
            "- 개최 분기의 일시적 증가: 개최 후 성장률을 개최 분기부터 재므로, 공사·관광으로 그 분기가 높았다면 값이 낮게 나옴\n\n"
            "개최 전 추세를 그대로 늘려 ‘평소’로 잡는 방법도 시험했지만, 추세를 늘리면 마이너스 쪽으로, 추세를 무시하면 플러스 쪽으로 치우쳐 "
            "방법에 따라 결론이 뒤집혔습니다. 이 값은 긴 추세를 가정하지 않고, 개최 직전 2년의 상대 속도만 기준으로 삼습니다.")
    focus, team = pick_country("focus")
    mine = view[view["team"] == team].sort_values("year")
    gi = {i: grow[i].set_index("label") for i in INDICATORS.values()}
    shown = False
    for _, r in mine.iterrows():
        if not any(r["label"] in gi[i].index for i in gi):
            continue
        shown = True
        cols = st.columns(4)
        eff = (f"{r['ratio']:.2f}배" if pd.notna(r["ratio"]) else "—") if is_ratio else \
              (f"{r['diff']:+.2f}%p" if pd.notna(r["diff"]) else "—")
        cols[0].metric(f"{r['city']} {r['year']} 메달 효과", eff, border=True)
        for c, i in zip(cols[1:], ["gdp", "hh", "gfcf"]):
            if r["label"] in gi[i].index and pd.notna(gi[i].at[r["label"], "change"]):
                x = gi[i].loc[r["label"]]
                c.metric(f"{IND_SHORT[i]} 격차 변화", f"{x['change']:+.1f}%p", border=True,
                         help=f"성장률 격차(개최국 − 비교국): 개최 전 2년 {x['pre_gap']:+.1f}%p → 개최 후 2년 {x['post_gap']:+.1f}%p")
            else:
                c.metric(f"{IND_SHORT[i]} 격차 변화", "자료 없음", border=True)
    if not shown:
        st.caption(f"{focus}는 선택한 조건에서 분기 경제 자료가 있는 개최 대회가 없습니다.")


ECON_CHARTS = {
    "대회 하나 자세히": "b2",
    "세 지표 한눈에": "b3",
}


# ══ 페이지 ═════════════════════════════════════════════════
def page_medal():
    st.markdown("<p class='eyebrow'>축 1 · 메달 획득</p>", unsafe_allow_html=True)
    st.header("개최국은 메달을 평소보다 얼마나 더 딸까?", anchor=False)
    choice = st.radio("차트 고르기", list(MEDAL_CHARTS), horizontal=True, key="medal_chart")
    MEDAL_CHARTS[choice]()


def page_econ():
    st.markdown("<p class='eyebrow'>축 2 · 경제</p>", unsafe_allow_html=True)
    st.header("개최가 GDP·가계 소비·투자를 끌어올렸을까?", anchor=False)
    choice = st.radio("차트 고르기", list(ECON_CHARTS), horizontal=True, key="econ_chart")
    code = ECON_CHARTS[choice]
    if code != "b3":
        ind_label = st.radio("지표", list(INDICATORS), horizontal=True, key="ind",
                             help="OECD 분기 국민계정의 계절조정 실질 물량지수. 투자는 경기장·교통 공사가 포함되는 총고정자본형성입니다.")
        ind = INDICATORS[ind_label]
        if grow[ind].empty:
            st.info("선택한 조건에 분기 경제 자료가 있는 개최 대회가 없습니다. OECD 분기 자료는 1947~1996년부터 있고 중국·러시아·유고슬라비아는 없습니다.")
            return
        chart_b2(ind, ind_label)
    else:
        chart_b3()


def page_end():
    st.markdown("<p class='eyebrow'>결론 · 한계 · 자료</p>", unsafe_allow_html=True)
    econ_verdict = econ_dir(econ_worse_all, econ_n_all)
    up_rate = n_up / len(view)
    medal_head = ("메달은 분명히 늘고" if np.isfinite(ci_lo) and ci_lo > 1
                  else "메달은 대체로 늘었지만 불확실성이 크고" if up_rate > 0.5 else "메달 효과도 뚜렷하지 않고")
    econ_head = {"대체로 나빠졌습니다": "경제는 개최 후 대체로 둔화했다", "대체로 좋아졌습니다": "경제는 개최 후 대체로 나아졌다"
                 }.get(econ_verdict, "경제는 방향이 일정하지 않다")
    st.header(f"개최국 효과: {medal_head}, {econ_head}", anchor=False)
    findings = [("메달: 대부분 평소보다 더 땄다" if up_rate >= 2 / 3
                 else "메달: 절반 남짓 평소보다 더 땄다" if up_rate > 0.5 else "메달: 평소보다 더 딴 대회가 절반 이하",
                 f"{years[0]}\\~{years[1]}년 {season_pick.replace(' + ', '·')} 개최 {len(view)}회 중 **{n_up}회**에서 {medal_pick} 점유율이 평소보다 높았습니다"
                 + (f". 크기는 기하평균 **{geo:.2f}배**(95% 신뢰구간 {ci_lo:.2f}\\~{ci_hi:.2f}배), 점유율 차이 중앙값은 {med_diff:+.2f}%p입니다."
                    if np.isfinite(geo) else "."))]
    if has_pk:
        findings.append(("메달: 효과는 개최 대회에 가장 크다",
                         f"앞뒤 3개 대회 평균 대비 직전 {pk.at[-1, 'mean']:.2f}배 → **개최 {pk.at[0, 'mean']:.2f}배** → 직후 {pk.at[1, 'mean']:.2f}배로, "
                         f"{after_txt}."))
    if fit3 is not None:
        findings.append(("메달: 강국일수록 배수는 작다" if r_lr < 0 else "메달: 강국에서도 배수가 작아지지 않는다",
                         f"평소 점유율과 배수의 상관계수 r = {r_lr:+.2f}입니다."
                         + (" 원래 강한 나라는 더 따더라도 평소의 몇 배가 되기는 어렵습니다. "
                            "다만 평소 점유율이 작으면 몇 개만 더 따도 배수가 크게 튀는 효과도 섞여 있습니다." if r_lr < 0 else "")))
    econ_lines = [f"{IND_SHORT[i]}: 개최 후 격차가 줄어든(나빠진) 대회 **{esum[i]['worse']} / {esum[i]['n']}회**, 변화 중앙값 {esum[i]['med']:+.2f}%p"
                  for i in ["gdp", "hh", "gfcf"] if esum[i]["n"]]
    if econ_lines:
        gg_ = grow["gdp"].dropna(subset=["change"])
        fast = gg_[gg_["pre_gap"] > 0]
        example = ""
        if len(fast) >= 3:
            pre_m, post_m = fast["pre_gap"].mean(), fast["post_gap"].mean()
            example = (f"  \n개최 전에 비교국보다 빨리 크던 {len(fast)}회는 비교국과의 GDP 성장률 격차가 평균 {pre_m:+.1f}%p(개최 전) → {post_m:+.1f}%p(개최 후)로 "
                       + ("줄었습니다. 원래 빠르던 성장이 보통 수준으로 돌아가는 현상(평균회귀)일 수 있어, 이것만으로 ‘올림픽 후유증’이라 보기는 어렵습니다."
                          if post_m < pre_m else "줄지 않았습니다."))
        econ_title = {"대체로 나빠졌습니다": "경제: 개최 후 대체로 둔화했다", "대체로 좋아졌습니다": "경제: 개최 후 대체로 나아졌다"
                      }.get(econ_verdict, "경제: 개최 전후로 일관된 방향이 없다")
        findings.append((econ_title, "  \n".join(econ_lines)
                         + "  \n(변화 = 개최 후 2년 격차 − 개최 전 2년 격차, 격차 = 개최국 − 비교국 평균 연 성장률. 대회별 값은 경제 페이지 ‘세 지표 한눈에’)" + example))
    concl_col, lim_col = st.columns([3, 2], gap="large")
    with concl_col:
        st.markdown("<p class='eyebrow' style='margin-bottom:.5rem'>결론</p>", unsafe_allow_html=True)
        for j, (title, body) in enumerate(findings):
            with st.container(border=True, key=f"finding-{j}"):
                st.markdown(f"<p class='finding-num'>{j + 1:02d}</p>", unsafe_allow_html=True)
                st.markdown(f"#### {title}")
                st.markdown(body)
    with lim_col:
        st.markdown("<p class='eyebrow' style='margin-bottom:.5rem'>데이터의 한계</p>", unsafe_allow_html=True)
        with st.container(border=True, key="limits-short"):
            st.markdown(
                "- **인과가 아닌 비교**: 메달 효과에는 홈 관중·자동 출전권·개최국이 고른 신규 종목·집중 투자가 함께 섞여 있어 무엇 때문인지 나눌 수 없고, 선수단 규모 자료도 없습니다.\n"
                "- **평소 수준에 직후 대회도 포함**: 개최 효과가 직후 대회까지 이어지면 평소가 높게 잡혀 효과가 작게 나옵니다(보수적인 추정).\n"
                "- **배수는 평소 수준에 좌우**: 평소 점유율이 작은 나라는 배수가 크게 튑니다. 차이(%p)와 함께 보세요.\n"
                "- **보이콧·계보 통합**: 1980·1984 개최국 점유율은 부풀었을 수 있고(사이드바에서 제외 가능), 서독→독일·소련→러시아로 묶었습니다.\n"
                f"- **경제 자료의 범위**: OECD 분기 자료에 중국·러시아·유고슬라비아가 없어 경제는 {esum['gdp']['n']}회만 봅니다. "
                "개최 전후 2년에 경기 순환·금융위기·코로나가 겹칩니다.\n"
                "- **경제는 평균 효과 하나로 결론 내지 않음**: 개최국은 원래 빨리 크던 나라가 많아, ‘평소’를 어떻게 잡느냐에 따라 평균의 방향이 바뀔 수 있습니다. "
                "그래서 대회마다 격차 변화의 방향을 세고, 중앙값은 참고로만 보였습니다.\n"
                "- **초기 대회는 비교국이 적음**: 비교국이 5개국 미만인 1960 스쿼밸리(1개국)는 뺐고, 1968\\~1988년은 6\\~9개국뿐이라 해석에 주의해야 합니다.\n"
                "- **개최 분기의 영향**: 개최 후 성장률은 개최 분기부터 잽니다. 개최 분기에 공사·관광으로 값이 잠시 높았다면 개최 후 성장이 낮게 나옵니다(특히 투자).\n"
                "- **측정하지 않은 것**: 비용·도시 재생·국가 이미지, 개최 도시만의 효과는 이 자료로 볼 수 없습니다."
            )
        st.caption("자세한 설명은 아래 ‘한계 자세히’에 있습니다.")

    step_head("맥락", "왜 요즘 개최를 꺼리나: 이 결과와 함께 볼 자료")
    st.markdown(
        "- **비용**: 자료가 있는 1960년 이후 모든 올림픽이 예산을 넘겼고, 실질 기준 평균 초과율은 172%입니다 "
        "(Flyvbjerg·Budzier·Lunn, 2020, *Environment and Planning A*)\n"
        "- **주민 반대**: 2024 하계 유치에서 함부르크가 주민투표(반대 51.6%)로, 보스턴·로마·부다페스트도 잇달아 물러나 "
        "IOC가 2024 파리·2028 LA를 한꺼번에 정했습니다\n"
        "- **경쟁 실종**: 2030·2034 동계는 IOC가 프렌치 알프스·솔트레이크시티 한 곳씩과만 협상해 정했습니다 (IOC, 2024)\n"
        "- **관광(참고)**: 런던 2012의 8월 외국인 방문은 전년보다 5% 줄고 지출은 9% 늘었습니다(영국 통계청 ONS). "
        "올림픽 기간에 일반 관광객이 밀려났을 수 있습니다\n\n"
        "개최로 얻는 것이 짧은 메달 효과뿐이고 경제 효과가 뚜렷하지 않다면, 큰 초과 비용을 감수할 이유는 약해집니다. "
        "다만 이 대시보드는 **비용·도시 재생·국가 이미지**를 재지 않았으므로, 개최를 꺼리는 원인을 증명한 것은 아닙니다.")

    with st.expander("한계 자세히"):
        st.markdown(
            "- **인과가 아닌 비교.** 같은 나라의 평소와 비교하므로 원래 강한 나라라서 생기는 차이는 걸러지지만, 홈 관중·자동 출전권(선수 수 증가)·"
            "개최국이 고른 신규 종목·집중 투자가 섞여 있습니다. 선수단 규모 자료는 없습니다.\n"
            "- **배수는 평소 수준에 따라 다릅니다.** 평소 점유율이 작은 나라는 배수가 크게 튑니다. 그래서 기하평균과 차이(%p)를 함께 보이고, "
            "다음 개최국 예측도 이 관계로 보정했습니다.\n"
            "- **평소 수준의 정의.** 평소 수준은 같은 계절 직전 k개와 직후 k개 대회의 평균입니다. 개최를 앞둔 선수 육성이나 개최 뒤의 투자 효과가 "
            "앞뒤 대회에도 나타나면 평소가 높게 잡혀 메달 효과는 작게 나옵니다. 그래서 이 대시보드의 메달 효과는 보수적인 추정에 가깝습니다.\n"
            "- **보이콧과 초기 대회.** 1980·1984 개최국 점유율은 부풀었을 수 있습니다(사이드바에서 제외 가능). "
            "1896\\~1936년은 참가국이 적어 기본 기간을 1948년 이후로 두었습니다.\n"
            "- **나라 계보 통합.** 서독→독일, 소련→러시아는 분석을 위한 선택입니다. 1956\\~1964년 독일은 동·서독 단일팀이라 "
            "앞뒤 대회 수가 2 이상이면 1972 뮌헨의 평소 수준이 높게 잡힙니다.\n"
            f"- **경제 자료의 범위.** OECD 분기 자료에 중국·러시아·유고슬라비아가 없고 나라마다 1947\\~1996년부터 있어, 선택한 조건에서는 "
            f"{len(grow['gdp'])}회(개최 후 2년까지 있는 것은 {esum['gdp']['n']}회)만 씁니다. "
            "비교국은 개최국을 뺀 나라 중 개최 9분기 전부터 자료가 있는 나라라 시기마다 수가 다릅니다"
            "(1968\\~1988년 대회는 6\\~9개국, 2000년 이후는 19개국). 비교국이 5개국 미만이면 ‘비교국 평균’이 의미가 없어 뺐고(1960 스쿼밸리는 1개국), "
            "6\\~9개국인 초기 대회도 해석에 주의해야 합니다. "
            "개최 전후 2년에는 경기 순환·금융위기·코로나(도쿄 2020, 평창 2018 이후)가 겹칩니다.\n"
            "- **경제는 대회별로 비교.** 개최국은 개최 전부터 비교국보다 빨리 크던 나라가 많습니다. 제작 과정에서 따로 시험해 보니, "
            "개최 전 추세를 그대로 늘린 것을 ‘평소’로 잡으면 개최 효과가 마이너스 쪽으로, 추세를 무시하면 플러스 쪽으로 치우쳤습니다. "
            "그래서 개최국 전체를 하나의 평균 효과로 요약하지 않고, 같은 나라의 개최 전 2년과 개최 후 2년 성장률 격차(개최국 − 비교국)를 대회마다 비교해 방향을 셌습니다. "
            "‘대회 하나 자세히’의 세로축은 각 나라의 개최 9분기 전을 100으로 둔 증감 지수라 나라 간 경제 규모는 비교할 수 없습니다.\n"
            "- **개최 분기의 영향.** 개최 전 2년은 9분기 전 → 1분기 전, 개최 후 2년은 개최 분기 → 8분기 뒤로 잽니다. "
            "개최 분기에 경기장 공사·관광으로 값이 잠시 높았다면 개최 후 성장은 그만큼 낮게 나오고(특히 투자), 개최 직전 분기 → 개최 분기의 증가는 어느 쪽에도 들어가지 않습니다.\n"
            "- **경제 효과의 크기.** 올림픽 지출은 개최국 GDP의 일부라, 효과가 있더라도 나라 전체 분기 지표에서는 작게 나타납니다. "
            "개최 도시만의 효과는 이 자료로 볼 수 없습니다.")

    step_head("자료", "개최 대회별 표와 내려받기")
    extra = {}
    for i in ["gdp", "hh", "gfcf"]:
        gi_ = grow[i].set_index("label")
        for c_, nm in [("pre_gap", "개최 전 2년 격차"), ("post_gap", "개최 후 2년 격차"), ("change", "격차 변화")]:
            extra[f"{IND_SHORT[i]} {nm}(%p)"] = view["label"].map(gi_[c_])
    table = view.assign(**extra).rename(columns={
        "year": "연도", "season": "대회", "city": "개최 도시", "country_ko": "개최국",
        "host_share": "개최 대회 점유율(%)", "base_share": "평소 수준(%)", "diff": "차이(%p)", "ratio": "배수",
        "n_before": "비교한 앞 대회 수", "n_after": "비교한 뒤 대회 수",
    }).drop(columns=["team", "label"]).round(2).sort_values("연도")
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption("메달 열 뒤의 경제 열: **격차** = 그 2년 동안 개최국 연 성장률 − 같은 기간 비교국 평균 연 성장률(%p), "
               "**격차 변화** = 개최 후 2년 격차 − 개최 전 2년 격차(경제 페이지 ‘세 지표 한눈에’의 칸 값). 빈칸은 자료가 없는 대회입니다.")
    st.download_button("현재 선택 CSV 저장", data=table.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"host_effect_{years[0]}_{years[1]}.csv", mime="text/csv")


PAGES = [
    st.Page(page_medal, title="메달 획득", icon="🏅", url_path="medal", default=True),
    st.Page(page_econ, title="경제", icon="📈", url_path="economy"),
    st.Page(page_end, title="결론 · 한계 · 자료", icon="📋", url_path="summary"),
]
nav = st.navigation(PAGES, position="hidden")
with nav_slot:
    st.markdown("<p class='eyebrow' style='margin-bottom:.5rem'>페이지</p>", unsafe_allow_html=True)
    for c, pg in zip(st.columns(len(PAGES)), PAGES):
        current = pg.title == nav.title
        c.page_link(pg, label=("▶ " if current else "") + pg.title, icon=pg.icon, width="stretch")
    st.divider()
nav.run()
