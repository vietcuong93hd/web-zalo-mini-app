import { existsSync, readFileSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";
import { db, now, normalizePhone, DATA_DIR } from "./db.js";
import { startOfToday } from "./accounts.js";
import { sendOne, DIRECT_DAILY_LIMIT } from "./direct.js";
import { bus } from "./events.js";

// Chạy liên tục không cần phiên AI: mỗi ~30 giây xét xem đã đến lượt gửi 1 khách chưa.
// Anh Cường duyệt theo CHIẾN DỊCH: mẫu tin từng ngành, danh sách khách, trần/ngày, giãn tin (data/autopilot.json).
// Mỗi khách chỉ nhắn một lần; khách trả lời thì báo về Telegram để anh tự trả lời.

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

const getState = (k, d = null) => db.prepare("SELECT value FROM autopilot_state WHERE key = ?").get(k)?.value ?? d;
const setState = (k, v) => db.prepare("INSERT INTO autopilot_state (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value").run(k, String(v));

export function loadConfig() {
  if (!existsSync(CONFIG_FILE)) return null;
  try {
    return JSON.parse(readFileSync(CONFIG_FILE, "utf8").replace(/^﻿/, ""));
  } catch {
    return null;
  }
}
export function saveConfig(cfg) {
  writeFileSync(CONFIG_FILE, JSON.stringify(cfg, null, 2), "utf8");
}

// ── Báo về Telegram qua web (cần AGENT_API_BASE và AGENT_TOKEN trong .env) ──
export async function notify(text) {
  const base = (process.env.AGENT_API_BASE || "").replace(/\/$/, "");
  const token = process.env.AGENT_TOKEN || "";
  if (!base || !token) return;
  try {
    await fetch(`${base}/api/agent/notify`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Agent-Token": token },
      body: JSON.stringify({ text }),
      signal: AbortSignal.timeout(10_000),
    });
  } catch (e) {
    console.error("[autopilot] báo Telegram lỗi:", e?.message || e);
  }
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

let csvCache = { file: null, mtime: 0, rows: [] };
function loadCustomers(file) {
  const m = statSync(file).mtimeMs;
  if (csvCache.file !== file || csvCache.mtime !== m) csvCache = { file, mtime: m, rows: parseCsv(readFileSync(file, "utf8")) };
  return csvCache.rows;
}

export function cleanName(raw) {
  let n = String(raw || "").normalize("NFC").replace(/\s+/g, " ").trim();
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

function compose(cfg, industry, name, img) {
  const c = cfg.compose;
  const fill = (s) => s.replaceAll("{n}", name).replaceAll("{desc}", img.desc);
  const parts = [fill(rnd(c.greetings)), fill(rnd(c.openers[industry])) + " " + fill(rnd(c.image_lines))];
  if (Math.random() < c.audit_prob) parts.push(rnd(c.audit_lines));
  parts.push(rnd(c.closings));
  return parts.join("\n\n");
}

function composeFriendNote(cfg, name) {
  return rnd(cfg.compose.friend_notes).replaceAll("{n}", name.length > 40 ? "doanh nghiệp mình" : name);
}

const todayLog = (where = "", ...args) =>
  db.prepare(`SELECT COUNT(*) AS n FROM autopilot_log WHERE created_at >= ? ${where}`).get(startOfToday(), ...args).n;

function pickCandidate(cfg) {
  const rows = loadCustomers(cfg.audience_csv);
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
      const phone = normalizePhone(r.sdt);
      if (!phone || done.has(phone) || !/^84(3|5|7|8|9)\d{8}$/.test(phone)) continue; // chỉ số di động VN
      const score = Number(r.diem || 0);
      if (!best || score > best.score) best = { r, phone, score };
    }
    if (best) return { industry, ...best };
  }
  return null;
}

function nextGapMs(cfg, ok) {
  if (!ok) return (20 + Math.random() * 20) * 1000; // số không có Zalo/chặn: không cần giãn lâu
  let s = cfg.gap_min_sec + Math.random() * (cfg.gap_max_sec - cfg.gap_min_sec);
  const sentToday = todayLog("AND status IN ('message','friend_request+message','friend_request')");
  if (sentToday && sentToday % cfg.long_pause_every === 0) s += cfg.long_pause_min_sec + Math.random() * (cfg.long_pause_max_sec - cfg.long_pause_min_sec);
  return s * 1000;
}

const hourNow = () => {
  const d = new Date();
  return d.getHours() + d.getMinutes() / 60;
};

