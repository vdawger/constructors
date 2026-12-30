export type ChargeMode = "now" | "later";

export type OrderStatus = "paid" | "card_saved" | "charged" | "refunded" | "canceled";

export type D1RunMeta = {
  changes?: number;
};

export type D1RunResult = {
  success: boolean;
  meta: D1RunMeta;
};

export type D1AllResult<T> = {
  results: T[];
  success: boolean;
};

export type D1PreparedStatementLike = {
  bind(...values: unknown[]): D1PreparedStatementLike;
  run(): Promise<D1RunResult>;
  all<T = Record<string, unknown>>(): Promise<D1AllResult<T>>;
  first<T = Record<string, unknown>>(): Promise<T | null>;
};

export type D1DatabaseLike = {
  prepare(query: string): D1PreparedStatementLike;
  batch(statements: readonly D1PreparedStatementLike[]): Promise<D1RunResult[]>;
};

export type Env = {
  DB: D1DatabaseLike;
  PREORDER_CHARGE_MODE: string;
  SHIPPING_COUNTRIES: string;
  AUTOMATIC_TAX: string;
  SITE_URL: string;
  STRIPE_SECRET_KEY?: string;
  STRIPE_WEBHOOK_SECRET?: string;
  ADMIN_TOKEN?: string;
};

export type OrderItemSnapshot = {
  sku: string;
  name: string;
  qty: number;
  unit_amount_cents: number;
  line_total_cents: number;
};

export type OrderRecord = {
  id: string;
  stripe_session_id: string;
  stripe_customer_id: string | null;
  email: string | null;
  name: string | null;
  shipping: string | null;
  items: string;
  amount_total_cents: number;
  currency: string;
  charge_mode: ChargeMode;
  status: OrderStatus;
  created_at: string;
  updated_at: string;
};

export type FetchLike = (input: string, init?: RequestInit) => Promise<Response>;

export type WorkerDeps = {
  fetchImpl: FetchLike;
  nowMs: () => number;
  generateId: () => string;
  stripeApiBase: string;
  rateLimitMaxPerMinute: number;
  stripeTimeoutMs: number;
};
