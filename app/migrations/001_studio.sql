CREATE TABLE projects (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, prompt TEXT NOT NULL, options TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE versions (
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    version INTEGER NOT NULL, timeline TEXT NOT NULL, reason TEXT NOT NULL,
    created_at TEXT NOT NULL, PRIMARY KEY(project_id,version)
);
CREATE TABLE jobs (
    id INTEGER PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    status TEXT NOT NULL, stage TEXT NOT NULL, progress REAL NOT NULL DEFAULT 0,
    cancel INTEGER NOT NULL DEFAULT 0, error TEXT, created_at TEXT NOT NULL, ended_at TEXT
);
CREATE UNIQUE INDEX one_job ON jobs(project_id) WHERE status IN ('queued','running');
CREATE INDEX queue ON jobs(status,id);
CREATE TABLE events (
    id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    stage TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE exports (
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    version INTEGER NOT NULL, folder TEXT NOT NULL, created_at TEXT NOT NULL,
    PRIMARY KEY(project_id,version)
);
CREATE TABLE assets (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL, path TEXT NOT NULL,
    license TEXT NOT NULL, digest TEXT NOT NULL, metadata TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE profiles (
    id TEXT PRIMARY KEY, category TEXT NOT NULL, data TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE preferences (id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL);
