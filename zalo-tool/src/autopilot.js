import { existsSync, readFileSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";
import { db, now, normalizePhone, DATA_DIR } from "./db.js";
import { startOfToday } from "./accounts.js";
import { sendOne, DIRECT_DAILY_LIMIT } from "./direct.js";
import { bus } from "./events.js";

// Chạy liên tục không cần phiên AI: mỗi ~30 giây xét xem đã đến lượt gửi 1 khách chưa.
// Anh Cường duyệt theo CHIẾN DỊCH: mẫu tin từng ngành, danh sách khách, trần/ngày, giãn tin (data/autopilot.json).
// Mỗi khách chỉ nhắn một lần; khách trả lời thì hiện ở tab Hộp thư để anh tự trả lời.

const CONFIG_FILE = path.join(DATA_DIR, "autopilot.json");
const TICK_MS = 30_000;
const OK_STATUSES = ["message", "friend_request+message"];

db.exec(`
CREATE TABLE IF NOT EXISTS autopilot_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  phone TEXT NOT NULL,
  ref TEXT,
  industry TEXT,
  status TEXT NOT NULL,
  error TEXT,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS autopilot_state (key TEXT PRIMARY KEY, value TEXT);
`);
// Nick đã gửi (null = các dòng trước khi có nhiều nick, đều là nick chính).
if (!db.prepare("PRAGMA table_info(autopilot_log)").all().some((c) => c.name === "account_id"))
  db.exec("ALTER TABLE autopilot_log ADD COLUMN account_id INTEGER");
// Loại tin đã gửi (legacy / zalominiapp / cnv_miniapp / cnv_sukien).
if (!db.prepare("PRAGMA table_info(autopilot_log)").all().some((c) => c.name === "content_type"))
  db.exec("ALTER TABLE autopilot_log ADD COLUMN content_type TEXT");
// Mạch nội dung đã gửi (để so sánh cách viết A và B theo số khách trả lời).
if (!db.prepare("PRAGMA table_info(autopilot_log)").all().some((c) => c.name === "track"))
  db.exec("ALTER TABLE autopilot_log ADD COLUMN track TEXT");

// Nick chính (DIRECT_ACCOUNT_ID). Nick phụ khai trong autopilot.json → extra_senders, có lộ trình làm ấm riêng.
const PRIMARY_ID = Number(process.env.DIRECT_ACCOUNT_ID || 0) || null;
const SENT_STATUSES = "('message','friend_request+message','friend_request')";

const getState = (k, d = null) => db.prepare("SELECT value FROM autopilot_state WHERE key = ?").get(k)?.value ?? d;
const setState = (k, v) => db.prepare("INSERT INTO autopilot_state (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value").run(k, String(v));

export function loadConfig() {
  if (!existsSync(CONFIG_FILE)) return null;
  try {
    const cfg = JSON.parse(readFileSync(CONFIG_FILE, "utf8").replace(/^﻿/, ""));
    // Đường dẫn tương đối (gói chuyển máy: "khach/...csv", "hinh-anh") tính từ thư mục data/ của tool.
    const abs = (p) => (p ? path.resolve(DATA_DIR, p) : p);
    if (cfg.audience_csv) cfg.audience_csv = abs(cfg.audience_csv);
    if (Array.isArray(cfg.audience_extra)) cfg.audience_extra = cfg.audience_extra.map(abs);
    if (cfg.images_dir) cfg.images_dir = abs(cfg.images_dir);
    return cfg;
  } catch {
    return null;
  }
}
export function saveConfig(cfg) {
  writeFileSync(CONFIG_FILE, JSON.stringify(cfg, null, 2), "utf8");
}

// ── Cảnh báo hiện ngay trên trang công cụ (không gửi Telegram nữa) ──
// Lưu tối đa 30 cảnh báo gần nhất; giao diện hiện dải cảnh báo cho các mục chưa bấm "Đã xem".
export function notify(text, level = "warn") {
  const list = alerts();
  list.unshift({ id: Date.now() + Math.floor(Math.random() * 1000), at: Date.now(), level, text: String(text), seen: false });
  setState("alerts", JSON.stringify(list.slice(0, 30)));
  console.log("[autopilot] cảnh báo:", String(text).split("\n")[0]);
}
export function alerts() {
  try { return JSON.parse(getState("alerts", "[]")) || []; } catch { return []; }
}
export function markAlertsSeen(id = null) {
  const list = alerts().map((x) => (id == null || x.id === Number(id) ? { ...x, seen: true } : x));
  setState("alerts", JSON.stringify(list));
  return { ok: true };
}

// ── Đọc danh sách khách (CSV) ──
function parseCsv(text) {
  const rows = [];
  let row = [], cell = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') q = false;
      else cell += c;
    } else if (c === '"') q = true;
    else if (c === ",") { row.push(cell); cell = ""; }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && text[i + 1] === "\n") i++;
      row.push(cell); cell = "";
      if (row.length > 1 || row[0] !== "") rows.push(row);
      row = [];
    } else cell += c;
  }
  if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
  const head = rows.shift().map((h) => h.replace(/^\uFEFF/, "").trim());
  return rows.map((r) => Object.fromEntries(head.map((h, i) => [h, (r[i] ?? "").trim()])));
}

