import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const [secret, validToken, expiredToken, forgedToken] = process.argv.slice(2);
process.env.BOOK_TOKEN_SECRET = secret;

const bookHandler = require("../website/api/book.js");
const chatHandler = require("../website/api/chat.js");

function mockRes() {
  const r = {
    statusCode: 200,
    body: null,
    status(code) {
      this.statusCode = code;
      return this;
    },
    json(data) {
      this.body = data;
      return this;
    },
  };
  return r;
}

// 1. /api/book rejects wrong HTTP method
{
  const res = mockRes();
  bookHandler({ method: "POST", headers: {}, query: {} }, res);
  assert.equal(res.statusCode, 405);
}

// 2. /api/book rejects missing, forged, and expired tokens (403)
for (const bad of ["", forgedToken, expiredToken, "not.a.valid.token"]) {
  const res = mockRes();
  bookHandler({ method: "GET", headers: { "x-forwarded-for": "10.0.0.1" }, query: { token: bad } }, res);
  assert.equal(res.statusCode, 403, `Expected 403 for token: ${bad}`);
  assert.equal(res.body.unlocked, false);
}

// 3. /api/book accepts Python-signed HMAC token and returns full 21 days + GI guide
{
  const res = mockRes();
  bookHandler({ method: "GET", headers: { "x-forwarded-for": "10.0.0.2" }, query: { token: validToken } }, res);
  assert.equal(res.statusCode, 200);
  assert.equal(res.body.unlocked, true);
  assert.equal(res.body.uid, 777888);
  assert.equal(res.body.days.length, 21);
  assert.ok(res.body.days[20].ru.content.length > 50);
  assert.ok(res.body.days[20].kz.content.length > 50);
  assert.ok(res.body.insulin_guide.ru.allowed.length > 0);
}

// 4. /api/chat rejects malformed JSON cleanly (400)
{
  const res = mockRes();
  await chatHandler({ method: "POST", headers: { "x-forwarded-for": "10.0.0.3" }, body: "{bad json" }, res);
  assert.equal(res.statusCode, 400);
}

// 5. /api/chat sanitizes XSS tags and enforces free IP rate limit (7 requests/day -> 8th gets 429)
for (let i = 1; i <= 8; i++) {
  const res = mockRes();
  await chatHandler(
    {
      method: "POST",
      headers: { "x-forwarded-for": "10.0.0.99" },
      body: { message: `<script>alert(1)</script> Какой звук поможет уснуть? #${i}`, lang: "ru" },
    },
    res
  );
  if (i <= 7) {
    assert.equal(res.statusCode, 200, `Expected 200 on request ${i}`);
    assert.ok(!res.body.reply.includes("<script>"), "XSS tag leaked in AI reply!");
    assert.equal(res.body.mode, "preview");
  } else {
    assert.equal(res.statusCode, 429, "Expected 429 rate limit on 8th free request!");
  }
}

console.log("ALL NODEJS API & CYBERSECURITY TESTS PASSED!");
