CREATE TABLE scores (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT NOT NULL UNIQUE,            -- the 10 clean characters: each code counts once
  rules TEXT NOT NULL,
  level INTEGER NOT NULL,
  points INTEGER NOT NULL,
  name TEXT NOT NULL,
  name_key TEXT NOT NULL,               -- the name in lower case: one row per name in the table
  created_at INTEGER NOT NULL,          -- milliseconds
  ip_short TEXT,                        -- erased after 30 days
  status TEXT NOT NULL CHECK (status IN ('public', 'review', 'hidden')),
  verified INTEGER NOT NULL DEFAULT 0,  -- the owner confirmed it is the pro
  best INTEGER NOT NULL DEFAULT 0       -- the best public run of its name: the ones in the table
);
CREATE INDEX scores_table ON scores (rules, level DESC, points DESC, id) WHERE status = 'public' AND best = 1;
CREATE INDEX scores_name ON scores (rules, name_key);
CREATE TABLE tries (who TEXT NOT NULL, at INTEGER NOT NULL); -- who: a hash of the address; erased after a day
CREATE INDEX tries_who ON tries (who, at);
