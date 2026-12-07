-- Runs once, on the first start of an empty data volume (docker-entrypoint-initdb.d rule).
-- IF NOT EXISTS keeps it safe to re-run by hand.
CREATE EXTENSION IF NOT EXISTS vector;   -- embeddings for AI search (Week 6)
CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- fuzzy / typo-tolerant text matching
CREATE EXTENSION IF NOT EXISTS citext;   -- case-insensitive text, e.g. emails