const csvCache = new Map(); // file → { mtime, rows }
function loadCustomers(file) {
  if (!existsSync(file)) return [];
  const m = statSync(file).mtimeMs;
  if (csvCache.get(file)?.mtime !== m) csvCache.set(file, { mtime: m, rows: parseCsv(readFileSync(file, "utf8")) });
  return csvCache.get(file).rows;
}
// Danh sách khách: danh sách CNV (audience_csv) + các nguồn thêm (audience_extra, ví dụ khách lấy từ Google Maps).
// Mọi nick dùng chung, nên nick gửi nhiều (nick chính) tự nhận nhiều khách hơn.
export function allCustomers(cfg) {
  return [cfg.audience_csv, ...(cfg.audience_extra || [])].filter(Boolean).flatMap(loadCustomers);
}

export function cleanName(raw) {
  // Tên trong danh sách đôi khi dính ghi chú: "… HĐ về Email a@b.com", "… - 0965666123", hoặc cả địa chỉ sau dấu tab.
  let n = String(raw || "").normalize("NFC").split("\t")[0];
  n = n.replace(/\s*[-–,]?\s*(HĐ(?=\s|$)|Email\b|xuất hoá đơn|xuất hóa đơn).*$/i, "");
  n = n.replace(/\S+@\S+/g, "").replace(/\+?\d[\d .]{7,}\d/g, "");
  n = n.replace(/\s+/g, " ").replace(/[\s\-–,:]+$/, "").trim();
  n = n.replace(/^(CÔNG TY|CTY)\s+(TNHH|CỔ PHẦN|CP)(\s+(MỘT THÀNH VIÊN|MTV))?\s+/i, "").trim();
  if (n === n.toUpperCase()) n = n.split(" ").map((w) => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()).join(" ");
  return n;
}

const rnd = (arr) => arr[Math.floor(Math.random() * arr.length)];

// Ảnh minh hoạ bắt buộc: chọn ảnh theo ngành, ưu tiên ảnh lâu chưa dùng để các tin liên tiếp không trùng ảnh.
function pickImage(cfg, industry) {
  const pool = (cfg.images?.[industry] || []).filter((i) => existsSync(path.join(cfg.images_dir, i.file)));
  if (!pool.length) return null;
  pool.sort((a, b) => Number(getState(`img:${a.file}`, 0)) - Number(getState(`img:${b.file}`, 0)));
  const img = pool[0];
  return { ...img, path: path.join(cfg.images_dir, img.file) };
}

// Loại tin (content_types trong autopilot.json): mỗi loại có lời chào, lời mời kết bạn và các mạch nội dung riêng.
// "legacy" = bộ 50 mẫu cũ của nick chính (cfg.compose). Mỗi nick tick chọn loại trên tab Tài khoản; tick nhiều thì mỗi khách nhận ngẫu nhiên 1 loại.
export const LEGACY = "legacy";
const typeDef = (cfg, key) => (key === LEGACY ? null : cfg.content_types?.[key] || null);
// Loại dùng được cho nick: đã duyệt, còn tồn tại; bộ cũ chỉ cho nick chính.
// Loại có "until" (vd tin theo dịp Mega Fest) hết hạn sau ngày đó; loại "only_tagged" chỉ gửi cho khách có cột loai_tin trùng.
const usableTypes = (cfg, s) =>
  (s.types || []).filter((k) => {
    if (k === LEGACY) return s.primary;
    const d = typeDef(cfg, k);
    return d?.approved === true && !(d.until && ymd() > d.until);
  });

// Loại tin cho khách chưa gắn loai_tin: bỏ loại only_tagged; loại có "industries" (vd bộ kịch bản riêng F&B) chỉ dùng cho ngành đó
// và được ưu tiên hơn loại chung khi khách đúng ngành.
function typesForIndustry(cfg, allowed, industry) {
  const ok = allowed.filter((k) => {
    const d = typeDef(cfg, k);
    return !d?.only_tagged && (!d?.industries || d.industries.includes(industry));
  });
  const dedicated = ok.filter((k) => typeDef(cfg, k)?.industries?.includes(industry));
  return dedicated.length ? dedicated : ok;
}

// Chọn mạch nội dung theo trọng số. Mạch có "requires" (vd ["sao","danh_gia"]) chỉ dùng khi khách có đủ các cột đó.
function pickTrack(def, row = null) {
  const has = (f) => row && String(row[f] ?? "").trim() !== "";
  const tracks = (def?.tracks || []).filter((x) => (x.weight ?? 1) > 0 && (!x.requires?.length || x.requires.every(has)));
  if (!tracks.length) return null;
  let r = Math.random() * tracks.reduce((a, x) => a + (x.weight ?? 1), 0);
  for (const x of tracks) if ((r -= x.weight ?? 1) < 0) return x;
  return tracks[tracks.length - 1];
}

