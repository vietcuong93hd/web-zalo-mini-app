// Bật/tắt/xem chiến dịch tự chạy liên tục.
//   node scripts/autopilot.js on | off | status
//   node scripts/autopilot.js resume <account_id>   bật lại nick phụ đã tự dừng vì an toàn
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
} else if (cmd === "resume") {
  const id = Number(process.argv[3]);
  if (!id) { console.error("Cần mã nick: node scripts/autopilot.js resume <account_id>"); process.exit(1); }
  const db = new DatabaseSync(path.join(ROOT, "data", "app.db"));
  db.prepare("DELETE FROM autopilot_state WHERE key = ?").run(`acc${id}:stopped`);
  console.log(`Đã bật lại nick ${id} (tool nhận trong vòng 30 giây).`);
} else {
  const db = new DatabaseSync(path.join(ROOT, "data", "app.db"), { readOnly: true });
  const start = new Date(); start.setHours(0, 0, 0, 0);
  const hasAcc = db.prepare("PRAGMA table_info(autopilot_log)").all().some((c) => c.name === "account_id");
  const rows = db.prepare("SELECT status, COUNT(*) AS n FROM autopilot_log WHERE created_at >= ? GROUP BY status").all(start.getTime());
  const out = { enabled: cfg.enabled, daily_cap: cfg.daily_cap, hom_nay: Object.fromEntries(rows.map((r) => [r.status, r.n])) };
  if (hasAcc && cfg.extra_senders?.length) {
    out.nick_phu = cfg.extra_senders.map((x) => {
      const r = db.prepare("SELECT status, COUNT(*) AS n FROM autopilot_log WHERE created_at >= ? AND account_id = ? GROUP BY status").all(start.getTime(), x.account_id);
      const stopped = db.prepare("SELECT value FROM autopilot_state WHERE key = ?").get(`acc${x.account_id}:stopped`)?.value;
      return { account_id: x.account_id, ten: x.name, bat: x.send_on === true, loai_tin: x.types || [], hom_nay: Object.fromEntries(r.map((y) => [y.status, y.n])), da_dung: stopped || null };
    });
  }
  console.log(JSON.stringify(out, null, 2));
}
