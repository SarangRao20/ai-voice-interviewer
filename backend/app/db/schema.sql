CREATE TABLE IF NOT EXISTS users (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email         text NOT NULL UNIQUE,
    name          text NOT NULL,
    password_hash text NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now()
);

-- One row per sign-up or sign-in attempt, successful or not.
CREATE TABLE IF NOT EXISTS auth_events (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email      text NOT NULL,
    kind       text NOT NULL CHECK (kind IN ('register', 'login')),
    succeeded  boolean NOT NULL,
    user_agent text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS auth_events_email_time ON auth_events (email, created_at DESC);

-- An interview setup: one role, its questions and what a strong answer covers. Shared by link.
CREATE TABLE IF NOT EXISTS roles (
    id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id         bigint NOT NULL REFERENCES users (id),
    token            text NOT NULL UNIQUE,
    title            text NOT NULL,
    duration_minutes int NOT NULL,
    questions        jsonb NOT NULL,
    created_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS roles_owner ON roles (owner_id, created_at DESC);

-- One candidate's interview. It exists only once they have consented.
CREATE TABLE IF NOT EXISTS interviews (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    role_id        bigint NOT NULL REFERENCES roles (id),
    candidate_name text NOT NULL,
    status         text NOT NULL DEFAULT 'consented' CHECK (status IN ('consented', 'live', 'ended')),
    consented_at   timestamptz NOT NULL DEFAULT now(),
    started_at     timestamptz,
    ended_at       timestamptz
);
CREATE INDEX IF NOT EXISTS interviews_role ON interviews (role_id, consented_at DESC);

ALTER TABLE interviews ADD COLUMN IF NOT EXISTS checkpoint jsonb NOT NULL DEFAULT '{}';
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS connection_id uuid;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS decision jsonb;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS candidate_email text;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS thanked_at timestamptz;
-- This candidate's questions when some were written from their resume; null means the role's.
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS questions jsonb;
-- A few lines summarising the resume, so the interviewer knows who it is talking to.
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS profile text;

-- A link for one named candidate. It starts one interview and then stops working.
CREATE TABLE IF NOT EXISTS invites (
    token          text PRIMARY KEY,
    role_id        bigint NOT NULL REFERENCES roles (id),
    candidate_name text NOT NULL,
    email          text NOT NULL,
    expires_at     timestamptz NOT NULL,
    interview_id   uuid REFERENCES interviews (id),
    created_at     timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE interviews ADD COLUMN IF NOT EXISTS report_status text;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS report_attempts int NOT NULL DEFAULT 0;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS report_due timestamptz;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS report_owner uuid;
CREATE INDEX IF NOT EXISTS interviews_report_due ON interviews(report_due)
    WHERE report_status IN ('pending','running');