function pickTrackImage(cfg, track) {
  const pool = (track.images || []).filter((i) => existsSync(path.join(cfg.images_dir, i.file)));
  if (!pool.length) return null;
  pool.sort((a, b) => Number(getState(`img:${a.file}`, 0)) - Number(getState(`img:${b.file}`, 0)));
  return { ...pool[0], path: path.join(cfg.images_dir, pool[0].file) };
}

// Ảnh cho một mạch: ảnh riêng của mạch, hoặc ảnh theo ngành của khách (images_by_industry).
function imageFor(cfg, track, industry) {
  return track?.images_by_industry ? pickImage(cfg, industry) : track ? pickTrackImage(cfg, track) : pickImage(cfg, industry);
}

// Tên xưng trong tin: {ten}. Nick chính dùng câu chào riêng (greetings_self) nếu loại tin có.
const selfOr = (def, s, field) => (s?.primary && def[`${field}_self`]?.length ? def[`${field}_self`] : def[field]);

function compose(cfg, industry, name, img, sender = null, def = null, track = null, row = null) {
  const ten = sender?.short_name || "";
  // {sao}, {danhgia}: số sao và số đánh giá Google của khách lấy từ Google Maps (vd 4,8 và 320).
  const sao = String(row?.sao ?? "").replace(".", ","), danhgia = Number(row?.danh_gia || 0).toLocaleString("vi-VN");
  const fill = (s) => s.replaceAll("{n}", name).replaceAll("{desc}", img.desc).replaceAll("{ten}", ten).replaceAll("{sao}", sao).replaceAll("{danhgia}", danhgia);
  if (def && track) {
    // Tin theo loại: chào → mở đầu (theo ngành nếu có) → lời mời → giới thiệu ảnh → câu kết.
    const openers = Array.isArray(track.openers) ? track.openers : track.openers?.[industry] || [];
    return [selfOr(def, sender, "greetings"), openers, track.offer_lines, track.image_lines, track.closings?.length ? track.closings : def.closings]
      .filter((a) => a?.length).map((a) => fill(rnd(a))).join("\n\n");
  }
  // Bộ cũ của nick chính
  const c = cfg.compose;
  const parts = [fill(rnd(c.greetings)), fill(rnd(c.openers[industry])) + " " + fill(rnd(c.image_lines))];
  if (Math.random() < c.audit_prob) parts.push(rnd(c.audit_lines));
  if (c.service_lines?.length && Math.random() < (c.service_prob ?? 0)) parts.push(rnd(c.service_lines));
  parts.push(rnd(c.closings));
  return parts.join("\n\n");
}

function composeFriendNote(cfg, name, sender = null, def = null) {
  const notes = def ? selfOr(def, sender, "friend_notes") : cfg.compose.friend_notes;
  return rnd(notes).replaceAll("{n}", name.length > 40 ? "doanh nghiệp mình" : name).replaceAll("{ten}", sender?.short_name || "");
}

const todayLog = (where = "", ...args) =>
  db.prepare(`SELECT COUNT(*) AS n FROM autopilot_log WHERE created_at >= ? ${where}`).get(startOfToday(), ...args).n;
// Số tin của một nick hôm nay (nick chính gồm cả các dòng cũ chưa ghi nick).
const sentTodayBy = (s, extra = `AND status IN ${SENT_STATUSES}`) =>
  s.primary
    ? todayLog(`AND (account_id IS NULL OR account_id = ?) ${extra}`, PRIMARY_ID ?? -1)
    : todayLog(`AND account_id = ? ${extra}`, s.account_id);

const ymd = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

// Danh sách nick gửi: nick chính theo cấu hình chung, nick phụ theo lộ trình làm ấm (ramp: [{from:"YYYY-MM-DD", cap}]).
// Bật/tắt và loại tin của từng nick do anh Cường chọn trên tab Tài khoản (send_on, types). Nick chưa có loại tin nào thì không gửi.
export function senders(cfg) {
  const p = cfg.primary_sender || { send_on: true, types: [LEGACY] };
  const main = {
    primary: true, key: "", account_id: PRIMARY_ID, name: "nick chính", short_name: p.short_name || "",
    send_on: p.send_on !== false, types: p.types || [LEGACY],
    start_hour: cfg.start_hour, end_hour: cfg.end_hour, gap_min_sec: cfg.gap_min_sec, gap_max_sec: cfg.gap_max_sec,
    long_pause_every: cfg.long_pause_every, long_pause_min_sec: cfg.long_pause_min_sec, long_pause_max_sec: cfg.long_pause_max_sec,
  };
  main.cap = main.send_on && usableTypes(cfg, main).length ? Math.min(cfg.daily_cap, DIRECT_DAILY_LIMIT) : 0;
  const list = [main];
  for (const x of cfg.extra_senders || []) {
    if (!x.account_id) continue;
    const today = ymd();
    const step = [...(x.ramp || [])].sort((a, b) => a.from.localeCompare(b.from)).filter((r) => r.from <= today).pop();
    const offDay = (x.skip_weekdays || []).includes(new Date().getDay());
    const s = { ...x, primary: false, key: `acc${x.account_id}:`, types: x.types || [], long_pause_every: 1000, long_pause_min_sec: 0, long_pause_max_sec: 0 };
    s.ramp_cap = Math.min(step?.cap ?? 0, x.max_cap ?? 10, DIRECT_DAILY_LIMIT); // trần theo lộ trình làm ấm, chưa tính bật/tắt
    s.cap = x.send_on !== true || !usableTypes(cfg, s).length || offDay ? 0 : s.ramp_cap;
    list.push(s);
  }
  return list;
}

