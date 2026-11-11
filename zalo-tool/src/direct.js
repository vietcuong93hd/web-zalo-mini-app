import { existsSync } from "node:fs";
import { ThreadType } from "zca-js";
import { db, now, normalizePhone, displayPhone } from "./db.js";
import { getApi, startOfToday } from "./accounts.js";
import { broadcast } from "./events.js";
import { rememberThread } from "./inbox.js";

// Gửi lẻ từng khách (dùng cho agent sau khi anh Cường duyệt tin).
// Không có hàng đợi: mỗi lệnh gửi ngay 1 khách, có giới hạn/ngày và chặn gửi trùng.
export const DIRECT_DAILY_LIMIT = Number(process.env.DIRECT_DAILY_LIMIT || 20);
const HOUR_START = 8;
const HOUR_END = 21;
const RESEND_GUARD = 7 * 24 * 3600_000; // không gửi lại cùng SĐT trong 7 ngày (trừ khi force)

db.exec(`
CREATE TABLE IF NOT EXISTS direct_sends (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL,
  phone TEXT NOT NULL,
  uid TEXT,
  ref TEXT,
  status TEXT NOT NULL,
  error TEXT,
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_direct_time ON direct_sends (account_id, created_at);
`);
// Gắn mã lead cho các cuộc chat đã gửi lẻ trước khi có hộp thư.
db.exec(`INSERT OR IGNORE INTO thread_info (account_id, user_id, ref)
  SELECT account_id, uid, ref FROM direct_sends WHERE uid IS NOT NULL AND ref IS NOT NULL GROUP BY account_id, uid`);

/** Zalo giới hạn lời nhắn kèm lời mời kết bạn 150 ký tự: cắt ở ranh giới từ, không cắt giữa chữ. */
function fitFriendMessage(text, max = 150) {
  if (text.length <= max) return text;
  const cut = text.slice(0, max - 1);
  return cut.slice(0, cut.lastIndexOf(" ") > 0 ? cut.lastIndexOf(" ") : cut.length).trimEnd() + "…";
}

const maskPhone = (p) => {
  const d = displayPhone(p);
  return d.length > 6 ? `${d.slice(0, 2)}xx xxx ${d.slice(-3)}` : "***";
};

const usedToday = (accountId) =>
  db
    .prepare("SELECT COUNT(*) AS n FROM direct_sends WHERE account_id = ? AND created_at >= ? AND status IN ('message', 'friend_request', 'friend_request+message')")
    .get(accountId, startOfToday()).n;

// Nick dùng để gửi lẻ: DIRECT_ACCOUNT_ID trong .env, không thì nick online duy nhất.
function pickAccount(accountId) {
  if (accountId || process.env.DIRECT_ACCOUNT_ID) return Number(accountId || process.env.DIRECT_ACCOUNT_ID);
  const online = db.prepare("SELECT id FROM accounts ORDER BY id").all().filter((a) => getApi(a.id));
  if (!online.length) throw new Error("Chưa có tài khoản Zalo nào online trong tool");
  if (online.length > 1) throw new Error("Có nhiều nick online — đặt DIRECT_ACCOUNT_ID trong .env");
  return online[0].id;
}

export function directStatus(accountId) {
  const id = pickAccount(accountId);
  return { account_id: id, used_today: usedToday(id), limit: DIRECT_DAILY_LIMIT };
}

export async function sendOne({ phone: rawPhone, message, friend_note, images, ref, account_id, force }) {
  const phone = normalizePhone(rawPhone);
  if (!phone) throw new Error("SĐT không hợp lệ");
  if (!message?.trim()) throw new Error("Thiếu nội dung tin");
  const attachments = (images || []).filter(Boolean);
  if (attachments.length > 2) throw new Error("Tối đa 2 ảnh");
  for (const f of attachments) if (!existsSync(f)) throw new Error(`Không thấy ảnh: ${f}`);

  const hour = new Date().getHours();
  if (hour < HOUR_START || hour >= HOUR_END) throw new Error(`Ngoài khung giờ gửi (${HOUR_START}h-${HOUR_END}h)`);

  const accountId = pickAccount(account_id);
  const api = getApi(accountId);
  if (!api) throw new Error("Tài khoản chưa online — mở tool và kết nối lại");
  if (usedToday(accountId) >= DIRECT_DAILY_LIMIT) throw new Error(`Đã đủ ${DIRECT_DAILY_LIMIT} tin hôm nay`);
  const recent = db
    .prepare("SELECT created_at FROM direct_sends WHERE phone = ? AND status NOT IN ('no_zalo', 'error') AND created_at >= ? ORDER BY id DESC LIMIT 1")
    .get(phone, now() - RESEND_GUARD);
  if (recent && !force) throw new Error("SĐT này đã được gửi trong 7 ngày qua");

  const record = (status, uid, error = null) => {
    db.prepare("INSERT INTO direct_sends (account_id, phone, uid, ref, status, error, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)").run(
      accountId, phone, uid ?? null, ref ?? null, status, error, now()
    );
    broadcast("direct", { accountId, status });
    return { status, phone: maskPhone(phone), ref: ref ?? null, error, used_today: usedToday(accountId), limit: DIRECT_DAILY_LIMIT };
  };

  const user = await api.findUser(phone).catch(() => null);
  const uid = user?.uid;
  if (!uid) return record("no_zalo", null);
  const zaloName = user.display_name || user.zalo_name || "";
  rememberThread(accountId, uid, { name: zaloName, avatar: user.avatar, ref });

  if (db.prepare("SELECT 1 FROM opt_outs WHERE account_id = ? AND user_id = ?").get(accountId, uid))
    return { ...record("opted_out", uid), zalo_name: zaloName };

  const content = attachments.length ? { msg: message, attachments } : message;
  const sendMsg = async () => {
    await api.sendMessage(content, uid, ThreadType.User);
    db.prepare(
      "INSERT INTO message_logs (account_id, user_id, direction, content, status, created_at) VALUES (?, ?, 'out', ?, 'ok', ?)"
    ).run(accountId, uid, message, now());
  };

  try {
    const fs = await api.getFriendRequestStatus(uid).catch(() => null);
    if (fs?.is_friend) {
      await sendMsg();
      return { ...record("message", uid), zalo_name: zaloName };
    }

    // Người lạ: gửi lời mời kết bạn kèm lời chào (≤150 ký tự), rồi gửi tin đầy đủ vào mục tin người lạ.
    let friendSent = false;
    let friendError = null;
    if (!fs?.is_requesting) {
      try {
        await api.sendFriendRequest(fitFriendMessage(friend_note || message), uid);
        friendSent = true;
      } catch (err) {
        if (err?.code === 225 || err?.code === 222) friendSent = true;
        else if (err?.code === 215) return { ...record("blocked", uid, String(err?.message || err)), zalo_name: zaloName };
        else friendError = `kết bạn lỗi: ${err?.code ?? ""} ${err?.message || err}`.trim(); // vẫn thử gửi tin người lạ
      }
    }
    try {
      await sendMsg();
      return { ...record(friendSent ? "friend_request+message" : "message", uid, friendError), zalo_name: zaloName };
    } catch (err) {
      // Zalo có thể chặn tin cho người lạ — lời mời kết bạn vẫn đã đi.
      if (friendSent) return { ...record("friend_request", uid, `tin người lạ bị chặn: ${err?.message || err}`), zalo_name: zaloName };
      throw err;
    }
  } catch (err) {
    return { ...record("error", uid, `${err?.code ?? ""} ${err?.message || err}`.trim()), zalo_name: zaloName };
  }
}
