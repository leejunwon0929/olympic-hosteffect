# 올림픽 개최국 효과: 메달 획득과 경제 중심으로

올림픽을 개최하면 메달 획득과 경제(GDP·가계 소비·투자)가 그 나라의 평소보다 커지는지를, 같은 나라의 개최 전후와 비교해 보여 주는 Streamlit 대시보드입니다.

- 질문: 올림픽을 개최하면 메달 획득과 경제가 그 나라의 평소보다 커질까?
- 배포 URL: https://olympic-hosteffect-ljw.streamlit.app/

## 화면 구성

위쪽 메뉴의 세 페이지로 나뉘고, 각 페이지에서 ‘차트 고르기’로 차트를 하나씩 크게 전환해 봅니다.

| 페이지 | 차트 |
|---|---|
| 🏅 메달 획득 | 대회별 메달 효과 · 개최 전후 대회 · 평소 실력 대비 · 나라별 메달 추이 · 종목별 메달 · 다음 개최국 예측 · 경제력과 메달 효과 |
| 📈 경제 | 대회 하나 자세히 (지표: GDP / 가계 소비 / 투자) · 세 지표 한눈에 |
| 📋 결론 · 한계 · 자료 | 결론 카드와 바로 옆의 데이터 한계, 유치 기피 맥락, 한계 자세히, 개최 대회별 표와 CSV 내려받기 |

사이드바의 기간·대회 종류·메달 기준·평소 수준(k)·보이콧 제외·표시 방식·중심 국가는 모든 페이지에 함께 적용됩니다.

## 데이터

| 파일 | 내용 | 출처 |
|---|---|---|
| `medals.csv` | 대회 × 나라 금·은·동 | GitHub moderndive/olympicAthletes `data-raw/medal_table_summary.csv` (CC BY 4.0, 원자료 Olympedia·rgriff23) |
| `hosts.csv` | 개최 대회·도시·개최국 (1896–2026, 하계 30·동계 25회) | 같은 저장소 `edition_metadata.csv` |
| `sport_medals.csv` | 대회 × 나라 × 종목 메달 (단체전은 1개) | 같은 저장소 `athlete_events_through_2026.csv`(–2016), Olympedia(2018–2026), olympics.com via GitHub taniki/paris2024-data(2024) |
| `gdp.csv` | 나라·연도별 GDP·인구 (2011년 국제달러) | GitHub owid/co2-data `owid-co2-data.csv` (Our World in Data, 원자료 Maddison Project, CC BY 4.0) |
| `qna.csv` | 분기 실질 물량지수: `gdp`(GDP), `hh`(가계 최종소비지출), `gfcf`(총고정자본형성) | OECD Data Explorer, DF_QNA_EXPENDITURE_INDICES |

`qna.csv` 내려받기 조건 (OECD Data Explorer, ‘Quarterly GDP and components - expenditure approach - volume and price indices’):
Frequency = Quarterly, Adjustment = Calendar and seasonally adjusted, Price base = Chain linked volume (rebased, 2020 = 100),
Transaction = GDP(B1GQ) / 가계 최종소비지출 / 총고정자본형성(P51G), 기간 = 1947-Q1부터 최신까지, 나라 20개국 (AUS AUT BEL BRA CAN CHE DEU ESP FIN FRA GBR GRC ITA JPN KOR MEX NLD NOR SWE USA).
받은 CSV에서 `REF_AREA`, `TIME_PERIOD`, `OBS_VALUE`를 `iso`, `quarter`, `value`로 바꾸고 지표 이름 열 `indicator`를 붙여 합쳤습니다.

## 집계 기준 (요약)

- **메달 효과** = 개최 대회 점유율 ÷ 평소 수준(같은 계절 직전 k개 + 직후 k개 대회 평균). 불참 대회는 0이 아니라 ‘자료 없음’.
- **경제 효과** = 개최국마다 ‘개최 전 2년(9분기 전 → 1분기 전)’과 ‘개최 후 2년(개최 분기 → 8분기 뒤)’에 대해 **격차**(개최국 연율 성장률 − 같은 기간 비교국 평균)를 구하고, **격차 변화** = 개최 후 격차 − 개최 전 격차로 비교. 비교국은 개최국을 뺀 나라 중 개최 9분기 전부터 자료가 있는 나라(최대 19개국)이며, 5개국 미만인 대회는 뺐습니다.
- 자세한 기준은 대시보드 첫 화면의 ‘데이터 출처와 집계 기준’에 있습니다.

## 실행

```bash
pip install -r requirements.txt
streamlit run app.py
```

## AI 사용

Claude를 코드 작성·구조 재구성·검증에 사용했습니다. 결과 수치는 직접 실행해 확인했습니다.