// allowed: loại tin nick này gửi được. Khách có cột loai_tin (vd danh sách chuỗi F&B chỉ nhận tin Mini App CNV) chỉ đến nick có loại đó.
function pickCandidate(cfg, allowed = null) {
  const rows = allCustomers(cfg);
  const mix = cfg.mix;
  const done = new Set([
    ...db.prepare("SELECT phone FROM direct_sends").all().map((r) => r.phone),
    ...db.prepare("SELECT phone FROM autopilot_log").all().map((r) => r.phone),
  ]);
  const doneToday = Object.fromEntries(
    db.prepare("SELECT industry, COUNT(*) AS n FROM autopilot_log WHERE created_at >= ? GROUP BY industry").all(startOfToday()).map((r) => [r.industry, r.n])
  );
  // Chọn ngành đang thiếu nhất so với tỉ lệ trong chiến dịch, rồi lấy khách điểm cao nhất của ngành đó.
  const order = Object.keys(mix).sort((a, b) => (doneToday[a] || 0) / mix[a] - (doneToday[b] || 0) / mix[b]);
  for (const industry of order) {
    let best = null;
    for (const r of rows) {
      if (r.nganh !== industry || r.trang_thai !== "chua_lien_he") continue;
      if (allowed && r.loai_tin && !allowed.includes(r.loai_tin)) continue;
      if (allowed && !r.loai_tin && !typesForIndustry(cfg, allowed, industry).length) continue; // nick không có loại tin nào hợp khách này
      const phone = normalizePhone(r.sdt);
      if (!phone || done.has(phone) || !/^84(3|5|7|8|9)\d{8}$/.test(phone)) continue; // chỉ số di động VN
      const score = Number(r.diem || 0);
      if (!best || score > best.score) best = { r, phone, score };
    }
    if (best) return { industry, ...best };
  }
  return null;
}

function nextGapMs(s, ok) {
  if (!ok) return (20 + Math.random() * 20) * 1000; // số không có Zalo/chặn: không cần giãn lâu
  let sec = s.gap_min_sec + Math.random() * (s.gap_max_sec - s.gap_min_sec);
  const sentToday = sentTodayBy(s);
  if (sentToday && sentToday % s.long_pause_every === 0) sec += s.long_pause_min_sec + Math.random() * (s.long_pause_max_sec - s.long_pause_min_sec);
  return sec * 1000;
}

const hourNow = () => {
  const d = new Date();
  return d.getHours() + d.getMinutes() / 60;
};

let busy = false;
async function tick() {
  if (busy) return; // một lượt gửi có thể lâu hơn 30 giây: không chạy chồng
  busy = true;
  try {
    const cfg = loadConfig();
    if (!cfg?.enabled) return;
    if (hourNow() >= cfg.summary_hour) await dailySummary(cfg);
    for (const s of senders(cfg)) await tickSender(cfg, s);
  } finally {
    busy = false;
  }
}

