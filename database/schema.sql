-- ============================================================
--  CASTING MATCH - SQLite Schema
--  actors (1) ──< casting_results >── (1) projects
--  배우 한 명은 여러 작품에, 작품 하나는 여러 배우에 추천될 수 있다 (N:M).
-- ============================================================

PRAGMA foreign_keys = ON;

-- 배우 기본 정보
CREATE TABLE IF NOT EXISTS actors (
    actor_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name              TEXT    NOT NULL,
    age               INTEGER NOT NULL CHECK (age BETWEEN 1 AND 120),
    gender            TEXT    NOT NULL CHECK (gender IN ('남성', '여성')),
    height            REAL             CHECK (height IS NULL OR height BETWEEN 50 AND 250),
    experience_years  INTEGER NOT NULL DEFAULT 0 CHECK (experience_years >= 0),
    filmography       TEXT    NOT NULL DEFAULT '',   -- 주요 출연작 (연기 경력 서술)
    genres            TEXT    NOT NULL DEFAULT '',   -- 전문 장르 (쉼표 구분)
    acting_style      TEXT    NOT NULL DEFAULT '',   -- 연기 스타일 태그 (쉼표 구분)
    skills            TEXT    NOT NULL DEFAULT '',   -- 특기 (쉼표 구분)
    introduction      TEXT    NOT NULL DEFAULT '',   -- 자기소개
    profile_image     TEXT,                          -- assets/images/ 기준 상대 경로
    is_virtual        INTEGER NOT NULL DEFAULT 1 CHECK (is_virtual IN (0, 1)),
    created_at        TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at        TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- 작품 및 모집 배역 정보
CREATE TABLE IF NOT EXISTS projects (
    project_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    title                 TEXT    NOT NULL,
    genre                 TEXT    NOT NULL,
    production_company    TEXT    NOT NULL DEFAULT '',
    role_name             TEXT    NOT NULL,
    age_min               INTEGER NOT NULL CHECK (age_min BETWEEN 1 AND 120),
    age_max               INTEGER NOT NULL CHECK (age_max BETWEEN 1 AND 120),
    gender                TEXT    NOT NULL DEFAULT '무관' CHECK (gender IN ('남성', '여성', '무관')),
    required_style        TEXT    NOT NULL DEFAULT '',
    character_description TEXT    NOT NULL DEFAULT '',
    required_skills       TEXT    NOT NULL DEFAULT '',
    min_experience        INTEGER NOT NULL DEFAULT 0 CHECK (min_experience >= 0),
    status                TEXT    NOT NULL DEFAULT '모집중' CHECK (status IN ('모집중', '모집마감', '보류')),
    created_at            TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at            TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    CHECK (age_min <= age_max)
);

-- 작품-배우 매칭 결과 (연결 테이블)
CREATE TABLE IF NOT EXISTS casting_results (
    match_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id            TEXT    NOT NULL,              -- 한 번의 매칭 실행을 묶는 식별자
    project_id        INTEGER NOT NULL,
    actor_id          INTEGER NOT NULL,
    rank              INTEGER NOT NULL CHECK (rank >= 1),
    total_score       REAL    NOT NULL CHECK (total_score BETWEEN 0 AND 100),
    age_score         REAL    NOT NULL,
    genre_score       REAL    NOT NULL,
    style_score       REAL    NOT NULL,
    experience_score  REAL    NOT NULL,
    skill_score       REAL    NOT NULL,
    reason            TEXT    NOT NULL DEFAULT '',
    reason_source     TEXT    NOT NULL DEFAULT 'template' CHECK (reason_source IN ('ai', 'template')),
    matched_at        TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (project_id) REFERENCES projects (project_id) ON DELETE CASCADE,
    FOREIGN KEY (actor_id)   REFERENCES actors (actor_id)     ON DELETE CASCADE,
    UNIQUE (run_id, actor_id)
);

CREATE INDEX IF NOT EXISTS idx_results_project ON casting_results (project_id);
CREATE INDEX IF NOT EXISTS idx_results_actor   ON casting_results (actor_id);
CREATE INDEX IF NOT EXISTS idx_results_run     ON casting_results (run_id);
CREATE INDEX IF NOT EXISTS idx_actors_name     ON actors (name);
