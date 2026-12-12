const encoder = new TextEncoder();

export const STRIPE_WEBHOOK_TOLERANCE_SECONDS = 300;

export function constantTimeEqual(a: string, b: string): boolean {
  const bytesA = encoder.encode(a);
  const bytesB = encoder.encode(b);
  const maxLen = Math.max(bytesA.length, bytesB.length);
  let diff = bytesA.length ^ bytesB.length;
  for (let i = 0; i < maxLen; i++) {
    diff |= (bytesA[i] ?? 0) ^ (bytesB[i] ?? 0);
  }
  return diff === 0;
}

function bytesToHex(bytes: Uint8Array): string {
  let out = "";
  for (const byte of bytes) {
    out += byte.toString(16).padStart(2, "0");
  }
  return out;
}

export async function computeStripeHmacHex(secret: string, signedPayload: string): Promise<string> {
  const key = await crypto.subtle.importKey(
    "raw",
    encoder.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const signatureBuffer = await crypto.subtle.sign("HMAC", key, encoder.encode(signedPayload));
  return bytesToHex(new Uint8Array(signatureBuffer));
}

export type SignatureVerifyResult = { ok: true; timestamp: number } | { ok: false; reason: string };

export async function verifyStripeSignature(params: {
  payload: string;
  header: string | null;
  secret: string;
  nowMs: number;
  toleranceSeconds?: number;
}): Promise<SignatureVerifyResult> {
  const { payload, header, secret, nowMs } = params;
  const tolerance = params.toleranceSeconds ?? STRIPE_WEBHOOK_TOLERANCE_SECONDS;

  if (!header || !secret) {
    return { ok: false, reason: "Missing signature header or webhook secret" };
  }

  let timestampStr: string | null = null;
  const signatures: string[] = [];

  for (const part of header.split(",")) {
    const idx = part.indexOf("=");
    if (idx <= 0) continue;
    const key = part.slice(0, idx).trim();
    const val = part.slice(idx + 1).trim();
    if (key === "t" && !timestampStr) {
      timestampStr = val;
    } else if (key === "v1" && val.length > 0) {
      signatures.push(val);
    }
  }

  if (!timestampStr || !/^\d+$/.test(timestampStr) || signatures.length === 0) {
    return { ok: false, reason: "Malformed Stripe-Signature header" };
  }

  const timestamp = Number.parseInt(timestampStr, 10);
  const nowSeconds = Math.floor(nowMs / 1000);
  if (Math.abs(nowSeconds - timestamp) > tolerance) {
    return { ok: false, reason: "Webhook timestamp outside tolerance" };
  }

  const expected = await computeStripeHmacHex(secret, `${timestampStr}.${payload}`);
  const matched = signatures.some((sig) => constantTimeEqual(sig.toLowerCase(), expected));
  if (!matched) {
    return { ok: false, reason: "Webhook signature mismatch" };
  }

  return { ok: true, timestamp };
}