async function tickSender(cfg, s) {
  const st = (k, d) => getState(s.key + k, d);
  const set = (k, v) => setState(s.key + k, v);
  const t = now();
  const h = hourNow();
  if (h < s.start_hour || h >= s.end_hour) return;
  if (!s.primary && st("stopped")) return; // nick phụ đã dừng vì an toàn: chờ anh Cường bật lại
  if (t < Number(st("next_at", 0)) || t < Number(st("paused_until", 0))) return;
  if (sentTodayBy(s) >= s.cap) return;

  const allowed = usableTypes(cfg, s);
  const cand = pickCandidate(cfg, allowed);
  if (!cand) {
    if (getState("empty_notified") !== String(new Date().toDateString())) {
      setState("empty_notified", new Date().toDateString());
      notify("⚠️ Gửi tự động: đã hết khách phù hợp trong danh sách, cần nạp thêm danh sách khách.");
    }
    set("next_at", t + 3600_000);
    return;
  }

  const name = cleanName(cand.r.ten);
  // Mã khách: OD-… (danh sách Odoo CNV), GM-… (khách lấy từ Google Maps)
  const code = (cand.r.ma.startsWith("GM_") ? "GM-" : "OD-") + ((cand.r.ma.match(/_(\d+)_/) || cand.r.ma.match(/(\d+)/) || [])[1] || cand.r.ma);
  const ref = `${code} · ${name}`.slice(0, 90);
  const typeKey = cand.r.loai_tin && allowed.includes(cand.r.loai_tin) ? cand.r.loai_tin : rnd(typesForIndustry(cfg, allowed, cand.industry));
  const def = typeDef(cfg, typeKey);
  const track = def ? pickTrack(def, cand.r) : null;
  if (def && !track) { set("next_at", t + 15 * 60_000); return; }
  const img = imageFor(cfg, track, cand.industry);
  if (!img) {
    // Bắt buộc có ảnh: không có ảnh phù hợp thì không gửi.
    const what = track ? `loại tin ${def.label}, mạch ${track.key}` : `ngành ${cand.industry}`;
    if (getState("noimg_notified") !== new Date().toDateString()) {
      setState("noimg_notified", new Date().toDateString());
      notify(`⚠️ Gửi tự động: ${what} chưa có ảnh minh hoạ nên không gửi. Cần bổ sung ảnh.`);
    }
    set("next_at", t + 15 * 60_000);
    return;
  }
  const message = compose(cfg, cand.industry, name, img, s, def, track, cand.r);
  const friend_note = composeFriendNote(cfg, name, s, def);

  let res;
  try {
    res = await sendOne({ phone: cand.phone, message, friend_note, images: [img.path], ref, account_id: s.account_id ?? undefined });
  } catch (err) {
    const msg = String(err?.message || err);
    if (/Đã đủ/.test(msg)) { set("next_at", t + 3600_000); return; }
    if (/online|Ngoài khung giờ/.test(msg)) { set("next_at", t + 5 * 60_000); return; }
    res = { status: "error", error: msg };
  }

  const status = res.status;
  db.prepare("INSERT INTO autopilot_log (phone, ref, industry, status, error, created_at, account_id, content_type, track) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)").run(
    cand.phone, ref, cand.industry, status, res.error || null, now(), s.account_id ?? null, typeKey, track?.key ?? null
  );
  const sentLike = ["message", "friend_request+message", "friend_request"].includes(status);
  if (sentLike) setState(`img:${img.file}`, now());
  console.log(`[autopilot${s.primary ? "" : " " + s.name}] ${ref} → ${status}${res.error ? " (" + String(res.error).slice(0, 60) + ")" : ""}`);

  if (!s.primary) {
    // Nick mới: bị chặn 1 lần hoặc 2 lỗi trong ngày là dừng hẳn, chờ anh Cường xem.
    const errsToday = sentTodayBy(s, "AND status = 'error'");
    if (status === "blocked" || errsToday >= 2) {
      set("stopped", new Date().toLocaleString("vi-VN"));
      notify(`⛔ Gửi tự động dừng hẳn nick ${s.name}: ${status === "blocked" ? "bị Zalo chặn" : "2 lỗi gửi trong ngày"} (${String(res.error || "").slice(0, 120)}). Xem lại nick rồi bấm "Cho chạy lại" trên thẻ nick ở tab Tài khoản.`);
      return;
    }
  } else if (status === "error") {
    const errs = Number(st("consecutive_errors", 0)) + 1;
    set("consecutive_errors", errs);
    if (errs >= 3) {
      set("paused_until", now() + 3600_000);
      set("consecutive_errors", 0);
      notify(`⚠️ Gửi tự động tạm dừng 1 giờ: 3 lần gửi lỗi liên tiếp (${String(res.error || "").slice(0, 120)}).`);
    }
  } else {
    set("consecutive_errors", 0);
  }
  set("next_at", now() + nextGapMs(s, sentLike));
}

async function dailySummary(cfg) {
  const day = new Date().toDateString();
  if (getState("summary_sent") === day || hourNow() < cfg.summary_hour) return;
  setState("summary_sent", day);
  const c = (st) => todayLog("AND status = ?", st);
  const replies = db.prepare("SELECT COUNT(DISTINCT user_id) AS n FROM message_logs WHERE direction = 'in' AND created_at >= ?").get(startOfToday()).n;
  const extra = senders(cfg).filter((s) => !s.primary)
    .map((s) => `\nNick ${s.name}: ${sentTodayBy(s)}/${s.cap} tin${getState(s.key + "stopped") ? " — ĐÃ DỪNG, cần anh xem" : ""}`).join("");
  notify(
    `📊 Gửi tự động hôm nay\nĐã gửi tin tới nơi: ${c("message") + c("friend_request+message")}\n` +
      `Chỉ gửi được lời mời kết bạn (tin chưa tới): ${c("friend_request")}\nKhông dùng Zalo / chặn / từ chối: ${c("no_zalo") + c("blocked") + c("opted_out")}\n` +
      `Lỗi kỹ thuật: ${c("error")}\nKhách trả lời trong ngày: ${replies}` + extra
  );
}

export function status() {
  const cfg = loadConfig();
  const list = cfg ? senders(cfg) : [];
  const main = list[0];
  return {
    enabled: !!cfg?.enabled,
    sent_today: main ? sentTodayBy(main) : 0,
    cap: main ? main.cap : null,
    next_at: Number(getState("next_at", 0)) || null,
    paused_until: Number(getState("paused_until", 0)) || null,
    senders: list.filter((s) => !s.primary).map((s) => ({
      account_id: s.account_id, name: s.name, sent_today: sentTodayBy(s), cap: s.cap,
      hours: `${s.start_hour}h–${s.end_hour}h`, stopped: getState(s.key + "stopped") || null,
      next_at: Number(getState(s.key + "next_at", 0)) || null,
    })),
  };
}

export function startAutopilot() {
  setInterval(() => tick().catch((e) => console.error("[autopilot] lỗi:", e?.message || e)), TICK_MS);
  console.log("[autopilot] sẵn sàng (bật/tắt: node scripts/autopilot.js on|off|status)");
}

