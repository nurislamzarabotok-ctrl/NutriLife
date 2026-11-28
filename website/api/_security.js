const crypto = require("crypto");

/**
 * Verify HMAC-SHA256 signed Mini App access token minted by the Telegram bot.
 * Token format: base64url(payload_json).base64url(hmac_sha256)
 * Payload: { uid: number, exp: number, ver: number }
 */
function verifyAccessToken(token, secret) {
  if (typeof token !== "string" || typeof secret !== "string" || secret.length < 16) {
    return { valid: false, reason: "invalid_config_or_token" };
  }
  const parts = token.trim().split(".");
  if (parts.length !== 2) {
    return { valid: false, reason: "malformed_token" };
  }
  const [payloadB64, sigB64] = parts;
  if (!payloadB64 || !sigB64 || payloadB64.length > 512 || sigB64.length > 128) {
    return { valid: false, reason: "invalid_length" };
  }

  const expectedSig = crypto
    .createHmac("sha256", secret)
    .update(payloadB64)
    .digest("base64url");

  const sigBuf = Buffer.from(sigB64, "utf8");
  const expBuf = Buffer.from(expectedSig, "utf8");
  if (sigBuf.length !== expBuf.length || !crypto.timingSafeEqual(sigBuf, expBuf)) {
    return { valid: false, reason: "bad_signature" };
  }

  try {
    const raw = Buffer.from(payloadB64, "base64url").toString("utf8");
    const payload = JSON.parse(raw);
    if (!payload || typeof payload.uid !== "number" || typeof payload.exp !== "number") {
      return { valid: false, reason: "invalid_payload" };
    }
    const nowSec = Math.floor(Date.now() / 1000);
    if (payload.exp < nowSec) {
      return { valid: false, reason: "expired" };
    }
    return { valid: true, payload };
  } catch {
    return { valid: false, reason: "parse_error" };
  }
}

/**
 * Simple in-memory sliding-window rate limiter per IP for serverless warm instances.
 */
const buckets = new Map();

function checkRateLimit(key, maxRequests, windowMs) {
  const now = Date.now();
  const entry = buckets.get(key) || [];
  const fresh = entry.filter((ts) => now - ts < windowMs);
  if (fresh.length >= maxRequests) {
    buckets.set(key, fresh);
    return { allowed: false, remaining: 0 };
  }
  fresh.push(now);
  buckets.set(key, fresh);
  // Prevent unbounded memory growth
  if (buckets.size > 2000) {
    const firstKey = buckets.keys().next().value;
    buckets.delete(firstKey);
  }
  return { allowed: true, remaining: maxRequests - fresh.length };
}

function sanitizeText(input, maxLen = 400) {
  if (typeof input !== "string") return "";
  return input
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "")
    .replace(/[<>]/g, "")
    .trim()
    .slice(0, maxLen);
}

function getClientIp(req) {
  const xff = req.headers["x-forwarded-for"];
  if (typeof xff === "string" && xff.length > 0) {
    return xff.split(",")[0].trim();
  }
  return req.socket?.remoteAddress || "unknown";
}

module.exports = {
  verifyAccessToken,
  checkRateLimit,
  sanitizeText,
  getClientIp,
};
