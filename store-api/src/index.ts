import { handleAdminOrdersCsv } from "./admin.ts";
import { handleCheckout } from "./checkout.ts";
import type { Env, WorkerDeps } from "./types.ts";
import { handleStripeWebhook } from "./webhook.ts";

const DEFAULT_STRIPE_API_BASE = "https://api.stripe.com";

export function createStoreWorker(overrides?: Partial<WorkerDeps>): {
  fetch: (request: Request, env: Env) => Promise<Response>;
  resetRateLimiter: () => void;
} {
  const deps: WorkerDeps = {
    fetchImpl: overrides?.fetchImpl ?? ((input, init) => fetch(input, init)),
    nowMs: overrides?.nowMs ?? (() => Date.now()),
    generateId: overrides?.generateId ?? (() => crypto.randomUUID()),
    stripeApiBase: (overrides?.stripeApiBase ?? DEFAULT_STRIPE_API_BASE).replace(/\/+$/, ""),
    rateLimitMaxPerMinute: overrides?.rateLimitMaxPerMinute ?? 30,
  };
  const rateLimiter = new Map<string, number[]>();

  return {
    resetRateLimiter(): void {
      rateLimiter.clear();
    },
    async fetch(request: Request, env: Env): Promise<Response> {
      const url = new URL(request.url);
      const path = url.pathname;

      if (path === "/api/checkout") {
        if (request.method !== "POST") {
          return new Response(JSON.stringify({ error: "Method not allowed." }), {
            status: 405,
            headers: { "Content-Type": "application/json; charset=utf-8", Allow: "POST" },
          });
        }
        return handleCheckout(request, env, deps, rateLimiter);
      }

      if (path === "/api/stripe-webhook") {
        if (request.method !== "POST") {
          return new Response(JSON.stringify({ error: "Method not allowed." }), {
            status: 405,
            headers: { "Content-Type": "application/json; charset=utf-8", Allow: "POST" },
          });
        }
        return handleStripeWebhook(request, env, deps);
      }

      if (path === "/api/admin/orders.csv") {
        if (request.method !== "GET") {
          return new Response(JSON.stringify({ error: "Method not allowed." }), {
            status: 405,
            headers: { "Content-Type": "application/json; charset=utf-8", Allow: "GET" },
          });
        }
        return handleAdminOrdersCsv(request, env);
      }

      return new Response(JSON.stringify({ error: "Not found." }), {
        status: 404,
        headers: { "Content-Type": "application/json; charset=utf-8" },
      });
    },
  };
}

const worker = createStoreWorker();

export default {
  fetch(request: Request, env: Env): Promise<Response> {
    return worker.fetch(request, env);
  },
};
