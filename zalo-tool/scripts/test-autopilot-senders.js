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
// Cấu hình thật anh Cường có thể đã đổi: test dựng trạng thái gốc cố định (nick chính bộ cũ 50 tin;
// nick 3 loại 1 và nick 5 loại 2, cùng lộ trình chuẩn, đang tắt; chưa có nick 7), ghi vào bản sao tạm.
const live = ap.loadConfig();
const RAMP = [{ from: "2026-11-18", cap: 3 }, { from: "2026-11-25", cap: 5 }, { from: "2026-12-02", cap: 8 }, { from: "2026-12-11", cap: 10 }];
const STD = { send_on: false, ramp: RAMP, max_cap: 10, start_hour: 9, end_hour: 17, gap_min_sec: 2700, gap_max_sec: 3600, skip_weekdays: [0] };
const cfg = {
  ...live, daily_cap: 50, start_hour: 8.5, end_hour: 20.5, audience_extra: [],
  primary_sender: { ...live.primary_sender, send_on: true, types: ["legacy"] },
  extra_senders: [
    { account_id: 3, name: "Ngọc Hân", short_name: "Hân", types: ["zalominiapp"], ...STD },
    { account_id: 5, name: "Hoàng Chung", short_name: "Chung", types: ["cnv_miniapp"], ...STD },
  ],
};
ap.saveConfig(cfg);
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
const price = /\d[\d.,]*\s*(đ(?![a-zà-ỹ])|đồng|triệu|tr\b|k\b|nghìn)/i; // "3.000 doanh nghiệp", "320 đánh giá" không phải giá
// Khách mẫu: một nửa có số sao Google (được nhận cách A), một nửa không (chỉ cách B).
const ROWS = [{ sao: "4.8", danh_gia: "320" }, {}];
const sample = (s, key, n = 200) => {
  const def = cfg.content_types[key];
  const out = [];
  for (let i = 0; i < n; i++) {
    const inds = Object.keys(cfg.mix).filter((k) => k !== "Chưa rõ"); // "Chưa rõ" chỉ đi loại cnv_chua_ro, kiểm riêng
    const ind = inds[i % inds.length];
    const row = ROWS[i % 2];
    const tr = ap.pickTrack(def, row);
    const img = ap.imageFor(cfg, tr, ind);
    out.push({ ind, tr, row, img, ...ap.composeForTest(cfg, ind, NAME, img || { desc: "?" }, s, def, tr, row) });
  }
  return out;
};
const han = ap.senders(cfg).find((s) => s.account_id === 3);
const chung = ap.senders(cfg).find((s) => s.account_id === 5);
const main = ap.senders(cfg)[0];

let r = sample(han, "zalominiapp");
check("loại 1 (nick Hân): chào 'em là Hân, tư vấn viên… zalominiapp.com', có câu 'Em xin phép hỏi', ≤420 ký tự, không link, không giá, có ảnh",
  r.every((m) => /[eE]m là Hân, tư vấn viên Zalo OA bên zalominiapp\.com/.test(m.message) && m.message.includes("Em xin phép hỏi") && !/http/.test(m.message) && !price.test(m.message) && m.img
    && !m.message.includes("{") && m.message.length <= 420));
check("cách A chỉ gửi cho khách có số sao, có ghi số sao; khách không có số sao chỉ nhận cách B",
  r.every((m) => (m.tr.key === "a_danh_gia_google" ? !!m.row.sao && m.message.includes("4,8 sao với 320 đánh giá") : !m.message.includes("sao với"))));
check("khách có số sao: cả cách A và B đều được chọn", ["a_danh_gia_google", "b_tinh_huong"].every((k) => r.some((m) => m.row.sao && m.tr.key === k)));
check("loại 1: lời mời kết bạn có tên Hân, ≤150 ký tự", r.every((m) => m.friend_note.includes("Hân") && m.friend_note.length <= 150));
r = sample(main, "zalominiapp", 20);
r = sample(han, "cnv_chua_ro", 10);
check("loại Chưa rõ: hỏi đã có Zalo OA chưa, không link, có ảnh", r.every((m) => m.message.includes("đã có Zalo OA") && !/http/.test(m.message) && m.img));
check("cấu hình thật: Hân, Tiến, nick chính có loại Chưa rõ; nick chính bỏ bộ cũ", [3, 7].every((id) => live.extra_senders.find((s) => s.account_id === id).types.includes("cnv_chua_ro")) && live.primary_sender.types.includes("cnv_chua_ro") && !live.primary_sender.types.includes("legacy"));
check("loại 1 trên nick chính: xưng tên nick, không nói trợ lý", r.every((m) => !m.message.includes("trợ lý") && !m.message.includes("{ten}")));

