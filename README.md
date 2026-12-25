# sensor-alert-checker

## 성동구 도시 센서 관제 · 교내 피지컬 AI 교육

[24일 데이터 탐정 해커톤 프로젝트](24-hackathon/) — 도시 센서 76대의 일주일 기록을 활용한 이상 탐지 및 경보량 개선 실습입니다. 기존 습도 경보 1,636건과 사후 분석에서 제안한 개선안 27건을 비교하고, 관제망 기록 급감과 센서 이상 후보를 구분합니다.

![Seongdong sensor humidity, hourly alarm volume and reporting coverage](24-hackathon/assets/Seongdong_Sensor_Humidity_2026-11-30_to_12-06.png)

*Figure 1. 시간대별 상대습도 분포, 경보 건수 및 수집 센서 수. 90% 기준선, 습도 100% 고정 센서 및 12월 1일 기록 급감이 표시됩니다. 결측 시간은 보간하지 않았습니다.*

[분석 보고서·히트맵·재현 코드](24-hackathon/README.md) · [관제 대시보드 코드](24-hackathon/app.py)

---

## 기존 온도 경보 실습

센서 기록(`sensor_log.csv`)을 읽어서 온도가 기준값 55도를 넘은 기록을 찾고, 몇 번 넘었는지 세는 파이썬 프로그램입니다.
파이썬 기본 기능만 씁니다. 따로 설치할 것은 없습니다.

## 실행

```
python checker.py
```

이렇게 나오면 제대로 받은 것입니다.

```
기준값(55도) 초과 기록:
11:00: 56.2도
13:00: 58.1도
14:00: 60.0도
초과 횟수: 3회
```
