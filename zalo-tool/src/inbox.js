import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { randomBytes } from "node:crypto";
import { ThreadType } from "zca-js";
import path from "node:path";
import { db, now, DATA_DIR } from "./db.js";
import { getApi } from "./accounts.js";
import { broadcast } from "./events.js";

// Hộp thư: gom message_logs theo từng người để chat trực tiếp với khách trên tool.
db.exec(`
CREATE TABLE IF NOT EXISTS thread_info (
  account_id INTEGER NOT NULL,
  user_id TEXT NOT NULL,
  name TEXT,
  avatar TEXT,
  ref TEXT,
  read_at INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (account_id, user_id)
);
`);

// Anh bấm "Đã xử lý" thì cuộc chat rời danh sách chờ, đến khi khách nhắn tin mới.
try { db.exec("ALTER TABLE thread_info ADD COLUMN done_at INTEGER NOT NULL DEFAULT 0"); } catch {}
export function markDone(accountId, userId) {
  db.prepare(`INSERT INTO thread_info (account_id, user_id, done_at) VALUES (?, ?, ?)
    ON CONFLICT (account_id, user_id) DO UPDATE SET done_at = excluded.done_at`).run(accountId, userId, now());
  return { ok: true };
}

/** Lưu tên/mã lead cho 1 cuộc chat (gọi khi gửi lẻ hoặc khi khách nhắn tới). */
export function rememberThread(accountId, userId, { name, avatar, ref } = {}) {
  db.prepare(
    `INSERT INTO thread_info (account_id, user_id, name, avatar, ref) VALUES (?, ?, ?, ?, ?)
     ON CONFLICT (account_id, user_id) DO UPDATE SET
       name = COALESCE(NULLIF(excluded.name, ''), thread_info.name),
       avatar = COALESCE(NULLIF(excluded.avatar, ''), thread_info.avatar),
       ref = COALESCE(NULLIF(excluded.ref, ''), thread_info.ref)`
  ).run(accountId, userId, name || null, avatar || null, ref || null);
}

export function listThreads({ account_id, filter = "replied" } = {}) {
  const params = [];
  let where = "1 = 1";
  if (account_id) (where += " AND l.account_id = ?"), params.push(Number(account_id));
  const rows = db
    .prepare(
      `SELECT l.account_id, l.user_id, MAX(l.created_at) AS last_at, SUM(l.direction = 'in') AS in_count,
        a.name AS account_name,
        COALESCE(t.name, c.name, l.user_id) AS name, COALESCE(t.avatar, c.avatar) AS avatar, t.ref,
        COALESCE(t.read_at, 0) AS read_at, COALESCE(t.done_at, 0) AS done_at,
        (SELECT MAX(created_at) FROM message_logs WHERE account_id = l.account_id AND user_id = l.user_id AND direction = 'in') AS last_in_at,
        (SELECT content FROM message_logs WHERE account_id = l.account_id AND user_id = l.user_id ORDER BY id DESC LIMIT 1) AS last_text,
        (SELECT direction FROM message_logs WHERE account_id = l.account_id AND user_id = l.user_id ORDER BY id DESC LIMIT 1) AS last_dir,
        (SELECT MAX(created_at) FROM message_logs WHERE account_id = l.account_id AND user_id = l.user_id AND direction = 'out' AND status IN ('ok', 'phone')) AS last_out_at,
        (SELECT content FROM message_logs WHERE account_id = l.account_id AND user_id = l.user_id AND direction = 'in' AND attachment IS NULL AND content NOT LIKE '[%' ORDER BY id DESC LIMIT 1) AS last_human_text,
        (SELECT MAX(created_at) FROM message_logs WHERE account_id = l.account_id AND user_id = l.user_id AND direction = 'in' AND attachment IS NULL AND content NOT LIKE '[%') AS last_human_at,
        EXISTS (SELECT 1 FROM accounts x WHERE x.zalo_uid = l.user_id) AS is_own_nick
       FROM message_logs l JOIN accounts a ON a.id = l.account_id
       LEFT JOIN thread_info t ON t.account_id = l.account_id AND t.user_id = l.user_id
       LEFT JOIN contacts c ON c.account_id = l.account_id AND c.user_id = l.user_id
       WHERE ${where} AND l.status IN ('ok', 'phone')
       GROUP BY l.account_id, l.user_id
       ${filter === "all" ? "" : "HAVING in_count > 0"}
       ORDER BY last_at DESC LIMIT ${filter === "waiting" ? 2000 : 300}`
    )
    .all(...params);
  const out = rows.map((r) => ({ ...r, unread: !!r.last_in_at && r.last_in_at > r.read_at, waiting: isWaiting(r) }));
  return filter === "waiting" ? out.filter((r) => r.waiting).sort((a, b) => b.last_human_at - a.last_human_at) : out;
}