async function tick() {
  const cfg = loadConfig();
  if (!cfg?.enabled) return;
  const t = now();
  const h = hourNow();
  if (h < cfg.start_hour || h >= cfg.end_hour) {
    if (h >= cfg.summary_hour) await dailySummary(cfg);
    return;
  }
  if (t < Number(getState("next_at", 0)) || t < Number(getState("paused_until", 0))) return;

  const cap = Math.min(cfg.daily_cap, DIRECT_DAILY_LIMIT);
  if (todayLog("AND status IN ('message','friend_request+message','friend_request')") >= cap) {
    await dailySummary(cfg);
    return;
  }

  const cand = pickCandidate(cfg);
  if (!cand) {
    if (getState("empty_notified") !== String(new Date().toDateString())) {
      setState("empty_notified", new Date().toDateString());
      await notify("⚠️ Autopilot: hết khách phù hợp trong danh sách, cần bổ sung danh sách.");
    }
    setState("next_at", t + 3600_000);
    return;
  }

  const name = cleanName(cand.r.ten);
  const code = "OD-" + ((cand.r.ma.match(/_(\d+)_/) || cand.r.ma.match(/(\d+)/) || [])[1] || cand.r.ma);
  const ref = `${code} · ${name}`.slice(0, 90);
  const img = pickImage(cfg, cand.industry);
  if (!img) {
    // Bắt buộc có ảnh: không có ảnh phù hợp thì không gửi.
    if (getState("noimg_notified") !== new Date().toDateString()) {
      setState("noimg_notified", new Date().toDateString());
      await notify(`⚠️ Autopilot: ngành ${cand.industry} chưa có ảnh minh hoạ nên không gửi. Cần bổ sung ảnh.`);
    }
    setState("next_at", t + 15 * 60_000);
    return;
  }
  const message = compose(cfg, cand.industry, name, img);
  const friend_note = composeFriendNote(cfg, name);

  let res;
  try {
    res = await sendOne({ phone: cand.phone, message, friend_note, images: [img.path], ref });
  } catch (err) {
    const msg = String(err?.message || err);
    if (/Đã đủ/.test(msg)) { await dailySummary(cfg); return; }
    if (/online|Ngoài khung giờ/.test(msg)) { setState("next_at", t + 5 * 60_000); return; }
    res = { status: "error", error: msg };
  }

  const st = res.status;
  db.prepare("INSERT INTO autopilot_log (phone, ref, industry, status, error, created_at) VALUES (?, ?, ?, ?, ?, ?)").run(
    cand.phone, ref, cand.industry, st, res.error || null, now()
  );
  if (["message", "friend_request+message", "friend_request"].includes(st)) setState(`img:${img.file}`, now());
  console.log(`[autopilot] ${ref} → ${st}${res.error ? " (" + String(res.error).slice(0, 60) + ")" : ""}`);

  if (st === "error") {
    const errs = Number(getState("consecutive_errors", 0)) + 1;
    setState("consecutive_errors", errs);
    if (errs >= 3) {
      setState("paused_until", now() + 3600_000);
      setState("consecutive_errors", 0);
      await notify(`⚠️ Autopilot tạm dừng 1 giờ: 3 lần gửi lỗi liên tiếp (${String(res.error || "").slice(0, 120)}).`);
    }
  } else {
    setState("consecutive_errors", 0);
  }
  const sentLike = ["message", "friend_request+message", "friend_request"].includes(st);
  setState("next_at", now() + nextGapMs(cfg, sentLike));
}

async function dailySummary(cfg) {
  const day = new Date().toDateString();
  if (getState("summary_sent") === day || hourNow() < cfg.summary_hour) return;
  setState("summary_sent", day);
  const c = (st) => todayLog("AND status = ?", st);
  const replies = db.prepare("SELECT COUNT(DISTINCT user_id) AS n FROM message_logs WHERE direction = 'in' AND created_at >= ?").get(startOfToday()).n;
  await notify(
    `📊 Autopilot hôm nay\nĐã gửi tin tới nơi: ${c("message") + c("friend_request+message")}\n` +
      `Chỉ gửi được lời mời kết bạn (tin chưa tới): ${c("friend_request")}\nKhông dùng Zalo / chặn / từ chối: ${c("no_zalo") + c("blocked") + c("opted_out")}\n` +
      `Lỗi kỹ thuật: ${c("error")}\nKhách trả lời trong ngày: ${replies}`
  );
}

export function status() {
  const cfg = loadConfig();
  const sent = todayLog("AND status IN ('message','friend_request+message','friend_request')");
  return {
    enabled: !!cfg?.enabled,
    sent_today: sent,
    cap: cfg ? Math.min(cfg.daily_cap, DIRECT_DAILY_LIMIT) : null,
    next_at: Number(getState("next_at", 0)) || null,
    paused_until: Number(getState("paused_until", 0)) || null,
  };
}

export function startAutopilot() {
  // Khách trả lời: báo ngay về Telegram để anh tự trả lời (không có tin tự động nào gửi tiếp).
  bus.on("reply", ({ accountId, userId, name, text }) => {
    const ref = db.prepare("SELECT ref FROM thread_info WHERE account_id = ? AND user_id = ?").get(accountId, userId)?.ref;
    const who = ref || name || "Khách";
    notify(`💬 ${who} trả lời:\n"${String(text).slice(0, 400)}"\n(Mở http://localhost:3005 tab Hộp thư để trả lời)`);
  });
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
    audit_prob: cfg.compose.audit_prob, approved_note: cfg.approved_note,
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
