# 🚀 ClickHouse 대용량 데이터 대시보드 PoC 프로젝트

![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=flat-square&logo=python&logoColor=white)
![ClickHouse](https://img.shields.io/badge/ClickHouse-20+-FFCC00?style=flat-square&logo=clickhouse&logoColor=black)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

본 프로젝트는 데이터가 폭발적으로 증가하는 현대의 빅데이터 환경에서, 오픈소스 컬럼 지향(Column-oriented) DBMS인 **클릭하우스(ClickHouse)**가 대용량 분석 및 실시간 데이터 시각화 요구사항을 얼마나 안정적이고 신속하게 처리할 수 있는지 검증하기 위한 성능 평가용 대시보드 PoC(Proof of Concept)입니다.

Python의 대화형 웹 프레임워크인 **Streamlit**과 고속 데이터 처리에 특화된 **ClickHouse**를 연동하여 가상의 이커머스 로그 데이터 **1,000만 건**을 대상으로 인프라의 한계 성능을 시험하고 시각적 대시보드로 결과를 증명합니다.

---

## 💡 프로젝트 배경 및 문제 정의

- **기존 RDBMS의 한계:** MySQL, PostgreSQL 등 전통적인 행 지향(Row-oriented) 데이터베이스는 수백만~수천만 건 이상의 대용량 데이터 환경에서 통계 연산(`SUM`, `AVG`, `COUNT DISTINCT` 등)을 수행할 때 인덱스 설계의 한계와 디스크 I/O 병목으로 인해 쿼리 응답 시간이 수 초에서 수 분까지 지연되는 고질적인 문제가 있습니다.
- **실시간 대시보드의 요구:** 비즈니스 의사결정을 위한 분석 대시보드는 사용자 경험(UX)을 위해 1초 미만(Sub-second)의 즉각적인 인터랙션 응답을 보장해야 하지만, 대용량 원천 데이터(Raw Data)를 실시간 집계(On-the-fly)하면서 이를 달성하기는 매우 어렵습니다.
- **스토리지 비용 및 데이터 라이프사이클 관리:** 실시간 분석 시스템에서는 지속적으로 유입되는 대량의 데이터를 효율적으로 정제하고, 일정 기간이 지난 데이터는 자동으로 파기하여 스토리지 공간을 최적화하는 휘발성 관리 메커니즘이 필수적입니다.

---

<img src="./main.png" width="800" height="300">

## ✨ 핵심 기능 및 PoC 목적

### 1. 1,000만 건 데이터 초고속 생성 (Sub-second 대용량 집계)

- Python 애플리케이션 단의 데이터 루프 생성 및 네트워크 전송 병목을 완전히 제거했습니다.
- ClickHouse 내장 함수와 가상 시퀀스 생성 엔진(`numbers()`, `randCanonical()`)을 활용하여, **단 몇 초 만에 1,000만 건의 데이터셋을 DB 내부에서 직접 자가 생성 및 적재**합니다.
- 복잡한 그룹화(`GROUP BY`) 연산 결과가 1초 미만(십~수백 밀리초) 안에 반환되는 성능을 정량적으로 검증합니다.

### 2. 데이터 라이프사이클(TTL) 자동화 검증

- 테이블 생성 정의 단계(DDL)에서 `TTL event_time + INTERVAL 10 MINUTE` 설정을 적용했습니다.
- 별도의 배치 프로그램이나 삭제 스크립트 없이도, 데이터 유입 10분 후 백그라운드에서 자동으로 블록 단위 데이터가 물리적 파기되는 구조를 실시간 시각화 차트로 모니터링합니다.

### 3. 초고속 집계 성능 실시간 모니터링 (`ms` 단위)

- `COUNT(*)` 및 조건별 그룹화 속도 측정 지표를 화면에 실시간 노출합니다.
- 고유 사용자 수 카운트 시 정확한 연산(`uniqExact`)과 하이퍼로그로그(HyperLogLog) 기반의 초고속 근사 연산(`uniq`)의 속도 및 데이터 정밀도의 트레이드오프를 비교 분석합니다.
- 대용량 카테고리성 문자열 데이터에 최적화된 `LowCardinality` 데이터 타입의 유효성을 검증합니다.

### 4. Streamlit 대화형 시각화

- 실시간 집계된 데이터를 Plotly와 연동하여 파이 차트, 바 차트, 그리고 실시간 데이터 유입 및 TTL 만료 관측용 라인 차트로 유연하게 표현합니다.

---

## 🛠️ 기술 스택 (Tech Stack)

- **Backend / Database:** ClickHouse
- **Frontend / Dashboard:** Streamlit
- **Language:** Python 3.x
- **Data Manipulation & Visualization:** Pandas, Plotly
- **Database Driver:** `clickhouse-connect` (HTTP 기반 고속 커넥터)

---

## 📂 파일 구조 (Project Structure)

```text
📁 clickhouse-poc-dashboard/
│
├── 📄 app.py              # Streamlit 대시보드 메인 소스 코드
├── 📄 requirements.txt    # 의존성 패키지 정의 파일
└── 📄 README.md           # 프로젝트 가이드라인 및 설명서
```

````

---

## 🚀 시작하기 및 실행 방법

### 1. ClickHouse 서버 구동

본 대시보드는 기본적으로 `localhost:8123` (HTTP 포트) 인터페이스를 통해 클릭하우스에 연결됩니다. Docker를 사용하여 로컬 환경에 간편하게 인스턴스를 실행할 수 있습니다.

```bash
docker run -d --name clickhouse-server -p 8123:8123 -p 9000:9000 yandex/clickhouse-server

```

### 2. 가상환경 구축 및 패키지 설치

프로젝트 폴더로 이동한 뒤 가상환경을 생성하고 의존성 패키지를 설치합니다.

```bash
# 가상환경 생성 및 활성화
python -m venv venv
source venv/bin/activate  # Windows 환경: venv\Scripts\activate

# 필수 라이브러리 일괄 설치
pip install -r requirements.txt

```

### 3. Streamlit 앱 실행

```bash
streamlit run app.py

```

> 명령어를 실행하면 브라우저 창이 자동으로 열리며 대시보드 웹 화면(`http://localhost:8501`)으로 진입합니다.

---

## 💡 주요 소스 코드 상세 설명 (`app.py`)

### 🔹 1. ClickHouse 커넥션 캐싱 최적화

Streamlit은 이벤트 발생 시 전체 스크립트를 재실행하는 특성이 있습니다. 매번 DB 커넥션을 새로 맺는 오버헤드를 방지하기 위해 `@st.cache_resource`로 커넥션 풀을 메모리에 고정합니다.

```python
@st.cache_resource
def get_clickhouse_client():
    return clickhouse_connect.get_client(
        host='localhost', port=8123, username='default', password='', database='default'
    )

```

### 🔹 2. TTL 기반의 MergeTree 테이블 정의 (DDL)

시계열/로그 데이터에 최적화된 `MergeTree` 엔진을 사용합니다. 정렬 키(`ORDER BY`) 조정을 통해 인덱싱을 최적화하고, 하단에 10분 자동 파기 TTL 조건을 결합했습니다.

```sql
CREATE OR REPLACE TABLE default.ecommerce_logs (
    event_time DateTime,
    user_id UInt32,
    category LowCardinality(String),
    action Enum8('view'=1, 'cart'=2, 'purchase'=3),
    amount Float64,
    ip_address String
) ENGINE = MergeTree()
ORDER BY (action, category, event_time)
TTL event_time + INTERVAL 10 MINUTE;

```

### 🔹 3. ClickHouse 내부 대량 데이터 자가 생성 원리

`numbers(10000000)` 가상 테이블 시스템을 활용합니다. 가상 행 번호를 기반으로 난수를 발생시켜 디스크에 직렬화하므로 네트워크 병목과 GC 부담 없이 대량 데이터를 즉시 적재할 수 있습니다.

```sql
INSERT INTO default.ecommerce_logs
SELECT
    now() - lround(randCanonical() * 600) as event_time, -- 현재 시간 기준 0~10분 전 균등 분포
    100000 + (number % 900000) as user_id,
    transform(number % 5, [0, 1, 2, 3, 4], ['Electronics', 'Fashion', 'Home', 'Beauty', 'Sports']) as category,
    ...
FROM numbers(10000000);

```

### 🔹 4. 실시간 분 단위 데이터 유입 및 TTL 모니터링

현재 시점을 기준으로 분 단위 적재 밀도를 파악하기 위해 `toStartOfMinute(event_time)` 함수로 타임버킷(Time Bucket)을 만들어 그룹화합니다. 10분이 지난 데이터 블록들이 자동으로 Drop되는 현상을 라인 차트로 실시간 관측합니다.

---

## 🔥 PoC 검증 가이드 (체감 포인트)

1. **초고속 데이터 적재:** 사이드바에서 데이터 건수를 `10,000,000 건`으로 선택하고 생성 버튼을 누르면, 단 몇 초 만에 대량의 로우가 생성 및 바인딩되는 압도적인 인서트 속도를 확인할 수 있습니다.
2. **Sub-second 쿼리 레이턴시:** 메인 화면에 표기되는 `ms(밀리초)` 단위를 주목하세요. 1,000만 건을 전수 조사하며 수행하는 복잡한 집계 연산이 모두 **10ms ~ 80ms(0.01초 ~ 0.08초)** 내외로 끝나는 성능을 체감할 수 있습니다.
3. **근사 집계 알고리즘 비교:** 고유 사용자 수 카운트 시 정확한 집계(`uniqExact`)와 대용량 특화 하이퍼로그로그 함수(`uniq`)의 응답 시간 차이를 비교하며 프로덕션 아키텍처 설계 기준을 수립합니다.

---

## 📄 라이선스 (License)

본 프로젝트는 [MIT License](https://www.google.com/search?q=LICENSE) 라이선스 하에 배포 및 사용이 가능합니다.

```

```
````