// Tin trả lời tự động của máy (shop, phòng khám cài sẵn) — không tính là khách đang chờ.
const AUTO_REPLY = [
  /cảm ơn (anh|chị|quý khách|bạn|b) đã (liên hệ|nhắn|quan tâm)/i,
  /(hiện tại|hiện) (tôi|mình|em|chúng tôi)? ?(không|ko) (online|thể nghe|thể trả lời)/i,
  /(sẽ|xin) (phản hồi|trả lời|liên hệ lại).*(sớm|ngay khi|trong thời gian)/i,
  /bạn (đang )?(quan tâm|cần tư vấn) (tới |đến )?(sản phẩm|dịch vụ|gì)/i,
  /^(xin )?chào (bạn|anh|chị|quý khách)[,!. ]*(bạn|anh|chị)? ?cần (tư vấn|hỗ trợ|giúp) gì/i,
  /tin nhắn tự động|vui lòng (chờ|gọi|để lại)|hotline/i,
  /xin chào!? .{0,40}(xin chào|chuyên|thường xuyên khai giảng)/i,
  /chào mừng (bạn|quý khách|anh chị) đến với|kính chào quý khách|menu|flash sale|đồng giá|rất vui được kết nối/i,
  /khách chốt trên live|dù có nhiều sự lựa chọn|để đặt món|hãy cho (tôi|mình) biết|bạn cần (tôi|mình) (tư vấn|hỗ trợ)/i,
  /mình là .{1,30}(quản lý|tư vấn|chăm sóc khách)/i,
];
export const isAutoReply = (text) => AUTO_REPLY.some((re) => re.test(String(text || "")));
// Khách đang chờ: tin chữ mới nhất của khách (không phải máy trả lời) đến sau tin cuối của bên mình.
const isWaiting = (r) => !r.is_own_nick && !!r.last_human_at && r.last_human_at > Math.max(r.last_out_at || 0, r.done_at || 0) && !isAutoReply(r.last_human_text);

const ATTACH_KIND = {
  "chat.photo": "image", "chat.gif": "image", "chat.doodle": "image", "chat.sticker": "sticker",
  "share.file": "file", "chat.voice": "voice", "chat.video.msg": "video", "chat.recommended": "link",
  "chat.link": "link", "chat.location.new": "location", "chat.contact": "contact",
};
const KIND_LABEL = { image: "Ảnh", sticker: "Nhãn dán", file: "Tệp", voice: "Ghi âm", video: "Video", link: "Liên kết", location: "Vị trí", contact: "Danh thiếp" };
const parseParams = (p) => { try { return typeof p === "string" ? JSON.parse(p) : p || {}; } catch { return {}; } };

/** Đổi dữ liệu gốc của Zalo thành { kind, url, thumb, title, size } để hộp thư hiện. */
export function describeAttachment(msgType, c = {}) {
  const kind = ATTACH_KIND[msgType] || (c.href ? "link" : "other");
  const params = parseParams(c.params);
  if (kind === "sticker") return { kind, url: c.id ? `https://zalo-api.zadn.vn/api/emoticon/sticker/webpc?eid=${c.id}&size=130` : "" };
  const url = (kind === "image" && (params.hd || c.href)) || c.href || "";
  const size = Number(params.fileSize) || 0;
  return { kind, url, thumb: c.thumb || "", title: c.title || c.description || "", size, msgType };
}

export function attachmentLabel(msgType, c) {
  const a = describeAttachment(msgType, c || {});
  const label = KIND_LABEL[a.kind] || "Đính kèm";
  return `[${label}${a.title && a.kind !== "image" ? ": " + String(a.title).slice(0, 60) : ""}]`;
}

