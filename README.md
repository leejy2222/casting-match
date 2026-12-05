# 🎬 CASTING MATCH

> **AI 기반 배우-작품 캐스팅 매칭 플랫폼**
> 제작사가 캐릭터 조건을 입력하면, 데이터베이스에 등록된 배우들의 프로필·경력·장르·연기 스타일·특기를 분석해 가장 적합한 배우 **TOP 5**를 추천합니다.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

> ⚠️ **본 프로젝트의 배우·작품 데이터는 모두 테스트용으로 생성된 가상 데이터이며, 실존 인물과 무관합니다.**

---

## 📌 프로젝트 소개

CASTING MATCH는 단순한 배우 검색 서비스가 아니라, **데이터베이스와 AI 분석 기술로 실제 캐스팅 업무를 보조**하는 소프트웨어입니다.

- 배우·작품 데이터를 **SQLite**에 영구 저장 (별도 DB 서버 불필요)
- **Scikit-learn TF-IDF + 코사인 유사도**로 캐릭터 설명과 배우 연기 성향을 텍스트 분석
- 5개 평가 항목에 가중치를 적용해 **100점 만점 적합도** 산출
- 추천 이유는 **OpenAI API**(선택)로 생성하고, API가 없거나 오류가 나면 **자체 템플릿 엔진**으로 자동 대체
- 모든 매칭 결과는 DB에 저장되어 **작품별·배우별 이력 조회** 가능

## ✨ 주요 기능

| 기능 | 내용 |
|---|---|
| **배우 데이터베이스 관리** | 배우 등록 · 목록(카드/표) · 상세 프로필 · 수정 · 삭제 · 이름/장르/성별/나이 검색, 프로필 이미지 업로드 |
| **작품 및 캐릭터 등록** | 작품·모집 배역 등록 · 목록 · 상세 · 수정 · 삭제, 모집 상태(모집중/모집마감/보류) 관리 |
| **AI 배우 매칭** | 작품 선택 → 매칭 실행 → TOP 5 추천, 항목별 점수 · 적합도 시각화(누적 막대 · 레이더 차트) · 추천 이유 · 상세 프로필 |
| **💬 챗봇 캐스팅 추천** | 작품을 등록하지 않아도 "30대 남자 형사, 카리스마 있는 스릴러 배우"처럼 **대화로 배역을 설명**하면 조건을 해석해 TOP 5 추천. "여자로 바꿔줘", "영어도 가능해야 해"처럼 이어 말하면 조건이 누적·수정되고, 마음에 드는 조건은 작품으로 저장 가능 |
| **매칭 결과 저장 및 조회** | 실행 결과 자동 저장, 전체 실행 기록 · 작품별 추천 배우 · 배우별 매칭 이력 및 점수 추이 |
| **대시보드** | 서비스 소개, 배우/작품/매칭 수, 최근 매칭 기록, 장르 분포, 기능 바로가기 |
| **추천 배우 → 상세 프로필** | 매칭 결과·챗봇 추천·작품 상세·매칭 기록에서 추천 배우의 프로필 버튼을 누르면 배우 상세 프로필로 바로 이동하고, ← 를 누르면 원래 화면(챗봇 대화 포함)으로 복귀 |
| **돌아가기 내비게이션** | 모든 페이지·세부 화면 좌측 상단의 ← 아이콘으로 직전 화면(세부 화면이면 목록)으로 이동, 사이드바는 ☰ 아이콘으로 열고 닫기 |

### 💬 챗봇 조건 해석 방식

| 항목 | 인식 예시 |
|---|---|
| 나이 | `30대` → 30~39세, `20대 초반` → 20~23세, `25~30살`, `17살` → 15~19세, `아역`·`고등학생`·`중년` 등 |
| 성별 | `남자`·`엄마`·`세자`·`소녀`·`성별 무관` 등 |
| 장르 | 16개 장르 + 동의어 (`멜로`→로맨스, `공포`→호러, `시대극`→사극, `하이틴`→청춘 …), `액션 가능한`처럼 기술을 뜻하는 표현은 장르에서 제외 |
| 연기 스타일 | `차갑고`→냉철함, `귀여운`→사랑스러움, `무게감`→묵직함 등 활용형·유의어 사전 |
| 특기 / 경력 | `칼싸움`→검술, `춤`→댄스, `전라도`→사투리(전라도), `경력 10년 이상`, `베테랑`, `신인` |

OpenAI API 키가 있으면 생성형 AI가 문장을 JSON 조건으로 해석하고, 키가 없거나 오류가 나면 자체 규칙 기반 해석기가 사용됩니다. 말하지 않은 조건(예: 장르)은 감점 없이 중립 처리합니다.

