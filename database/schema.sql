CREATE TABLE review_batches (
  id UUID PRIMARY KEY,
  source_label TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('accepted','processing','completed','failed')),
  review_count INTEGER NOT NULL CHECK (review_count BETWEEN 1 AND 100),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE reviews (
  id TEXT PRIMARY KEY,
  batch_id UUID NOT NULL REFERENCES review_batches(id) ON DELETE CASCADE,
  text_hash CHAR(64) NOT NULL,
  text TEXT NOT NULL,
  product_sku TEXT,
  published_at TIMESTAMPTZ
);

CREATE TABLE analysis_jobs (
  id UUID PRIMARY KEY,
  batch_id UUID NOT NULL REFERENCES review_batches(id) ON DELETE CASCADE,
  chunk_index INTEGER NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('queued','running','completed','failed')),
  prompt_version TEXT NOT NULL,
  model_digest TEXT,
  attempts INTEGER NOT NULL DEFAULT 0,
  error_code TEXT,
  UNIQUE (batch_id, chunk_index)
);

CREATE TABLE problems (
  id UUID PRIMARY KEY,
  batch_id UUID NOT NULL REFERENCES review_batches(id) ON DELETE CASCADE,
  theme TEXT NOT NULL,
  frequency INTEGER NOT NULL DEFAULT 0,
  severity TEXT NOT NULL CHECK (severity IN ('low','medium','high','unknown')),
  uncertainty NUMERIC(4,3) NOT NULL CHECK (uncertainty BETWEEN 0 AND 1),
  evidence_ids TEXT[] NOT NULL DEFAULT '{}'
);

CREATE TABLE response_drafts (
  id UUID PRIMARY KEY,
  batch_id UUID NOT NULL REFERENCES review_batches(id) ON DELETE CASCADE,
  source_review_id TEXT NOT NULL REFERENCES reviews(id),
  text TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('draft','approved','rejected')),
  prompt_version TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE audit_events (
  id BIGSERIAL PRIMARY KEY,
  batch_id UUID REFERENCES review_batches(id) ON DELETE SET NULL,
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  details JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