export function getThread(accountId, userId) {
  const messages = db
    .prepare(
      `SELECT id, direction, content, status, error, created_at, attachment FROM message_logs
       WHERE account_id = ? AND user_id = ? ORDER BY id DESC LIMIT 300`
    )
    .all(accountId, userId)
    .reverse()
    .map(({ attachment, ...m }) => {
      const raw = attachment && JSON.parse(attachment);
      return raw ? { ...m, attach: describeAttachment(raw.msgType, raw.content || {}) } : m;
    });
  db.prepare(
    `INSERT INTO thread_info (account_id, user_id, read_at) VALUES (?, ?, ?)
     ON CONFLICT (account_id, user_id) DO UPDATE SET read_at = excluded.read_at`
  ).run(accountId, userId, now());
  const info = db
    .prepare(
      `SELECT COALESCE(t.name, c.name) AS name, COALESCE(t.avatar, c.avatar) AS avatar, t.ref,
        EXISTS (SELECT 1 FROM opt_outs o WHERE o.account_id = ? AND o.user_id = ?) AS opted_out
       FROM (SELECT 1) LEFT JOIN thread_info t ON t.account_id = ? AND t.user_id = ?
       LEFT JOIN contacts c ON c.account_id = ? AND c.user_id = ?`
    )
    .get(accountId, userId, accountId, userId, accountId, userId);
  return { ...info, messages };
}

// Ảnh anh tự chọn/dán khi chat tay: nhận dạng data URL, chỉ ảnh jpg/png/webp/gif, tối đa 10 ảnh, mỗi ảnh ≤ 8 MB.
const UPLOAD_DIR = path.join(DATA_DIR, "anh-chat");
const IMG_EXT = { "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif" };
function saveUploads(uploads = []) {
  if (uploads.length > 10) throw new Error("Tối đa 10 ảnh mỗi lần gửi");
  mkdirSync(UPLOAD_DIR, { recursive: true });
  return uploads.map((u, i) => {
    const m = /^data:(image\/(?:jpeg|png|webp|gif));base64,([A-Za-z0-9+/=]+)$/.exec(String(u?.data || ""));
    if (!m) throw new Error("Chỉ gửi được ảnh jpg, png, webp hoặc gif");
    const buf = Buffer.from(m[2], "base64");
    if (buf.length > 8 * 1024 * 1024) throw new Error("Mỗi ảnh tối đa 8 MB");
    const file = path.join(UPLOAD_DIR, `${Date.now()}-${i}-${randomBytes(3).toString("hex")}.${IMG_EXT[m[1]]}`);
    writeFileSync(file, buf);
    return file;
  });
}

// Lần cuối tool gửi ảnh cho từng cuộc chat: ảnh Zalo báo về sau đó là của tool, không phải "từ điện thoại".
export const lastToolImageSend = new Map();

export async function reply(accountId, userId, { text, images, uploads } = {}) {
  text = String(text || "").trim();
  const api = getApi(accountId);
  if (!api) throw new Error("Tài khoản chưa online");
  // Ảnh mẫu gửi từ hộp thư chỉ lấy trong data/mau-tra-loi (tên file, không nhận đường dẫn tuỳ ý).
  const attachments = (images || []).filter(Boolean).map((f) => path.join(DATA_DIR, "mau-tra-loi", path.basename(String(f))));
  for (const f of attachments) if (!existsSync(f)) throw new Error(`Không thấy ảnh: ${f}`);
  attachments.push(...saveUploads(uploads || []));
  if (!text && !attachments.length) throw new Error("Chưa nhập nội dung hoặc chọn ảnh");
  if (attachments.length) lastToolImageSend.set(`${accountId}:${userId}`, Date.now());
  await api.sendMessage(attachments.length ? { msg: text, attachments } : text, userId, ThreadType.User);
  // Ảnh tự hiện trong cuộc chat khi Zalo báo lại tin vừa gửi; ở đây chỉ ghi phần chữ.
  if (text)
    db.prepare(
      "INSERT INTO message_logs (account_id, user_id, direction, content, status, created_at) VALUES (?, ?, 'out', ?, 'ok', ?)"
    ).run(accountId, userId, text, now());
  broadcast("incoming", { accountId, userId });
}

/** Lấy tên Zalo cho những cuộc chat chưa có tên (chạy nền, không chặn giao diện). */
export async function fillMissingNames() {
  const missing = db
    .prepare(
      `SELECT DISTINCT l.account_id, l.user_id FROM message_logs l
       LEFT JOIN thread_info t ON t.account_id = l.account_id AND t.user_id = l.user_id
       LEFT JOIN contacts c ON c.account_id = l.account_id AND c.user_id = l.user_id
       WHERE t.name IS NULL AND c.name IS NULL LIMIT 20`
    )
    .all();
  for (const { account_id, user_id } of missing) {
    const api = getApi(account_id);
    if (!api) continue;
    const res = await api.getUserInfo(user_id).catch(() => null);
    const p = res?.changed_profiles?.[user_id] || res?.changed_profiles?.[`${user_id}_0`];
    if (p) rememberThread(account_id, user_id, { name: p.displayName || p.zaloName, avatar: p.avatar });
  }
}
