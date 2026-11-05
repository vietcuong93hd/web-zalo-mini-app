import { existsSync } from "node:fs";
import { ThreadType } from "zca-js";
import { db, now } from "./db.js";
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
        COALESCE(t.read_at, 0) AS read_at,
        (SELECT MAX(created_at) FROM message_logs WHERE account_id = l.account_id AND user_id = l.user_id AND direction = 'in') AS last_in_at,
        (SELECT content FROM message_logs WHERE account_id = l.account_id AND user_id = l.user_id ORDER BY id DESC LIMIT 1) AS last_text,
        (SELECT direction FROM message_logs WHERE account_id = l.account_id AND user_id = l.user_id ORDER BY id DESC LIMIT 1) AS last_dir
       FROM message_logs l JOIN accounts a ON a.id = l.account_id
       LEFT JOIN thread_info t ON t.account_id = l.account_id AND t.user_id = l.user_id
       LEFT JOIN contacts c ON c.account_id = l.account_id AND c.user_id = l.user_id
       WHERE ${where} AND l.status IN ('ok', 'phone')
       GROUP BY l.account_id, l.user_id
       ${filter === "replied" ? "HAVING in_count > 0" : ""}
       ORDER BY last_at DESC LIMIT 300`
    )
    .all(...params);
  return rows.map((r) => ({ ...r, unread: !!r.last_in_at && r.last_in_at > r.read_at }));
}

export function getThread(accountId, userId) {
  const messages = db
    .prepare(
      `SELECT id, direction, content, status, error, created_at FROM message_logs
       WHERE account_id = ? AND user_id = ? ORDER BY id DESC LIMIT 300`
    )
    .all(accountId, userId)
    .reverse();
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

export async function reply(accountId, userId, { text, images } = {}) {
  if (!text?.trim()) throw new Error("Chưa nhập nội dung");
  const api = getApi(accountId);
  if (!api) throw new Error("Tài khoản chưa online");
  const attachments = (images || []).filter(Boolean);
  for (const f of attachments) if (!existsSync(f)) throw new Error(`Không thấy ảnh: ${f}`);
  await api.sendMessage(attachments.length ? { msg: text, attachments } : text, userId, ThreadType.User);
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
