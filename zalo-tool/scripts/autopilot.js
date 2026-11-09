// Bật/tắt/xem chiến dịch tự chạy liên tục.  node scripts/autopilot.js on | off | status
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";

const ROOT = path.resolve(import.meta.dirname, "..");
const FILE = path.join(ROOT, "data", "autopilot.json");
const cmd = process.argv[2] || "status";
if (!existsSync(FILE)) {
  console.error("Chưa có data/autopilot.json (cấu hình chiến dịch).");
  process.exit(1);
}
const cfg = JSON.parse(readFileSync(FILE, "utf8").replace(/^﻿/, ""));

if (cmd === "on" || cmd === "off") {
  cfg.enabled = cmd === "on";
  writeFileSync(FILE, JSON.stringify(cfg, null, 2), "utf8");
  console.log(cfg.enabled ? "Đã BẬT chiến dịch tự chạy (tool đang chạy sẽ nhận trong vòng 30 giây)." : "Đã TẮT chiến dịch tự chạy.");
} else {
  const db = new DatabaseSync(path.join(ROOT, "data", "app.db"), { readOnly: true });
  const start = new Date(); start.setHours(0, 0, 0, 0);
  const rows = db.prepare("SELECT status, COUNT(*) AS n FROM autopilot_log WHERE created_at >= ? GROUP BY status").all(start.getTime());
  console.log(JSON.stringify({ enabled: cfg.enabled, daily_cap: cfg.daily_cap, hom_nay: Object.fromEntries(rows.map((r) => [r.status, r.n])) }, null, 2));
}
