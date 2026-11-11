// Kiểm lộ trình làm ấm nick phụ và lời chào riêng, KHÔNG gửi tin (chạy trên bản sao dữ liệu tạm).
//   node --disable-warning=ExperimentalWarning scripts/test-autopilot-senders.js
import { copyFileSync, mkdtempSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const ROOT = path.resolve(import.meta.dirname, "..");
const tmp = mkdtempSync(path.join(tmpdir(), "ap-test-"));
copyFileSync(path.join(ROOT, "data", "autopilot.json"), path.join(tmp, "autopilot.json"));
if (existsSync(path.join(ROOT, "data", "secret.key"))) copyFileSync(path.join(ROOT, "data", "secret.key"), path.join(tmp, "secret.key"));
process.env.DATA_DIR = tmp;
process.env.DIRECT_ACCOUNT_ID = "1";
process.env.DIRECT_DAILY_LIMIT = "50";

const RealDate = Date;
let fake = null;
globalThis.Date = class extends RealDate {
  constructor(...a) { super(...(a.length ? a : [fake ?? RealDate.now()])); }
  static now() { return fake ?? RealDate.now(); }
};

const ap = await import("../src/autopilot.js");
const cfg = ap.loadConfig();
let errors = 0;
const check = (name, ok) => { console.log((ok ? "OK   " : "LỖI  ") + name); if (!ok) errors++; };
const capOn = (iso) => { fake = new RealDate(iso).getTime(); return ap.senders(cfg).find((s) => s.account_id === 3)?.cap; };

check("nick chính vẫn 50 tin", ap.senders(cfg)[0].cap === 50 && ap.senders(cfg)[0].primary);
check("17/11 (tuần 1): nick Hân 0 tin", capOn("2026-11-17T10:00:00") === 0);
check("18/11 (thứ Tư): 3 tin", capOn("2026-11-18T10:00:00") === 3);
check("22/11 (Chủ nhật): 0 tin", capOn("2026-11-22T10:00:00") === 0);
check("25/11: 5 tin", capOn("2026-11-25T10:00:00") === 5);
check("02/12: 8 tin", capOn("2026-12-02T10:00:00") === 8);
check("11/12: 10 tin", capOn("2026-12-11T10:00:00") === 10);
check("2027: vẫn trần 10", capOn("2027-03-03T10:00:00") === 10);
fake = null;
const han = ap.senders(cfg).find((s) => s.account_id === 3);
check("giờ gửi nick Hân 9h–17h, giãn 45–60 phút", han.start_hour === 9 && han.end_hour === 17 && han.gap_min_sec === 2700 && han.gap_max_sec === 3600);

// Lời chào: nick Hân dùng câu riêng, nick chính giữ câu cũ
const ind = Object.keys(cfg.mix).find((i) => (cfg.images?.[i] || []).length);
const img = { desc: "ảnh thử", file: "x" };
let hanOk = true, mainOk = true;
for (let i = 0; i < 40; i++) {
  const p = ap.previewFor(ind);
  if (!cfg.compose.greetings.some((g) => p.message.startsWith(g.replaceAll("{n}", "Tên Doanh Nghiệp")))) mainOk = false;
}
check("nick chính vẫn dùng lời chào đã duyệt", mainOk);
const s = ap.senders(cfg).find((x) => x.account_id === 3);
for (let i = 0; i < 40; i++) {
  const m = ap.composeForTest(cfg, ind, "Tên Doanh Nghiệp", img, s);
  if (!m.message.includes("em là Hân") && !m.message.includes("Em là Hân")) hanOk = false;
  if (!/Hân/.test(m.friend_note) || m.friend_note.length > 150) hanOk = false;
}
check("nick Hân luôn chào 'em là Hân', lời mời kết bạn ≤150 ký tự", hanOk);

const st = ap.status();
check("status có mục nick Hân", st.senders?.length === 1 && st.senders[0].account_id === 3);

console.log(`\n${errors} lỗi`);
process.exit(errors ? 1 : 0);