for (const [s, who] of [[chung, "Chung"], [han, "Hân"]]) {
  r = sample(s, "cnv_miniapp");
  check(`loại 2 (nick ${who}): CNV CDP, không link/zalominiapp/anh Cường/giá, mở đầu đúng ngành, có ảnh`,
    r.every((m) => m.message.includes("CNV CDP") && m.message.includes(`em là ${who}`) && !/zalominiapp|http|Cường/.test(m.message + m.friend_note)
      && !price.test(m.message) && m.img && cfg.images[m.ind].some((i) => i.file === m.img.file)
      && m.message.includes(m.tr.openers[m.ind][0].split("{n}")[0].replace("{sao}", "4,8").replace("{danhgia}", "320"))));
  r = sample(s, "cnv_sukien");
  check(`loại 3 (nick ${who}): tin gian hàng sự kiện, case MobiFone, ảnh flow ghi giả định, không link/giá/zalominiapp`,
    r.every((m) => m.message.includes(`em là ${who} `) && m.message.includes("CNV CDP") && m.message.includes("QR Mini App") && m.message.includes("11.000 lượt chơi")
      && m.message.includes("giả định") && !/zalominiapp|http|Cường/i.test(m.message + m.friend_note)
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
// Tần suất theo nick
const f5 = { cap: 6, start_hour: 9.5, end_hour: 16, gap_min_sec: 3000, gap_max_sec: 4200 };
ap.setAccountSending(5, { freq: f5 });
let x5 = ap.loadConfig().extra_senders.find((x) => x.account_id === 5);
check("lưu tần suất nick Chung (trần 6, 9h30–16h, cách 50–70 phút)", x5.max_cap === 6 && x5.start_hour === 9.5 && x5.end_hour === 16 && x5.gap_min_sec === 3000 && x5.gap_max_sec === 4200);
at("2026-12-11T10:00:00");
check("lộ trình vẫn giới hạn: 11/12 lộ trình 10 nhưng trần nick 6 → 6", capOf(ap.loadConfig(), 5) === 6);
at("2026-11-18T10:00:00");
check("18/11: lộ trình 3 nhỏ hơn trần 6 → 3", capOf(ap.loadConfig(), 5) === 3);
fake = null;
const bad = (f) => { try { ap.setAccountSending(5, { freq: { ...f5, ...f } }); return false; } catch { return true; } };
check("chặn giãn tin dưới 90 giây, giờ ngược, trần > 50", bad({ gap_min_sec: 30 }) && bad({ start_hour: 17, end_hour: 9 }) && bad({ cap: 80 }));
const fp = { cap: 40, start_hour: 8, end_hour: 20, gap_min_sec: 240, gap_max_sec: 360, long_pause_every: 8, long_pause_min_sec: 300, long_pause_max_sec: 600 };
ap.setAccountSending(1, { freq: fp });
const c1 = ap.loadConfig();
check("lưu tần suất nick chính vào cấu hình chung", c1.daily_cap === 40 && c1.start_hour === 8 && c1.long_pause_every === 8 && ap.senders(c1)[0].cap === 40);

// Nick mới: bấm "Thiết lập tự gửi" tạo lộ trình làm ấm, để tắt và chưa có loại tin
const { db } = await import("../src/db.js");
db.prepare("INSERT INTO accounts (id, name, status, created_at, updated_at) VALUES (7, 'Nguyễn Tiến', 'online', ?, ?)").run(Date.now(), Date.now());
at("2026-11-12T10:00:00");
const s7 = ap.setupSender(7);
const x7 = ap.loadConfig().extra_senders.find((x) => x.account_id === 7);
check("thiết lập nick mới: tắt, chưa loại tin, xưng 'Tiến', lộ trình 19/11→3, 26/11→5, 03/12→8, 12/12→10",
  s7.send_on === false && s7.types.length === 0 && x7.short_name === "Tiến" && x7.ramp.map((r) => `${r.from}:${r.cap}`).join() === "2026-11-19:3,2026-11-26:5,2026-12-03:8,2026-12-12:10");
let dup = false;
try { ap.setupSender(7); } catch { dup = true; }
check("không thiết lập trùng", dup);
ap.setAccountSending(7, { types: ["cnv_miniapp"], send_on: true });
check("nick mới bật được nhưng tuần đầu 0 tin", capOf(ap.loadConfig(), 7) === 0);
at("2026-11-19T10:00:00");
check("nick mới từ 19/11: 3 tin", capOf(ap.loadConfig(), 7) === 3);
fake = null;

const st = ap.accountSettings();
check("tab Tài khoản thấy 4 nick (gồm nick mới) và đủ các loại tin chính", Object.keys(st.accounts).join() === "1,3,5,7" && st.types.map((t) => t.key).slice(0, 4).join() === "legacy,zalominiapp,cnv_miniapp,cnv_sukien");

// Nguồn khách thêm (Google Maps): đọc chung với danh sách CNV, thiếu file thì bỏ qua
const MAPS = path.join(tmp, "khach-maps.csv");
const { writeFileSync } = await import("node:fs");
writeFileSync(MAPS, "﻿ma,ten,nganh,tinh,diem,sdt,trang_thai,ghi_chu\nGM_1_nha-khoa-ha-noi,Nha khoa Thử,Nha khoa,Hà Nội,90,0912000111,chua_lien_he,x\n");
const base = ap.allCustomers({ ...live, audience_extra: [] }).length;
const withMaps = ap.allCustomers({ ...live, audience_extra: [MAPS, path.join(tmp, "khong-co.csv")] });
check("đọc thêm khách Maps, file thiếu thì bỏ qua", withMaps.length === base + 1 && withMaps.at(-1).ma === "GM_1_nha-khoa-ha-noi");

// Khách có cột loai_tin (danh sách chuỗi F&B): chỉ nick gửi được loại đó mới nhận
const FNB = path.join(tmp, "khach-maps-fnb.csv");
writeFileSync(FNB, "﻿ma,ten,nganh,tinh,diem,sdt,trang_thai,loai_tin,ghi_chu\nGM_1001_fnb-ha-noi,Lẩu Thử,F&B,Hà Nội,999,0912000222,chua_lien_he,cnv_miniapp,x\n");
const fcfg = { ...live, audience_extra: [FNB] };
check("khách F&B gắn cnv_miniapp không đến nick chỉ gửi zalominiapp", ap.pickCandidate(fcfg, ["zalominiapp"])?.r.ma !== "GM_1001_fnb-ha-noi");
check("khách F&B gắn cnv_miniapp đến nick có loại cnv_miniapp", ap.pickCandidate(fcfg, ["cnv_sukien", "cnv_miniapp"])?.r.ma === "GM_1001_fnb-ha-noi");

// Loại tin theo dịp (only_tagged + until): chỉ cho khách gắn đúng loại, hết hạn thì thôi gửi
const HP = path.join(tmp, "khach-hp.csv");
writeFileSync(HP, "﻿ma,ten,nganh,tinh,diem,sdt,trang_thai,loai_tin,ghi_chu\nGM_2001_fnb-hai-phong,Quán Thử HP,F&B,Hải Phòng,998,0912000333,chua_lien_he,dip_thu,x\n");
const dip = { ...live.content_types.cnv_miniapp, only_tagged: true, until: "2099-12-31" };
const hcfg = { ...live, audience_extra: [HP], content_types: { ...live.content_types, dip_thu: dip } };
check("khách gắn loại theo dịp đến nick có loại đó", ap.pickCandidate(hcfg, ["cnv_miniapp", "dip_thu"])?.r.ma === "GM_2001_fnb-hai-phong");
check("nick chỉ có loại theo dịp không lấy khách chung", (() => { const c = ap.pickCandidate(hcfg, ["dip_thu"]); return !c || c.r.loai_tin === "dip_thu"; })());
// Loại tin riêng ngành (industries): khách đúng ngành ưu tiên loại riêng, khách ngành khác không nhận
const nganh = { ...live.content_types.cnv_miniapp, industries: ["F&B"] };
const icfg = { ...live, audience_extra: [], content_types: { ...live.content_types, rieng_fnb: nganh }, mix: { "Bán lẻ": 1 } };
check("nick chỉ có loại riêng F&B không lấy khách Bán lẻ", !ap.pickCandidate(icfg, ["rieng_fnb"]));
check("nick có loại chung vẫn lấy khách Bán lẻ", !!ap.pickCandidate(icfg, ["rieng_fnb", "cnv_miniapp"]));
check("loại theo dịp hết hạn thì không dùng được", ap.usableTypes({ ...hcfg, content_types: { ...hcfg.content_types, dip_thu: { ...dip, until: "2000-01-01" } } }, { types: ["dip_thu"] }).length === 0);

console.log(`\n${errors} lỗi`);
process.exit(errors ? 1 : 0);
