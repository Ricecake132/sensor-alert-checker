"""Interactive dashboard for the retrospective Physical AI sensor-monitoring exercise."""
from pathlib import Path
import json

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
METHODS = ["Rule-based", "Z-score", "IQR", "Isolation Forest"]
COLORS = ["#126e94", "#dc9948", "#3f9c8a", "#7255a2"]

st.set_page_config(page_title="Seongdong | Sensor Monitoring", page_icon="📡", layout="wide")


@st.cache_data
def load():
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    hourly = pd.read_csv(RESULTS / "network_hourly.csv", parse_dates=["hour"])
    daily = pd.read_csv(RESULTS / "sensor_daily.csv", parse_dates=["date"])
    methods = pd.read_csv(RESULTS / "sensor_method_flags.csv")
    counts = pd.read_csv(RESULTS / "method_summary.csv")
    overlap = pd.read_csv(RESULTS / "method_overlap.csv", index_col="method")
    flags = pd.read_csv(RESULTS / "rule_flags.csv").fillna("")
    meta = json.loads((RESULTS / "method_metadata.json").read_text(encoding="utf-8"))
    for m in METHODS:
        methods[m] = methods[m].astype(bool)
    return summary, hourly, daily, methods, counts, overlap, flags, meta


def base_chart(df):
    return alt.Chart(df).encode(x=alt.X("hour:T", title="Sensor time"))


