import time

import clickhouse_connect
import pandas as pd
import plotly.express as px
import streamlit as st


# 1. ClickHouse 연결 설정
@st.cache_resource
def get_clickhouse_client():
    try:
        # 사용자 환경 설정에 맞춰 host, port, user, password 정보를 알맞게 튜닝하세요.
        client = clickhouse_connect.get_client(
            host="localhost", port=8123, username="study", password="1234", database="default"
        )
        auto_init_query = """CREATE TABLE IF NOT EXISTS default.ecommerce_logs (
            event_time DateTime('Asia/Seoul'),
            user_id UInt32,
            category LowCardinality(String),
            action Enum8('view'=1, 'cart'=2, 'purchase'=3),
            amount Float64,
            ip_address String
        ) ENGINE = MergeTree()
        ORDER BY (action, category, event_time)
        TTL event_time + INTERVAL 10 MINUTE;"""
        client.command(auto_init_query)
        return client
    except Exception:
        return None


client = get_clickhouse_client()

st.set_page_config(layout="wide", page_title="ClickHouse 대용량 데이터 PoC")
st.title("🚀 ClickHouse vs 대용량 데이터 대시보드 PoC")
st.markdown(
    "**1,000만 건의 데이터**를 실시간으로 집계하는 클릭하우스의 sub-second 성능을 검증합니다. (10분 TTL 적용)"
)

# --- 사이드바 ---
with st.sidebar:
    st.header("⚙️ 데이터 제어판")
    if client is not None:
        if st.button("🔴 테이블 강제 초기화 (RESET)", use_container_width=True):
            init_query = """CREATE OR REPLACE TABLE default.ecommerce_logs (
                event_time DateTime('Asia/Seoul'),
                user_id UInt32,
                category LowCardinality(String),
                action Enum8('view'=1, 'cart'=2, 'purchase'=3),
                amount Float64,
                ip_address String
            ) ENGINE = MergeTree()
            ORDER BY (action, category, event_time)
            TTL event_time + INTERVAL 10 MINUTE;"""
            client.command(init_query)
            st.success("테이블 초기화 완료! (10분 TTL 재설정)")

        if st.button("⚡ TTL 강제 즉시 실행 (OPTIMIZE)", use_container_width=True):
            with st.spinner("ClickHouse 디스크 파트 강제 병합 및 TTL 소멸 반영 중..."):
                client.command("OPTIMIZE TABLE default.ecommerce_logs FINAL;")
            st.success("⚡ OPTIMIZE 완료!")
    else:
        st.error("ClickHouse 연결 실패.")

    st.markdown("---")
    st.subheader("📦 데이터 벌크 생성")
    data_size = st.selectbox(
        "생성할 데이터 건수",
        [10000000, 1000000, 500000],
        index=0,
        format_func=lambda x: f"{x:,} 건",
    )

    if client is not None and st.button("🔥 초고속 대량 데이터 생성", use_container_width=True):
        progress_bar = st.progress(0)
        current_epoch = int(time.time())
        generate_query = f"""INSERT INTO default.ecommerce_logs
        SELECT
            toDateTime({current_epoch} - toUInt32(round(randCanonical() * 600))) as event_time,
            100000 + (number % 900000) as user_id,
            ['Electronics', 'Fashion', 'Home', 'Beauty', 'Sports'][ (number % 5) + 1 ] as category,
            ['view', 'cart', 'purchase'][ (number % 3) + 1 ] as action,
            round(randCanonical() * 500 + 10, 2) as amount,
            concat('192.168.1.', toString(number % 255)) as ip_address
        FROM numbers({data_size});"""
        client.command(generate_query)
        progress_bar.progress(100)
        st.success("✅ 대량 데이터 생성 완료!")
        st.session_state["last_requested_size"] = data_size

# --- 메인 화면 ---
total_rows = client.command("SELECT count() FROM default.ecommerce_logs") if client else 0
st.subheader("📊 실시간 데이터베이스 상태 모니터링")

if total_rows == 0:
    st.info("데이터가 없습니다. 왼쪽 사이드바에서 데이터를 생성해 주세요.")
