CREATE TABLE IF NOT EXISTS votes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  session_hash TEXT NOT NULL,
  pair_id TEXT NOT NULL,
  position TEXT NOT NULL,
  label TEXT NOT NULL,
  reason TEXT NOT NULL DEFAULT '',
  other_reason TEXT NOT NULL DEFAULT '',
  tags TEXT NOT NULL DEFAULT '[]',
  ip_hash TEXT NOT NULL,
  country TEXT NOT NULL DEFAULT ''
);

CREATE UNIQUE INDEX IF NOT EXISTS votes_once ON votes(session_hash, pair_id);
CREATE INDEX IF NOT EXISTS votes_pair ON votes(pair_id);

CREATE TABLE IF NOT EXISTS rate_limits (
  bucket TEXT PRIMARY KEY,
  count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS pairs (
  id TEXT PRIMARY KEY,
  genre TEXT NOT NULL DEFAULT '',
  a TEXT NOT NULL,
  b TEXT NOT NULL,
  a_spans TEXT NOT NULL DEFAULT '[]',
  b_spans TEXT NOT NULL DEFAULT '[]',
  active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS pairs_active ON pairs(active, created_at);

