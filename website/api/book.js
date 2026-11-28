const fs = require("fs");
const path = require("path");
const { verifyAccessToken, checkRateLimit, getClientIp } = require("./_security");

let cachedKb = null;
function loadKb() {
  if (!cachedKb) {
    const kbPath = path.join(__dirname, "_data", "knowledge_base.json");
    cachedKb = JSON.parse(fs.readFileSync(kbPath, "utf8"));
  }
  return cachedKb;
}

module.exports = function handler(req, res) {
  if (req.method !== "GET") {
    return res.status(405).json({ error: "Method not allowed" });
  }

  const ip = getClientIp(req);
  const rl = checkRateLimit(`book:${ip}`, 30, 60 * 1000);
  if (!rl.allowed) {
    return res.status(429).json({ error: "Too many requests" });
  }

  const token = (req.query && req.query.token) || req.headers["x-nutrilife-token"] || "";
  const secret = process.env.BOOK_TOKEN_SECRET || "";

  const check = verifyAccessToken(String(token), secret);
  if (!check.valid) {
    return res.status(403).json({
      unlocked: false,
      error: "Доступ к полной книге открывается после подтверждения оплаты в Telegram-боте NutriLife.",
      reason: check.reason,
    });
  }

  const kb = loadKb();
  return res.status(200).json({
    unlocked: true,
    uid: check.payload.uid,
    brand: kb.brand,
    days: kb.days,
    rules: kb.rules,
    insulin_guide: kb.insulin_guide,
    audio: kb.audio,
    closing_quote: kb.closing_quote,
  });
};
