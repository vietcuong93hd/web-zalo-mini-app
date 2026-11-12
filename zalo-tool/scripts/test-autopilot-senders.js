// Kiểm bật/tắt theo nick, loại tin, lộ trình làm ấm — KHÔNG gửi tin (chạy trên bản sao dữ liệu tạm).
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
const at = (iso) => (fake = new RealDate(iso).getTime());
const capOf = (c, id) => ap.senders(c).find((s) => s.account_id === id)?.cap;
const on = { ...cfg, extra_senders: cfg.extra_senders.map((x) => ({ ...x, send_on: true })) };

// Bật/tắt
at("2026-11-18T10:00:00");
check("nick Hân, Chung đang TẮT: 0 tin kể cả từ 18/11", capOf(cfg, 3) === 0 && capOf(cfg, 5) === 0);
check("nick chính vẫn 50 tin, bộ cũ", ap.senders(cfg)[0].cap === 50 && ap.senders(cfg)[0].types.join() === "legacy");
check("nick chính tắt thì 0 tin", capOf({ ...cfg, primary_sender: { ...cfg.primary_sender, send_on: false } }, 1) === 0);
check("bật nhưng không có loại tin: 0 tin", capOf({ ...on, extra_senders: on.extra_senders.map((x) => ({ ...x, types: [] })) }, 3) === 0);
check("loại tin chưa duyệt không dùng được", capOf({ ...on, content_types: { ...on.content_types, zalominiapp: { ...on.content_types.zalominiapp, approved: false } } }, 3) === 0);
check("nick phụ không dùng được bộ cũ", ap.usableTypes(cfg, { primary: false, types: ["legacy"] }).length === 0);

// Lộ trình làm ấm (khi đã bật) — cả 2 nick
for (const id of [3, 5]) {
  const ok = [["2026-11-17T10:00:00", 0], ["2026-11-18T10:00:00", 3], ["2026-11-22T10:00:00", 0], ["2026-11-25T10:00:00", 5], ["2026-12-02T10:00:00", 8], ["2026-12-11T10:00:00", 10], ["2027-03-03T10:00:00", 10]]
    .every(([d, n]) => (at(d), capOf(on, id) === n));
  check(`nick ${id}: 0 → 3 → (CN 0) → 5 → 8 → 10, trần 10`, ok);
}
fake = null;

// Nội dung từng loại tin
const NAME = "Tên Doanh Nghiệp";
const price = /\d[\d.,]*\s*(đ|đồng|triệu|tr\b|k\b|nghìn)/i; // "3.000 doanh nghiệp" không phải giá
const sample = (s, key, n = 200) => {
  const def = cfg.content_types[key];
  const out = [];
  for (let i = 0; i < n; i++) {
    const ind = Object.keys(cfg.mix)[i % Object.keys(cfg.mix).length];
    const tr = ap.pickTrack(def);
    const img = ap.imageFor(cfg, tr, ind);
    out.push({ ind, tr, img, ...ap.composeForTest(cfg, ind, NAME, img || { desc: "?" }, s, def, tr) });
  }
  return out;
};
const han = ap.senders(cfg).find((s) => s.account_id === 3);
const chung = ap.senders(cfg).find((s) => s.account_id === 5);
const main = ap.senders(cfg)[0];

let r = sample(han, "zalominiapp");
check("loại 1 (nick Hân): chào 'em là Hân', có link zalominiapp, không giá, đủ 3 mạch",
  r.every((m) => /[eE]m là Hân/.test(m.message) && /zalominiapp\.com\/(audit|#services)/.test(m.message) && !price.test(m.message) && m.img && !m.message.includes("{"))
  && [...new Set(r.map((m) => m.tr.key))].sort().join() === "audit,setup_oa,van_hanh");
check("loại 1: lời mời kết bạn có tên Hân, ≤150 ký tự", r.every((m) => m.friend_note.includes("Hân") && m.friend_note.length <= 150));
r = sample(main, "zalominiapp", 20);
check("loại 1 trên nick chính: xưng 'trợ lý của anh Cường'", r.every((m) => m.message.includes("trợ lý của anh Cường") && !m.message.includes("{ten}")));

for (const [s, who] of [[chung, "Chung"], [han, "Hân"]]) {
  r = sample(s, "cnv_miniapp");
  check(`loại 2 (nick ${who}): CNV CDP, không link/zalominiapp/anh Cường/giá, mở đầu đúng ngành, có ảnh`,
    r.every((m) => m.message.includes("CNV CDP") && m.message.includes(`em là ${who}`) && !/zalominiapp|http|Cường/.test(m.message + m.friend_note)
      && !price.test(m.message) && m.img && cfg.images[m.ind].some((i) => i.file === m.img.file)
      && m.message.includes(cfg.content_types.cnv_miniapp.tracks[0].openers[m.ind][0].replace("{n}", NAME))));
  r = sample(s, "cnv_sukien");
  check(`loại 3 (nick ${who}): game sự kiện, không link/giá/Mobifone/zalominiapp, ảnh vòng quay`,
    r.every((m) => m.message.includes("CNV CDP") && m.message.includes("quét QR") && !/zalominiapp|http|Mobifone|Cường/i.test(m.message + m.friend_note)
      && !price.test(m.message) && m.img && m.friend_note.length <= 150));
}
for (const def of Object.values(cfg.content_types))
  for (const tr of def.tracks) for (const im of tr.images || []) check(`ảnh ${im.file} có trong thư mục`, existsSync(path.join(cfg.images_dir, im.file)));

// Lưu bật/tắt + loại tin qua API của tab Tài khoản (trên bản sao)
let err = null;
try { ap.setAccountSending(5, { types: ["legacy"] }); } catch (e) { err = e.message; }
check("không cho nick phụ chọn bộ cũ", !!err);
err = null;
try { ap.setAccountSending(9, { send_on: true }); } catch (e) { err = e.message; }
check("nick chưa có lộ trình thì không bật được", /lộ trình/.test(err || ""));
const saved = ap.setAccountSending(5, { types: ["cnv_miniapp", "cnv_sukien"], send_on: true });
check("lưu được bật + 2 loại tin cho nick Chung", saved.send_on === true && saved.types.join() === "cnv_miniapp,cnv_sukien" && ap.loadConfig().extra_senders.find((x) => x.account_id === 5).send_on === true);
const st = ap.accountSettings();
check("tab Tài khoản thấy 3 nick và 4 lựa chọn loại tin", Object.keys(st.accounts).join() === "1,3,5" && st.types.map((t) => t.key).join() === "legacy,zalominiapp,cnv_miniapp,cnv_sukien");

console.log(`\n${errors} lỗi`);
process.exit(errors ? 1 : 0);