// Xem trước khách và tin kế tiếp, không gửi gì (dùng để kiểm tra).
export function preview(industry = null) {
  const cfg = loadConfig();
  const cand = industry ? { industry, r: { ten: "Tên Doanh Nghiệp" } } : pickCandidate(cfg);
  if (!cand) return null;
  const name = industry ? "Tên Doanh Nghiệp" : cleanName(cand.r.ten);
  const img = pickImage(cfg, cand.industry);
  if (!img) return { industry: cand.industry, error: "chưa có ảnh" };
  return { industry: cand.industry, image: img.file, friend_note: composeFriendNote(cfg, name), message: compose(cfg, cand.industry, name, img) };
}

// Ghép tin cho một nick cụ thể (dùng trong scripts/test-autopilot-senders.js), không gửi gì.
export function composeForTest(cfg, industry, name, img, sender, def = null, track = null, row = null) {
  return { message: compose(cfg, industry, name, img, sender, def, track, row), friend_note: composeFriendNote(cfg, name, sender, def) };
}
export { pickTrack, usableTypes, imageFor, pickCandidate };

// ── Tab Tài khoản: bật/tắt và chọn loại tin cho từng nick ──
const hhmm = (h) => `${Math.floor(h)}h${h % 1 ? String(Math.round((h % 1) * 60)).padStart(2, "0") : ""}`; // 8.5 → 8h30
export function accountSettings() {
  const cfg = loadConfig();
  if (!cfg) return { types: [], accounts: {} };
  const types = [
    { key: LEGACY, label: "Bộ cũ đã duyệt (50 mẫu)", primary_only: true },
    ...Object.entries(cfg.content_types || {}).filter(([, d]) => d.approved === true).map(([key, d]) => ({ key, label: d.label })),
  ];
  const accounts = {};
  for (const s of senders(cfg)) {
    if (!s.account_id) continue;
    accounts[s.account_id] = {
      primary: s.primary, send_on: s.primary ? s.send_on : s.send_on === true, types: s.types, cap: s.cap,
      ramp_cap: s.primary ? s.cap : s.ramp_cap, sent_today: sentTodayBy(s), hours: `${hhmm(s.start_hour)}–${hhmm(s.end_hour)}`,
      stopped: s.primary ? null : getState(s.key + "stopped"), note: s.primary ? null : s.note || null,
      // Tần suất gửi của nick (chỉnh trên thẻ tài khoản). Nick phụ: trần tối đa, lộ trình làm ấm vẫn giới hạn bên dưới.
      freq: {
        cap: s.primary ? cfg.daily_cap : s.max_cap ?? 10, start_hour: s.start_hour, end_hour: s.end_hour,
        gap_min_sec: s.gap_min_sec, gap_max_sec: s.gap_max_sec,
        ...(s.primary ? { long_pause_every: s.long_pause_every, long_pause_min_sec: s.long_pause_min_sec, long_pause_max_sec: s.long_pause_max_sec } : {}),
      },
    };
  }
  return { autopilot_on: !!cfg.enabled, types, accounts };
}

// Kiểm và ghi tần suất gửi: nick chính ghi vào cấu hình chung, nick phụ ghi vào mục của nick.
function applyFreq(cfg, x, isPrimary, f) {
  const t = isPrimary ? cfg : x;
  const cap = Math.round(num(f.cap, "Số tin tối đa mỗi ngày", 1, 50));
  if (isPrimary) t.daily_cap = cap;
  else t.max_cap = cap;
  const sh = num(f.start_hour, "Giờ bắt đầu", 0, 23.99);
  const eh = num(f.end_hour, "Giờ kết thúc", 0.5, 24);
  if (eh <= sh) throw new Error("Giờ kết thúc phải sau giờ bắt đầu");
  const gmin = Math.round(num(f.gap_min_sec, "Giãn tin tối thiểu", 90, 14400)); // sàn an toàn 90 giây
  const gmax = Math.round(num(f.gap_max_sec, "Giãn tin tối đa", 90, 14400));
  if (gmax < gmin) throw new Error("Giãn tin tối đa phải lớn hơn hoặc bằng tối thiểu");
  Object.assign(t, { start_hour: sh, end_hour: eh, gap_min_sec: gmin, gap_max_sec: gmax });
  if (isPrimary) {
    const every = Math.round(num(f.long_pause_every, "Nghỉ dài sau mỗi N tin", 1, 50));
    const lmin = Math.round(num(f.long_pause_min_sec, "Nghỉ dài tối thiểu", 0, 7200));
    const lmax = Math.round(num(f.long_pause_max_sec, "Nghỉ dài tối đa", 0, 7200));
    if (lmax < lmin) throw new Error("Nghỉ dài tối đa phải lớn hơn hoặc bằng tối thiểu");
    Object.assign(t, { long_pause_every: every, long_pause_min_sec: lmin, long_pause_max_sec: lmax });
  }
}