else:
    col_m1, col_m2 = st.columns(2)
    col_m1.metric("현재 DB 내 전체 데이터 건수", f"{total_rows:,} 건")
    col_m2.metric(
        "최종 요청 데이터 크기", f"{st.session_state.get('last_requested_size', total_rows):,} 건"
    )

    st.markdown("---")

    st.header("⚡ 대시보드 데이터 조회 컨트롤러 및 알고리즘 검증")

    with st.expander(
        "ℹ️ [PoC 핵심 가이드] 고유 사용자 수(COUNT DISTINCT) 집계 알고리즘 메커니즘 비교",
        expanded=True,
    ):
        c_a1, c_a2 = st.columns(2)
        c_a1.markdown("""#### 🟥 정밀 연산 (`uniqExact`)
- **방식:** 표준적인 데이터 전수조사 `COUNT(DISTINCT)` 기법
- **정확도:** **100% 명확** (모든 고유 ID 세트를 해시 테이블로 집계)
- **성능 단점:** 수억 건의 카디널리티 도달 시 메모리 사용량이 선형으로 늘어나며 인프라 자원을 많이 소모함""")
        c_a2.markdown("""#### ⚡ 초고속 확률 연산 (`uniq`)
- **방식:** **HyperLogLog (HLL)** 통계 확률 분포 추정 알고리즘
- **정확도:** **약 99%** (빅데이터 추세 분석에 완벽히 허용 가능한 1% 미만 오차)
- **성능 장점:** 데이터 규모가 기가바이트에서 테라바이트로 확장되어도 메모리 사용이 **몇 KB 수준으로 완벽 고정**, **수 ms 대 sub-second 응답 구현**""")

    with st.form(key="dashboard_trigger_form"):
        accuracy_mode = st.radio(
            "실행할 고유 사용자 계산 알고리즘 선택",
            [
                "정확한 카운트 (uniqExact) - 전수조사형 해시테이블",
                "고속 근사 카운트 (uniq) - HyperLogLog 확률형",
            ],
        )
        submit_button = st.form_submit_button(
            label="🔄 실시간 데이터 집계 및 차트 갱신", use_container_width=True, type="primary"
        )

    if submit_button or st.session_state.get("initialized", False):
        st.session_state["initialized"] = True
        st.markdown("---")
        st.header("🎯 집계 성능 결과 및 시각화 리포트")

        col1, col2, col3 = st.columns(3)
        func = "uniqExact" if "uniqExact" in accuracy_mode else "uniq"

        # 1️⃣ 고유 사용자 수 연산 결과 모니터
        with col1:
            st.markdown("### 1️⃣ 고유 사용자 수 (DISTINCT)")
            q1 = f"SELECT {func}(user_id) FROM default.ecommerce_logs;"
            t0 = time.time()
            res1 = client.command(q1) if client else 0
            dt1 = (time.time() - t0) * 1000

            st.metric(
                label="Unique Users Count",
                value=f"{res1:,} 명",
                delta=f"수행 속도: {dt1:.1f} ms",
                delta_color="inverse",
            )
            st.markdown(
                f"**💡 현재 아키텍처:** {'정밀 100% 하드웨어 전수 매칭 연산 중' if func == 'uniqExact' else 'HyperLogLog 수학적 확률 기반 초고속 연산 중'}"
            )
            with st.expander("🔍 수행 쿼리 및 성능 확인", expanded=False):
                st.code(f"-- ⏱️ ClickHouse 엔진 내부 쿼리 속도: {dt1:.1f} ms\n{q1}", language="sql")

        # 2️⃣ 매출 지표 블록
        with col2:
            st.markdown("### 2️⃣ 액션별 매출 지표")
            q2 = "SELECT action, sum(amount) as total_revenue, avg(amount) as avg_amount FROM default.ecommerce_logs GROUP BY action;"
            t0 = time.time()
            df2 = client.query_df(q2) if client else pd.DataFrame()
            dt2 = (time.time() - t0) * 1000
            st.dataframe(df2, use_container_width=True, hide_index=True)
            st.metric("Group By 연산 속도", f"{dt2:.1f} ms")
            with st.expander("🔍 수행 쿼리 및 성능 확인", expanded=False):
                st.code(f"-- ⏱️ ClickHouse 엔진 내부 쿼리 속도: {dt2:.1f} ms\n{q2}", language="sql")

        # 3️⃣ 카테고리 데이터 분포 블록
        with col3:
            st.markdown("### 3️⃣ 카테고리 데이터 분포")
            q3 = "SELECT category, count() as cnt FROM default.ecommerce_logs GROUP BY category ORDER BY cnt DESC;"
            t0 = time.time()
            df3 = client.query_df(q3) if client else pd.DataFrame()
            dt3 = (time.time() - t0) * 1000
            st.dataframe(df3, use_container_width=True, hide_index=True)
            st.metric("분포 카운트 속도", f"{dt3:.1f} ms")
            with st.expander("🔍 수행 쿼리 및 성능 확인", expanded=False):
                st.code(f"-- ⏱️ ClickHouse 엔진 내부 쿼리 속도: {dt3:.1f} ms\n{q3}", language="sql")

        # --- 시각화 차트 (1단: 파이차트 및 바차트 + 하단 쿼리/수행시간 완벽 복구) ---
        st.markdown("---")
        st.header("📈 실시간 대시보드 시각화")
        ch1, ch2 = st.columns(2)

        with ch1:
            st.subheader("🛒 카테고리별 데이터 비중")
            if not df3.empty:
                st.plotly_chart(
                    px.pie(df3, values="cnt", names="category", hole=0.4, title="카테고리별 비중"),
                    use_container_width=True,
                )
                # 💡 차트 하단 수행시간 및 쿼리창 복구
                st.metric(label="카테고리 차트 렌더링 속도", value=f"{dt3:.1f} ms")
                with st.expander("📊 이 차트를 그린 클릭하우스 쿼리", expanded=False):
                    st.code(f"-- ⏱️ 쿼리 수행 속도: {dt3:.1f} ms\n{q3}", language="sql")

        with ch2:
            st.subheader("💰 액션별 총 매출 현황")
            if not df2.empty:
                st.plotly_chart(
                    px.bar(
                        df2, x="action", y="total_revenue", color="action", title="액션별 총 매출"
                    ),
                    use_container_width=True,
                )
                # 💡 차트 하단 수행시간 및 쿼리창 복구
                st.metric(label="매출 현황 차트 렌더링 속도", value=f"{dt2:.1f} ms")
                with st.expander("📊 이 차트를 그린 클릭하우스 쿼리", expanded=False):
                    st.code(f"-- ⏱️ 쿼리 수행 속도: {dt2:.1f} ms\n{q2}", language="sql")

        # --- 4️⃣ TTL 동작 확인용 실시간 타임라인 차트 영역 (2단) ---
        st.markdown("---")
        st.subheader("🕒 실시간 분 단위 데이터 유입 및 TTL 모니터링 (최근 10분 데이터)")

        q4 = """SELECT toStartOfMinute(event_time) as minute, count() as cnt
FROM default.ecommerce_logs
GROUP BY minute
ORDER BY minute ASC;"""

        t0 = time.time()
        df4 = client.query_df(q4) if client else pd.DataFrame()
        dt4 = (time.time() - t0) * 1000

        if not df4.empty:
            st.plotly_chart(
                px.line(
                    df4,
                    x="minute",
                    y="cnt",
                    markers=True,
                    title="Minute-level Data Density Timeline",
                ),
                use_container_width=True,
            )
            st.metric(label="타임라인 차트 렌더링 속도", value=f"{dt4:.1f} ms")
            with st.expander("📊 타임라인 모니터링에 사용된 클릭하우스 쿼리 보기", expanded=False):
                st.code(f"-- ⏱️ 쿼리 수행 속도: {dt4:.1f} ms\n{q4}", language="sql")

        st.info(
            "💡 **PoC 완벽 테스트 요령:** 데이터 생성 후 10분이 지나면, 왼쪽 사이드바의 **[⚡ TTL 강제 즉시 실행 (OPTIMIZE)]** 버튼을 누른 후 상단의 **[🔄 실시간 데이터 집계 및 차트 갱신]** 버튼을 차례로 누르세요. 만료된 과거 데이터 분(Minute) 블록이 그래프 상에서 완전히 축소되거나 밀려나는 역동적인 연출이 가능합니다."
        )