def main():
    st.markdown("### PHYSICAL AI · DATA DETECTIVE")
    st.title("성동구 도시 센서 관제")
    st.caption("2026.11.30 – 12.06  |  역사적 관측 데이터 재생 · 실제 실시간 관제 아님")
    try:
        summary, hourly, daily, methods, counts, overlap, flags, meta = load()
    except FileNotFoundError as exc:
        st.error(f"결과 파일이 없습니다. src/compare_methods.py를 먼저 실행하세요: {exc.filename}")
        return

    with st.sidebar:
        st.header("관측 기록 탐색")
        cutoff = st.slider("재생 시간대 (순차 관측)", 1, len(hourly), len(hourly), key="cutoff")
        current = hourly.iloc[cutoff - 1]
        st.markdown(f"**{current['hour']:%Y-%m-%d %H:%M}**")
        st.progress(cutoff / len(hourly), text=f"{cutoff} / {len(hourly)}시간")
        st.caption("슬라이더는 시간별 기록을 순차적으로 보여줍니다. 모델과 점검 대상은 전체 주간 자료를 사용한 사후 분석입니다.")
        st.divider()
        st.caption("수업 데이터 기반 교육용 프로젝트 · 경보는 의심 신호이며 실제 고장 판정이 아닙니다.")

    window = hourly.iloc[:cutoff].copy()
    a, b, c, e = st.columns(4)
    a.metric("등록 센서", f"{summary['sensors']}대")
    b.metric("기존 경보 · 주간", f"{summary['original_humidity_alarms']:,}건")
    c.metric("개선안 · 주간", f"{summary['proposed_alerts']}건", delta=f"−{summary['proposed_reduction_percent']:.2f}%")
    e.metric("현재 시간 기록 센서", f"{int(current['reporting_sensors'])}대", delta=f"{int(current['reporting_sensors']-summary['typical_reporting_sensors']):+d} vs 평소")
    overview, compare_tab, sensor_tab = st.tabs(["관제 현황", "탐지 알고리즘 비교", "센서 상세"])

    with overview:
        st.subheader("시간별 습도와 수집 상태")
        st.caption(f"재생 시점까지 습도 경보 {int(window['humidity_alarms'].sum()):,}건 · 기록 급감 {int(window['low_reporting'].sum())}시간")
        if bool(current["low_reporting"]):
            st.warning(f"관제망 기록 급감: 해당 시간에 {int(current['reporting_sensors'])}대만 기록했습니다.")
        area = base_chart(window).mark_area(color="#38a5c6", opacity=.25).encode(
            y=alt.Y("humidity_q25:Q", title="Relative humidity (%)", scale=alt.Scale(domain=[0,100])),
            y2="humidity_q75:Q",
        )
        line = base_chart(window).mark_line(color="#126e94", strokeWidth=2.7).encode(
            y=alt.Y("median_humidity:Q", title="Relative humidity (%)"),
            tooltip=[alt.Tooltip("hour:T", title="시간"), alt.Tooltip("median_humidity:Q", title="중앙값(%)", format=".1f")],
        )
        threshold = alt.Chart(pd.DataFrame({"threshold": [90]})).mark_rule(color="#bc452e", strokeDash=[5,4]).encode(y="threshold:Q")
        st.altair_chart((area + line + threshold).properties(height=310), width="stretch")
        st.caption("파란 선: 중앙값 · 음영: 25~75백분위 · 점선: 90% · 기록 급감 시간대의 대표 습도는 제외")
        left, right = st.columns(2)
        with left:
            st.markdown("#### 시간별 경보 건수")
            chart = base_chart(window).mark_bar(color="#bc624f").encode(
                y=alt.Y("humidity_alarms:Q", title="Alarms"),
                tooltip=["hour:T","humidity_alarms:Q"],
            ).properties(height=250)
            st.altair_chart(chart, width="stretch")
        with right:
            st.markdown("#### 수집 센서 수")
            melted = window.melt(id_vars="hour", value_vars=["reporting_sensors", "valid_humidity_sensors"], var_name="series", value_name="count")
            chart = base_chart(melted).mark_line(strokeWidth=2).encode(
                y=alt.Y("count:Q", title="Sensors", scale=alt.Scale(domain=[0, summary["sensors"]])),
                color=alt.Color("series:N", title=None, scale=alt.Scale(domain=["reporting_sensors","valid_humidity_sensors"],range=["#7890a0","#126e94"])),
                tooltip=["hour:T","series:N","count:Q"],
            ).properties(height=250)
            st.altair_chart(chart, width="stretch")
        st.subheader("주간 개선 경보")
        st.dataframe(pd.DataFrame([
            {"경보 유형":"개별 센서 고장 의심 통합", "건수":summary["suspect_sensors"]},
            {"경보 유형":"관제망 기록 급감", "건수":summary["network_alerts"]},
            {"경보 유형":"관제망 단위 환경", "건수":len(summary["environment_episodes"])},
        ]), hide_index=True, width="stretch")
        st.caption("개선안 27건은 전체 기간에 대한 후향적 계산이며 실시간 성능 및 실제 고장 정확도가 아닙니다.")
        st.markdown("#### 현장 점검 우선순위 (주간 분석)")
        st.dataframe(pd.DataFrame([
            {"순위":1,"센서":"OC3DL220021","행정구역":"금호2·3가동","선정 근거":"습도 100% 고정, 기록률 57.14%"},
            {"순위":2,"센서":"V02Q1940502","행정구역":"성수1가1동","선정 근거":"기온·습도 각각 3/167개 유효"},
            {"순위":3,"센서":"OC3CL200256","행정구역":"마장동","선정 근거":"기온 중앙값 대비 최대 +14.6℃"},
            {"순위":4,"센서":"V02Q1941015","행정구역":"성수1가1동","선정 근거":"기온·습도 장기 결측, 조도 0 고정"},
            {"순위":5,"센서":"OC3CL200216","행정구역":"송정동","선정 근거":"조도 97시간 연속 결측"},
        ]), hide_index=True, width="stretch")
        st.caption("실측 고장 확정이 아닌 교육용 점검 우선순위 제안입니다.")

    with compare_tab:
        st.subheader("센서 단위 이상 후보 비교")
        st.caption("규칙 기반 24대와 통계·비지도 방법 3종을 비교합니다. 관제망 급감 1건은 센서 단위 비교에서 제외했습니다.")
        bars = alt.Chart(counts).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("flagged_sensors:Q", title="검출 센서 수", scale=alt.Scale(domain=[0, summary["sensors"]])),
            y=alt.Y("method:N", sort=METHODS, title=None),
            color=alt.Color("method:N", scale=alt.Scale(domain=METHODS, range=COLORS), legend=None),
            tooltip=["method:N","flagged_sensors:Q","overlap_with_rule_based:Q"],
        ).properties(height=210)
        st.altair_chart(bars, width="stretch")
        display = counts.rename(columns={"method":"방법","flagged_sensors":"검출 수","overlap_with_rule_based":"규칙 기반과 중복","jaccard_with_rule_based":"Jaccard"})
        st.dataframe(display, hide_index=True, width="stretch", column_config={"Jaccard":st.column_config.NumberColumn(format="%.3f")})
        with st.expander("검출 센서 중복 행렬 및 비교 기준"):
            st.dataframe(overlap, width="stretch")
            st.write("Z-score: |z| ≥ 3; IQR: 1.5×IQR 울타리; Isolation Forest: contamination 10%, random_state 42.")
            st.write(f"주간 센서 특징량 {len(meta['input_features'])}개. 전 항목 미측정 상태는 모델용 중앙값 대치 대상으로만 사용했고 결과 원본 표에서 빈칸을 유지했습니다.")
            st.write("IQR가 0인 특징량은 IQR 비교에서 제외했습니다. 실제 고장 정답이 없어 검출 수와 중복률은 성능 지표가 아닙니다.")
        choice = st.selectbox("검출 방법 필터", ["전체 센서"] + METHODS, key="method")
        view = methods if choice == "전체 센서" else methods.loc[methods[choice]]
        st.dataframe(view[["sensor"]+METHODS+["methods_flagged","record_missing_pct","temp_abs_residual_p95","humidity_abs_residual_p95"]].sort_values(["methods_flagged","sensor"],ascending=[False,True]), hide_index=True, width="stretch")
        st.download_button("검출 비교 CSV 다운로드", (RESULTS/"sensor_method_flags.csv").read_bytes(),"sensor_method_flags.csv","text/csv")

    with sensor_tab:
        st.subheader("센서별 일간 기록과 이상 후보")
        options = methods["sensor"].tolist()
        selected = st.selectbox("센서 ID", options, index=options.index("OC3DL220021") if "OC3DL220021" in options else 0, key="sensor")
        row = methods.loc[methods["sensor"].eq(selected)].iloc[0]
        sd = daily.loc[daily["sensor"].eq(selected)].sort_values("date")
        left, mid, right = st.columns(3)
        left.metric("주간 기록률", f"{100-float(row['record_missing_pct']):.1f}%")
        mid.metric("주간 이상 감지 방법", f"{int(row['methods_flagged'])}/4")
        right.metric("기온 편차 95백분위", "N/A" if pd.isna(row["temp_abs_residual_p95"]) else f"{row['temp_abs_residual_p95']:.1f}℃")
        st.markdown("**검출 결과:** " + (" · ".join(m for m in METHODS if bool(row[m])) or "해당 없음"))
        x, y = st.columns(2)
        with x:
            st.markdown("#### 일평균 습도")
            chart = alt.Chart(sd).mark_line(point=True, color="#126e94").encode(
                x=alt.X("date:T",title="Date"), y=alt.Y("mean_humidity:Q",title="Relative humidity (%)", scale=alt.Scale(domain=[0,100])), tooltip=["date:T", "mean_humidity:Q", "valid_humidity_hours:Q"]
            ).properties(height=260)
            st.altair_chart(chart, width="stretch")
        with y:
            st.markdown("#### 일별 기록 시간")
            chart = alt.Chart(sd).mark_bar(color="#4f9bb4").encode(
                x=alt.X("date:T", title="Date"), y=alt.Y("recorded_hours:Q", title="Recorded hours", scale=alt.Scale(domain=[0,24])),
                tooltip=["date:T","recorded_hours:Q","valid_humidity_hours:Q"]
            ).properties(height=260)
            st.altair_chart(chart, width="stretch")
        st.dataframe(sd[["date","recorded_hours","valid_humidity_hours","mean_humidity","mean_temperature"]], hide_index=True, width="stretch")
        sensor_flags = flags.loc[flags["sensor"].eq(selected)]
        if sensor_flags.empty:
            st.info("교본의 개별 센서 규칙에는 해당하지 않았습니다. 정상 작동을 확정하는 것은 아닙니다.")
        else:
            st.markdown("#### 규칙 기반 점검 근거")
            st.dataframe(sensor_flags[["rule","field","detail"]],hide_index=True,width="stretch")
        st.caption("센서별 그래프는 실제 유효 측정값을 날짜 단위로 집계합니다. 개별 시간 원본 데이터는 저장소에 포함하지 않았습니다.")
    st.divider()
    st.caption("Physical AI education · Seongdong sensor monitoring / AI-assisted educational project.")


if __name__ == "__main__":
    main()