export function setAccountSending(accountId, { send_on, types, freq }) {
  const cfg = loadConfig();
  if (!cfg) throw new Error("Chưa có cấu hình chiến dịch");
  const id = Number(accountId);
  const isPrimary = id === PRIMARY_ID;
  const x = isPrimary ? (cfg.primary_sender ||= { send_on: true, types: [LEGACY] }) : (cfg.extra_senders || []).find((e) => e.account_id === id);
  if (!x) throw new Error("Nick này chưa có lộ trình làm ấm nên chưa gửi tự động được. Nhờ Claude thiết lập trước.");
  if (types !== undefined) {
    if (!Array.isArray(types)) throw new Error("Loại tin không hợp lệ");
    const ok = types.filter((k) => (k === LEGACY ? isPrimary : cfg.content_types?.[k]?.approved === true));
    if (ok.length !== types.length) throw new Error("Có loại tin chưa được duyệt hoặc không dùng cho nick này");
    x.types = [...new Set(ok)];
  }
  if (send_on !== undefined) {
    if (send_on && !(x.types || []).length) throw new Error("Chọn ít nhất 1 loại tin trước khi bật");
    x.send_on = !!send_on;
  }
  if (freq !== undefined) applyFreq(cfg, x, isPrimary, freq || {});
  saveConfig(cfg);
  return accountSettings().accounts[id];
}

// Nick mới kết nối: tạo lộ trình làm ấm mặc định giống nick Hân (tuần đầu không gửi, rồi 3 → 5 → 8 → tối đa 10 tin/ngày,
// 9h–17h, cách 45–60 phút, nghỉ Chủ nhật). Để TẮT, chưa chọn loại tin: anh tự tick loại tin rồi bật.
export function setupSender(accountId) {
  const cfg = loadConfig();
  if (!cfg) throw new Error("Chưa có cấu hình chiến dịch");
  const id = Number(accountId);
  if (id === PRIMARY_ID || (cfg.extra_senders || []).some((x) => x.account_id === id)) throw new Error("Nick này đã có lộ trình");
  const acc = db.prepare("SELECT name FROM accounts WHERE id = ?").get(id);
  if (!acc) throw new Error("Không tìm thấy tài khoản");
  const day = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return ymd(d); };
  const name = String(acc.name || `Nick ${id}`).trim();
  (cfg.extra_senders ||= []).push({
    account_id: id, name, short_name: name.split(/\s+/).pop(), send_on: false, types: [],
    note: `Nick mới, thiết lập trên tool ngày ${day(0)}: đến ${day(6)} không gửi; ${day(7)} 3 tin/ngày; ${day(14)} 5; ${day(21)} 8; từ ${day(30)} tối đa 10. Bị chặn hoặc 2 lỗi/ngày là dừng hẳn.`,
    ramp: [{ from: day(7), cap: 3 }, { from: day(14), cap: 5 }, { from: day(21), cap: 8 }, { from: day(30), cap: 10 }],
    max_cap: 10, start_hour: 9, end_hour: 17, gap_min_sec: 2700, gap_max_sec: 3600, skip_weekdays: [0],
  });
  saveConfig(cfg);
  return accountSettings().accounts[id];
}

// Nick phụ đã tự dừng vì an toàn (bị chặn / 2 lỗi): anh Cường xem xong thì cho chạy lại.
export function resumeSender(accountId) {
  db.prepare("DELETE FROM autopilot_state WHERE key = ?").run(`acc${Number(accountId)}:stopped`);
  return { ok: true };
}

// ── Dữ liệu cho tab "Kịch bản gửi tin" của tool ──
export function overview() {
  const cfg = loadConfig();
  if (!cfg) return null;
  const images = Object.fromEntries(
    Object.entries(cfg.images || {}).map(([ind, list]) => [ind, list.map((i) => ({ file: i.file, desc: i.desc, ok: existsSync(path.join(cfg.images_dir, i.file)) }))])
  );
  return {
    status: status(),
    start_hour: cfg.start_hour, end_hour: cfg.end_hour, daily_cap: cfg.daily_cap,
    gap_min_sec: cfg.gap_min_sec, gap_max_sec: cfg.gap_max_sec,
    long_pause_every: cfg.long_pause_every, long_pause_min_sec: cfg.long_pause_min_sec, long_pause_max_sec: cfg.long_pause_max_sec,
    audit_prob: cfg.compose.audit_prob, service_prob: cfg.compose.service_prob ?? 0, approved_note: cfg.approved_note,
    mix: cfg.mix, images, compose: cfg.compose,
  };
}

export function previewFor(industry, file) {
  const cfg = loadConfig();
  const pool = (cfg?.images?.[industry] || []).filter((i) => existsSync(path.join(cfg.images_dir, i.file)));
  if (!pool.length) throw new Error("Ngành này chưa có ảnh");
  const img = (file && pool.find((i) => i.file === file)) || rnd(pool);
  const name = "Tên Doanh Nghiệp";
  return { industry, image: img.file, desc: img.desc, friend_note: composeFriendNote(cfg, name), message: compose(cfg, industry, name, img) };
}

