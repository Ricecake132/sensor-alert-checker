# Seongdong Urban Sensor Monitoring

> 공개용 자료에서는 기기 번호를 임의의 센서 코드로 바꾸고 설치 동은 생략했다. 같은 코드는 같은 센서를 가리킨다.
### 도시 센서 이상 탐지 및 경보 최적화

**교내 피지컬 AI 교육 | Physical AI · Data Detective Hackathon**

성동구 도시 센서 76대의 일주일치 관측 데이터를 기반으로, 과도하게 발생하는 습도 경보를 분석하고 **장비 이상·환경 변화·수집 시스템 이상**을 구분하는 경보 체계를 설계한 교내 피지컬 AI 교육의 데이터 탐정 해커톤 실습 프로젝트입니다.

[분석 결과 JSON](results/summary.json) · [데이터 탐정 해커톤 교본](https://ahnchiyoon87.github.io/notion-git-github/24-guide#s1)

> **Project scope** — 교내 피지컬 AI 교육에서 제공된 데이터와 이상 감지 규칙을 활용한 AI 보조 실습입니다. 재현 가능한 분석 코드, 독립 검증, 임계값 민감도 비교를 후속으로 추가했습니다.

| 센서 수 | 분석 기간 | 기존 경보 | 개선안 경보 | 감소율 |
| :---: | :---: | :---: | :---: | :---: |
| **76대** | **168시간** | **1,636건** | **27건** | **98.35%** |

### Weekly humidity and reporting coverage

![Hourly humidity trend and alarm reporting coverage](assets/Seongdong_Sensor_Humidity_2026-11-30_to_12-06.png)

*Figure 1. 시간대별 습도 및 경보·수집 현황. 결측 시간은 보간하지 않았습니다.*

## 01 · Problem & objective

기존 경보는 상대습도 90% 이상인 모든 센서 기록을 개별적으로 처리합니다. 다수 센서가 동시에 습도 상승을 관측하는 경우에도 반복 경보가 발생해 관제 인력이 실제 점검할 이상을 구분하기 어려울 수 있습니다.

- 주간 경보 **30건 이하**라는 운영 목표를 충족하는 개선 방안 검토
- 현장 점검 가능 범위인 **5개 센서**에 우선순위 부여
- 센서 자체의 이상과 수집망 문제를 분리하여 후속 대응 제안

## 02 · Data & methodology

| 데이터 품질 점검 | 결과 |
|---|---:|
| 원본 CSV 기록 | 12,738 |
| 분석 기간 밖 기록 (제외) | 476 |
| 최종 분석 기록 | 12,262 |
| 습도 유효 측정 기록 | 11,818 |
| 센서 시간 해석 실패 | 0 |

- 분석 기간: 2026.11.30 ~ 12.06
- 시간 기준: 수집 시간이 아닌 **센서 측정 시간**
- 두 가지 시간 표기 형식을 정규화하고 센서별·시간별 기록을 구성
- 실제 기록이 없는 시간과 기록은 있지만 항목이 비어 있는 경우를 구분
- 일주일 내내 빈 항목(10대·12개 항목)은 별도 관리하며 고장 의심 경보에서 제외

```mermaid
flowchart LR
    A["Raw CSV"] --> B["Timestamp normalization"]
    B --> C["168-hour sensor grid"]
    C --> D["Five anomaly rules"]
    C --> E["Humidity trend and heatmap"]
    D --> F["Deduplicate by sensor"]
    E --> G["Group network-wide events"]
    F --> H["Weekly alert summary"]
    G --> H
    H --> I["Inspection priorities / Notion report"]
```

## 03 · Results

### 기존 습도 경보의 집중

| 날짜 | 11/30 | 12/01 | 12/02 | 12/03 | 12/04 | 12/05 | 12/06 | 합계 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 경보 수 | 24 | 0 | 0 | 388 | 28 | 754 | 442 | **1,636** |

12월 5~6일에만 전체 경보의 **73.1%**가 집중됐습니다.

### 이상 감지 결과

| Rule | 기준 | 경보 수 |
|---|---|---:|
| R1 · Constant reading | 유효 측정값이 항상 동일 | 16 |
| R2 · Missing field | 기록은 존재하지만 항목이 24시간 초과 연속 결측 | 6 |
| R3 · Low coverage | 168시간 대비 기록률 90% 미만 | 5 |
| R4 · Temperature deviation | 동시간 중앙값 대비 +5℃ 이상, 6개 연속 시간대 이상 | 1 |
| R5 · Network coverage | 시간별 기록 센서 수가 평소 중앙값의 절반 미만 | 1 |
| | **규칙별 총계** | **29** |

R1·R2는 센서 및 항목 단위, R3·R4는 센서 단위, R5는 시간 단위입니다. 동일 센서를 중복 제거한 결과 **24대**, 관제망 경보 1건을 포함하면 **25건**입니다.

### 경보 구조 개선

| 구분 | 개선안 계산 결과 |
|---|---:|
| 장비 이상 의심 경보 (센서별 통합) | 24 |
| 관제망 기록 급감 경보 | 1 |
| 관제망 단위 환경 경보 | 2 |
| **합계** | **27** |

환경 경보는 기록 센서 수가 평소의 절반 이상이고 습도 중앙값이 90% 이상인 연속 시간대를 하나로 묶는 방식입니다. 실제 데이터에서 두 구간(12/03 04~09시, 12/05 13시~12/06 06시)이 확인됐습니다.

### 추가 분석 · 임계값 민감도

단순히 습도 기준을 높이는 방법과 경보를 구조적으로 통합하는 방법을 비교했습니다.

| 습도 임계값 | 단일 기록별 경보 수 |
|---|---:|
| 80% | 2,811 |
| 85% | 2,107 |
| 90% (기존) | 1,636 |
| 95% | 607 |
| 100% | 105 |

임계값을 100%로 올리더라도 **105건**으로 목표인 주 30건 이하를 충족하지 못합니다. 고장 의심 규칙과 관제망 단위의 이벤트 통합을 함께 적용한 개선안은 같은 기간 **27건**입니다. 다만 두 방식은 서로 다른 종류의 경보를 다루므로, 이 비교는 경보량에 한정되며 탐지 정확도 비교는 아닙니다.

### 이상 탐지 방법 비교

규칙 기반 결과와 센서별 주간 특징량 11개를 사용한 통계·비지도 탐지 결과를 비교했습니다. 관제망 기록 급감 1건은 센서 단위 비교에서 제외했습니다.

| 방법 | 검출 센서 | 규칙 기반과 중복 | Jaccard 유사도 |
|---|---:|---:|---:|
| 규칙 기반 | 24 | 24 | 1.000 |
| Z-score (절댓값 3 이상) | 9 | 8 | 0.320 |
| IQR (1.5×IQR) | 16 | 7 | 0.212 |
| Isolation Forest (contamination 10%) | 8 | 8 | 0.333 |

특징량은 기록 누락률, 측정 항목별 빈칸 비율과 표준편차, 동시간대 기온·습도 중앙값 대비 절대 편차의 95백분위입니다. 미측정 특징은 모델 계산에서만 중앙값으로 대치하고 결과 표에는 빈칸을 유지했습니다. 상수 특징은 제외하고, IQR가 0인 특징은 IQR 판정에서 제외했습니다. Isolation Forest는 200개 트리, random_state=42로 재현 가능합니다.

Jaccard는 두 후보 집합의 교집합 크기를 합집합 크기로 나눈 값입니다. 실제 고장 여부의 정답 데이터가 없으므로 이 수치는 **탐지 정확도나 우열이 아니라 후보 일치도**입니다. 검출 수가 적은 모델을 무조건 채택하기보다는 현장 점검 데이터로 비교할 필요가 있습니다.

[방법별 집계](results/method_summary.csv) · [후보 중복 행렬](results/method_overlap.csv) · [개별 센서 특징 및 검출 결과](results/sensor_method_flags.csv)

## 04 · Visual analytics

### Hourly humidity & reporting coverage

시간별 대표 그래프는 위 프로젝트 요약에 배치했습니다. [원본 PNG 보기](assets/Seongdong_Sensor_Humidity_2026-11-30_to_12-06.png).

시간별 중앙값 및 센서 분포와 실제 경보량을 함께 비교합니다. 12/01 19시에는 기록 센서 수가 1대로 급감했으며, 12/03 및 12/05~06에는 고습도 경보가 집중됐습니다. 보라색 선은 기록될 때마다 습도가 100%로 고정된 S-024입니다.

### Daily average humidity heatmap

<p align="center">
  <img src="assets/Seongdong_Daily_Humidity_Heatmap.png" width="440" alt="Daily average relative humidity heatmap for 76 sensors">
</p>

**Daily Average Relative Humidity by Sensor** — 가로축은 날짜, 세로축은 센서 시리얼입니다. 진한 파란색은 높은 습도, 흰색은 해당 날짜에 유효한 습도 측정값이 없음을 뜻합니다. 일평균을 계산할 때 결측값을 임의로 채우지 않았습니다.

### 대화형 관제 대시보드

저장된 집계 결과로 시간별 관측을 재생하고, 이상 탐지 후보와 개별 센서를 탐색하는 Streamlit 대시보드를 추가했습니다. 원본 CSV 없이도 저장소의 집계 파일을 이용해 실행할 수 있습니다.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

- **관제 현황:** 시간대 슬라이더, 습도 분포, 경보량, 기록 센서 수, 수집 급감 경고
- **탐지 비교:** 방법별 후보 수와 중복, 후보 필터 및 CSV 다운로드
- **센서 상세:** 일간 습도와 기록 시간, 주간 특징량, 규칙 기반 점검 근거

이 대시보드는 실시간 서버에 연결된 시스템이 아닌 과거 자료 재생 프로토타입입니다.

## 05 · Operational response

### 현장 점검 우선순위

| 순위 | 센서 | 행정구역 | 선정 근거 |
|:---:|---|---|---|
| 1 | `S-024` | 비공개 | 습도 100% 고정, 기록률 57.14% |
| 2 | `S-040` | 비공개 | 기온·습도 유효값 각각 3/167개 |
| 3 | `S-036` | 비공개 | 기온 중앙값 대비 최대 +14.6℃ |
| 4 | `S-062` | 비공개 | 기온·습도 장기 결측, 조도 0 고정 |
| 5 | `S-033` | 비공개 | 조도 97시간 연속 결측 |

서버·수집팀은 12/01 19시에 기록 센서 수가 평소 73대에서 1대로 급감한 현상, 기간 밖 과거 기록 476개 유입, 시간 형식 혼재 및 기록률 저하를 점검해야 합니다.

<details>
<summary><strong>사례 비교 및 해석</strong></summary>

| 유형 | 센서 | 관측 사실 |
|---|---|---|
| 환경 경보 가능성 | S-003 | 12/03 06시 습도 91%, 65/70대 동시 경보 |
| 환경 경보 가능성 | S-045 | 12/05 17시 습도 94%, 70/72대 동시 경보 |
| 기존 규칙에서 놓친 이상 | S-036 | 기온 +5℃ 이상 최장 87시간 연속, 습도 경보 0건 |

동시 습도 상승은 기상 변화일 수 있지만 기상 관측 자료가 없으므로 추측입니다. 기온 편차 역시 센서 고장, 보정 오류 또는 주변 열원 가능성 중 어느 것도 확정할 수 없습니다.

</details>

### 치안·공공안전 인프라로의 확장 가능성

센서의 상태 이상과 환경 변화, 수집망 장애를 분리하는 접근은 스마트시티 안전 센서나 방범 설비의 가동 상태를 모니터링하는 문제에도 적용을 검토할 수 있습니다. 반복 경보를 통합하면 제한된 현장 점검 인력을 우선순위에 따라 배치하는 데 활용할 가능성이 있습니다. 이는 이번 교육용 자료의 분석에서 확장해 제안한 활용 시나리오이며 실제 경찰 데이터 또는 방범 설비에 적용하거나 검증한 결과는 아닙니다.

## 06 · Reproducibility & verification

**Pandas / Matplotlib / scikit-learn / Streamlit / Python standard library**

```text
24-hackathon/
├── README.md
├── requirements.txt
├── app.py                      # 대화형 관제 대시보드
├── src/
│   ├── analyze.py              # 전처리·이상 탐지·집계·히트맵
│   ├── verify.py               # 표준 라이브러리 독립 재검산
│   ├── compare_methods.py       # 통계·비지도 이상 후보 비교
│   └── plot_hourly.py          # 시간별 습도·경보·기록 현황 시각화
├── results/
│   ├── summary.json            # 주요 지표 및 민감도 비교
│   ├── daily_alerts.csv        # 날짜별 경보 및 습도
│   ├── rule_flags.csv          # 규칙별 검출 근거
│   ├── all_blank_fields.csv    # 전 기간 빈 항목 별도 목록
│   ├── sensor_method_flags.csv # 센서별 특징과 탐지 결과
│   ├── method_summary.csv / method_overlap.csv / method_metadata.json
│   └── network_hourly.csv / sensor_daily.csv
├── assets/
│   ├── Seongdong_Daily_Humidity_Heatmap.png
│   └── Seongdong_Sensor_Humidity_2026-11-30_to_12-06.png
└── tests/
    ├── test_analysis.py
    └── test_method_comparison.py
```

원본 CSV를 확보한 경우 `24-hackathon` 폴더 안에서 아래 명령으로 같은 분석을 재현할 수 있습니다. 원본 데이터는 저장소에 포함하지 않았습니다.

```bash
python -m pip install -r requirements.txt
python src/analyze.py "data/성동구_센서기록_2026-11-30_12-06.csv" --out results --heatmap
python src/verify.py "data/성동구_센서기록_2026-11-30_12-06.csv" --expected results/summary.json
python src/plot_hourly.py "data/성동구_센서기록_2026-11-30_12-06.csv" --out results/hourly_humidity.png
python src/compare_methods.py "data/성동구_센서기록_2026-11-30_12-06.csv" --out results
python -m unittest discover -s tests -v
```

| 검증 지표 | Pandas | 표준 라이브러리 |
|---|---:|---:|
| 기존 습도 경보 | 1,636 | 1,636 |
| 규칙별 경보 합계 | 29 | 29 |
| 중복 통합 (센서 + 관제망) | 25 | 25 |
| 환경 경보 포함 개선안 | 27 | 27 |

원본 CSV에서 독립 재검산을 실행하여 위 결과가 모두 일치하는 것을 확인했습니다. 시간 변환 및 연속 구간 처리에 대한 단위 테스트 5개와 대시보드 슬라이더·필터·센서 선택 상호작용 테스트도 통과했습니다.

## 07 · Limitations & next steps

- 실측 고장 정답 데이터가 없어 정확도, 정밀도, 재현율은 산출할 수 없습니다.
- 지역별 기상 자료나 장비 사양이 없어 이상 원인을 단정하지 않습니다.
- 27건은 일주일치 데이터에서의 후향적 계산이며 다음 주 경보량을 보장하지 않습니다.
- 향후 여러 주의 관측 기록과 점검 결과를 확보해 임계값 및 경보 정책을 검증할 수 있습니다.

**Source:** 교내 피지컬 AI 교육 수업 제공 CSV / [24일 해커톤 · 데이터 탐정](https://ahnchiyoon87.github.io/notion-git-github/24-guide#s1).  
**Weekly report:** 내부 주간 보고서 링크는 공개 저장소에서 제외했습니다.
