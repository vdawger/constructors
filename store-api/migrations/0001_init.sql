CREATE TABLE IF NOT EXISTS orders (
  id TEXT PRIMARY KEY,
  stripe_session_id TEXT NOT NULL UNIQUE,
  stripe_customer_id TEXT,
  email TEXT,
  name TEXT,
  shipping TEXT,
  items TEXT NOT NULL,
  amount_total_cents INTEGER NOT NULL,
  currency TEXT NOT NULL,
  charge_mode TEXT NOT NULL CHECK (charge_mode IN ('now', 'later')),
  status TEXT NOT NULL CHECK (status IN ('paid', 'card_saved', 'charged', 'refunded', 'canceled')),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_orders_status ON orders (status);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders (created_at DESC);

CREATE TABLE IF NOT EXISTS stripe_events (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL,
  created_at TEXT NOT NULL
);
