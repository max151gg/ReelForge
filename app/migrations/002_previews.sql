ALTER TABLE jobs ADD COLUMN kind TEXT NOT NULL DEFAULT 'final' CHECK(kind IN ('final','preview'));
CREATE TABLE previews (
    project_id TEXT NOT NULL, version INTEGER NOT NULL, job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    quality TEXT NOT NULL, PRIMARY KEY(project_id,version),
    FOREIGN KEY(project_id,version) REFERENCES versions(project_id,version) ON DELETE CASCADE
);
