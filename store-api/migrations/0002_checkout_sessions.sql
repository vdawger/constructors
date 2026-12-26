-- Funnel correlation: one row per Stripe Checkout Session, keyed for joins on checkout_ref.
-- status: 'created' (session opened), 'completed' (checkout.session.completed),
--         'expired' (checkout.session.expired without completing = abandoned).
CREATE TABLE IF NOT EXISTS checkout_sessions (
  stripe_session_id TEXT PRIMARY KEY,
  checkout_ref TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('created', 'completed', 'expired')),
  payment_status TEXT,
  items TEXT,
  amount_total_cents INTEGER,
  currency TEXT,
  charge_mode TEXT CHECK (charge_mode IN ('now', 'later')),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  completed_at TEXT,
  expired_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_checkout_sessions_checkout_ref ON checkout_sessions (checkout_ref);
CREATE INDEX IF NOT EXISTS idx_checkout_sessions_status ON checkout_sessions (status);
CREATE INDEX IF NOT EXISTS idx_checkout_sessions_created_at ON checkout_sessions (created_at DESC);