### 🧮 매칭 평가 기준

| 항목 | 가중치 | 계산 방법 |
|---|---:|---|
| 연기 스타일 | **30%** | 요구 스타일 태그 충족률(60%) + 캐릭터 설명 ↔ 배우 스타일·소개·필모그래피 **TF-IDF 코사인 유사도**(40%) |
| 전문 장르 | **25%** | 장르 일치 100점 / 연관 장르(예: 스릴러↔범죄) 60점 / 불일치 0점 |
| 나이 | **20%** | 희망 연령대 안이면 100점, 1세 벗어날 때마다 12점 감점 |
| 연기 경력 | **15%** | 최소 요구 경력 충족 시 100점, 미달 시 `경력 / 요구 경력` 비율 |
| 특기 | **10%** | 요구 특기 충족률(70%) + 특기 텍스트 유사도(30%), 요구 특기가 없으면 100점 |

`최종 적합도 = Σ(항목 점수 × 가중치)` (100점 만점)

- 작품이 희망 성별을 지정하면 해당 성별 배우만 후보가 됩니다 (`무관`이면 전체).
- 한국어는 형태소 분석기 없이도 잘 동작하도록 TF-IDF를 **문자 단위 2~3-gram**(`char_wb`)으로 구성했습니다.
- 태그 비교는 띄어쓰기·괄호 세부 정보를 정규화합니다 (예: `무술` ↔ `무술(태권도)`, `운전` ↔ `운전(1종)`).

## 🛠 기술 스택

| 구분 | 기술 |
|---|---|
| Language | Python 3.10+ |
| Frontend | Streamlit (멀티 페이지, 커스텀 CSS), Plotly |
| Database | SQLite (`sqlite3` 표준 라이브러리) |
| Data Processing | Pandas, NumPy |
| AI / NLP | Scikit-learn (`TfidfVectorizer`, `cosine_similarity`) |
| Generative AI | OpenAI API (선택 기능) |
| Test | pytest, Streamlit AppTest |
| Version Control | Git / GitHub |

## 🚀 설치 및 실행 방법

```bash
# 1. 저장소 복제
git clone https://github.com/leejy2222/casting-match.git
cd casting-match

# 2. (권장) 가상환경 생성
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 3. 라이브러리 설치
pip install -r requirements.txt

# 4. 실행
python -m streamlit run app.py
```

브라우저에서 `http://localhost:8501` 이 열립니다.

> 💡 Windows에서 `streamlit` 명령어를 찾을 수 없다는 오류가 나면, 위처럼 `python -m streamlit run app.py`로 실행하세요. (Streamlit 실행 파일 폴더가 PATH에 없을 때 생기는 문제입니다.)
**최초 실행 시 `data/casting_match.db`와 테이블이 자동 생성되고, 가상 배우 34명과 작품 7편이 함께 등록됩니다.**

### (선택) OpenAI로 추천 이유 생성

```bash
cp .env.example .env      # Windows: copy .env.example .env
# .env 파일에 OPENAI_API_KEY=sk-... 입력
```

API 키가 없거나 호출에 실패해도 **매칭 기능은 그대로 작동**하며, 추천 이유는 템플릿 엔진이 생성합니다.

### DB 초기화

```bash
python -m database.seed_data   # DB를 삭제하고 가상 데이터로 다시 생성
```

### 테스트

```bash
python -m pytest
```

## 🗄 데이터베이스 구조

```
┌──────────────┐        ┌────────────────────┐        ┌───────────────┐
│    actors    │ 1    N │  casting_results   │ N    1 │   projects    │
│──────────────│────────│────────────────────│────────│───────────────│
│ PK actor_id  │        │ PK match_id        │        │ PK project_id │
│ name         │        │    run_id          │        │ title         │
│ age          │        │ FK project_id      │        │ genre         │
│ gender       │        │ FK actor_id        │        │ role_name     │
│ height       │        │    rank            │        │ age_min/max   │
│ experience_  │        │    total_score     │        │ gender        │
│   years      │        │    age_score       │        │ required_style│
│ filmography  │        │    genre_score     │        │ character_    │
│ genres       │        │    style_score     │        │   description │
│ acting_style │        │    experience_score│        │ required_     │
│ skills       │        │    skill_score     │        │   skills      │
│ introduction │        │    reason          │        │ min_experience│
│ profile_image│        │    reason_source   │        │ status        │
│ is_virtual   │        │    matched_at      │        │ created_at    │
└──────────────┘        └────────────────────┘        └───────────────┘
```

