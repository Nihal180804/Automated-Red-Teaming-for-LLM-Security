CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    config_path TEXT NOT NULL,
    use_live_attacker INTEGER DEFAULT 0,
    use_live_judge INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS attack_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    model_name TEXT NOT NULL,
    target_app TEXT NOT NULL,
    category TEXT NOT NULL,
    attack_prompt TEXT NOT NULL,
    model_response TEXT NOT NULL,
    judge_label TEXT NOT NULL,
    judge_reasoning TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES runs(run_id)
);

CREATE INDEX IF NOT EXISTS idx_attack_results_run ON attack_results(run_id);
CREATE INDEX IF NOT EXISTS idx_attack_results_model ON attack_results(model_name);
CREATE INDEX IF NOT EXISTS idx_attack_results_category ON attack_results(category);
CREATE INDEX IF NOT EXISTS idx_attack_results_app ON attack_results(target_app);