// Chỉ phục vụ ảnh nằm trong danh sách của chiến dịch.
export function imagePath(file) {
  const cfg = loadConfig();
  if (!cfg) return null;
  const ok = Object.values(cfg.images || {}).some((list) => list.some((i) => i.file === file));
  const p = ok ? path.join(cfg.images_dir, file) : null;
  return p && existsSync(p) ? p : null;
}

export function setEnabled(enabled) {
  const cfg = loadConfig();
  if (!cfg) throw new Error("Chưa có cấu hình chiến dịch");
  cfg.enabled = !!enabled;
  saveConfig(cfg);
  return { enabled: cfg.enabled };
}

// ── Anh Cường chỉnh sửa kịch bản ngay trên tool ──
const cleanList = (arr, label, max = 700) => {
  if (!Array.isArray(arr)) throw new Error(`${label}: dữ liệu không hợp lệ`);
  const out = arr.map((s) => String(s ?? "").trim()).filter(Boolean);
  if (!out.length) throw new Error(`${label}: cần ít nhất 1 câu`);
  if (out.some((s) => s.length > max)) throw new Error(`${label}: mỗi câu tối đa ${max} ký tự`);
  return out;
};
const num = (v, label, min, max) => {
  const n = Number(v);
  if (!Number.isFinite(n) || n < min || n > max) throw new Error(`${label}: nhập số từ ${min} đến ${max}`);
  return n;
};

export function saveEditable(p) {
  const cfg = loadConfig();
  if (!cfg) throw new Error("Chưa có cấu hình chiến dịch");
  const c = p.compose || {};
  const next = { ...cfg, compose: { ...cfg.compose, openers: { ...cfg.compose.openers } } };

  next.compose.greetings = cleanList(c.greetings, "Lời chào");
  next.compose.image_lines = cleanList(c.image_lines, "Câu giới thiệu ảnh");
  next.compose.audit_lines = cleanList(c.audit_lines, "Dòng mời kiểm tra OA");
  next.compose.closings = cleanList(c.closings, "Câu kết");
  next.compose.friend_notes = cleanList(c.friend_notes, "Ghi chú kết bạn", 130); // Zalo giới hạn lời mời ~150 ký tự
  for (const industry of Object.keys(cfg.mix)) next.compose.openers[industry] = cleanList(c.openers?.[industry], `Câu mở đầu ${industry}`);
  next.compose.audit_prob = num(p.audit_prob, "Tỉ lệ chèn link kiểm tra OA", 0, 1);
  next.compose.service_lines = Array.isArray(c.service_lines) && c.service_lines.some((s) => String(s).trim()) ? cleanList(c.service_lines, "Dòng giới thiệu gói vận hành") : [];
  next.compose.service_prob = num(p.service_prob ?? 0, "Tỉ lệ chèn dòng giới thiệu gói vận hành", 0, 1);

  next.mix = {};
  for (const industry of Object.keys(cfg.mix)) next.mix[industry] = Math.round(num(p.mix?.[industry], `Số tin ngành ${industry}`, 0, 50));
  if (!Object.values(next.mix).some((v) => v > 0)) throw new Error("Cần ít nhất một ngành có số tin lớn hơn 0");

  next.images = {};
  for (const industry of Object.keys(cfg.images)) {
    const old = new Map(cfg.images[industry].map((i) => [i.file, i]));
    const list = (p.images?.[industry] || [])
      .filter((i) => old.has(i.file))
      .map((i) => ({ file: i.file, desc: String(i.desc || old.get(i.file).desc).trim().slice(0, 120) }));
    if (next.mix[industry] > 0 && !list.length) throw new Error(`Ngành ${industry} cần ít nhất 1 ảnh (mọi tin bắt buộc có ảnh)`);
    next.images[industry] = list;
  }
  next.approved_note = `Anh Cường tự chỉnh sửa trên tool lúc ${new Date().toLocaleString("vi-VN")}. Nội dung hiện tại là bản anh đã duyệt.`;
  saveConfig(next);
  return { ok: true };
}

export function addImage({ industry, desc, name, data }) {
  const cfg = loadConfig();
  if (!cfg?.images?.[industry]) throw new Error("Ngành không hợp lệ");
  const m = String(name || "").toLowerCase().match(/\.(jpe?g|png)$/);
  if (!m) throw new Error("Chỉ nhận ảnh .jpg hoặc .png");
  const buf = Buffer.from(String(data || "").replace(/^data:[^,]*,/, ""), "base64");
  if (!buf.length || buf.length > 6 * 1024 * 1024) throw new Error("Ảnh trống hoặc lớn hơn 6MB");
  const isJpg = buf[0] === 0xff && buf[1] === 0xd8;
  const isPng = buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47;
  if (!isJpg && !isPng) throw new Error("File không phải ảnh jpg/png hợp lệ");
  const label = String(desc || "").trim().slice(0, 120);
  if (!label) throw new Error("Nhập mô tả ngắn cho ảnh (ví dụ: đặt bàn trực tiếp trên Zalo)");
  const file = `up-${Date.now()}.${isPng ? "png" : "jpg"}`;
  writeFileSync(path.join(cfg.images_dir, file), buf);
  cfg.images[industry].push({ file, desc: label });
  saveConfig(cfg);
  return { ok: true, file, desc: label };
}