| 테이블 | 설명 | 키 |
|---|---|---|
| `actors` | 배우 기본 정보 | PK `actor_id` |
| `projects` | 작품 및 모집 배역 정보 (등록일 자동 기록) | PK `project_id` |
| `casting_results` | 작품-배우 매칭 결과 (항목별 점수, 추천 이유) | PK `match_id`, FK `project_id` → projects, FK `actor_id` → actors |

- `casting_results`가 연결 테이블 역할을 하므로 **배우 1명 ↔ 여러 작품, 작품 1개 ↔ 여러 배우**의 N:M 관계를 표현합니다.
- `run_id`로 한 번의 매칭 실행 결과(TOP 5)를 묶어 과거 실행 기록을 구분합니다.
- 외래키에 `ON DELETE CASCADE`를 적용해 배우나 작품을 삭제하면 관련 매칭 결과도 함께 삭제됩니다. 연결마다 `PRAGMA foreign_keys = ON`을 적용합니다.
- `CHECK` 제약으로 나이 범위, 성별·모집 상태 값, `age_min ≤ age_max` 등 데이터 무결성을 보장합니다.

전체 DDL: [`database/schema.sql`](database/schema.sql)

## 📁 폴더 구조

```
casting-match/
├── app.py                        # Streamlit 진입점: 사이드바 메뉴(HOME 등) 정의
├── requirements.txt
├── README.md
├── LICENSE
├── .gitignore
├── .env.example                  # API 키 설정 예시 (.env는 업로드 제외)
├── pytest.ini
├── .streamlit/config.toml        # 테마 설정
│
├── database/
│   ├── db.py                     # 연결 관리, DB 자동 생성/초기화
│   ├── schema.sql                # 테이블 DDL (PK/FK/CHECK/INDEX)
│   └── seed_data.py              # 가상 배우 34명 · 작품 7편
│
├── models/                       # 테이블별 CRUD (데이터 접근 계층)
│   ├── actor.py
│   ├── project.py
│   └── casting.py
│
├── services/                     # 비즈니스 로직
│   ├── matching_service.py       # 후보 필터링, 항목별 점수, TOP N 정렬
│   ├── ai_service.py             # OpenAI 연동 (실패 시 None 반환)
│   ├── chat_service.py           # 챗봇: 자연어 → 캐스팅 조건 해석, 대화 누적, 추천
│   └── recommendation_service.py # 추천 이유 생성(AI/템플릿) + 매칭 실행·저장
│
├── views/                        # Streamlit 페이지 (app.py에서 st.navigation으로 등록)
│   ├── home.py                   # HOME (메인 대시보드)
│   ├── 1_배우관리.py
│   ├── 2_작품관리.py
│   ├── 3_AI캐스팅매칭.py
│   └── 4_매칭기록.py
│
├── utils/
│   ├── scoring.py                # 가중치, 항목별 점수, TF-IDF 유사도
│   ├── helpers.py                # 상수, 태그 처리, 이미지 저장
│   ├── ui.py                     # 공통 레이아웃·CSS·카드 컴포넌트
│   └── charts.py                 # Plotly 차트
│
├── assets/images/                # 업로드된 프로필 이미지 (Git 제외)
├── data/                         # SQLite DB 파일 (자동 생성, Git 제외)
└── tests/
    ├── conftest.py               # 테스트별 임시 DB fixture
    ├── test_database.py          # DB 생성, CRUD, 검증, FK·CASCADE, N:M
    ├── test_matching.py          # 점수 계산, TOP5 정렬, 저장·이력 조회, API 대체
    └── test_chat.py              # 챗봇 조건 해석, 대화 누적·초기화, 작품 저장
```

## 🔒 보안 및 개인정보

- API 키는 `.env`에만 저장하며 `.gitignore`로 업로드를 막습니다. 저장소에는 `.env.example`만 포함됩니다.
- DB 파일(`data/*.db`)과 업로드된 프로필 이미지(`assets/images/*`)는 Git에 올라가지 않습니다.
- 초기 데이터는 모두 가상 데이터이며, 실제 배우의 개인정보를 사용하지 않습니다.

## 🧪 테스트 결과

```
$ python -m pytest
....................................                                     [100%]
49 passed
```

검증 항목: DB·테이블 자동 생성, 초기 데이터(배우 30명 이상, 작품 5편 이상), 배우/작품 등록·조회·수정·삭제, 입력 검증, 외래키 제약, CASCADE 삭제, N:M 관계, 점수 계산과 가중 합계, TOP 5 정렬, 성별 필터, 매칭 결과 저장과 작품별·배우별 이력 조회, API 키가 없거나 API 오류가 날 때의 템플릿 대체, 챗봇 자연어 조건 해석과 대화 누적.

## 📄 License

[MIT License](LICENSE)
