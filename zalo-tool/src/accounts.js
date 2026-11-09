import { Zalo, LoginQRCallbackEventType, ThreadType, FriendEventType } from "zca-js";
import { rememberThread } from "./inbox.js";
import { imageMetadataGetter } from "./image-meta.js";
import { randomUUID } from "node:crypto";
import { db, now, normalizePhone } from "./db.js";
import { encrypt, decrypt } from "./crypto.js";
import { broadcast, bus } from "./events.js";
import { onFriendAdded } from "./friends.js";

// Replies that mean "do not message me again" (compared after lowercasing and removing Vietnamese diacritics).
const OPT_OUT_KEYWORDS = new Set(["stop", "huy", "huy tin", "huy dang ky", "tu choi", "khong nhan tin"]);

const normalize = (text) =>
  text.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase().trim();

const zaloOptions = { selfListen: true, checkUpdate: false, logging: false, imageMetadataGetter };

/** accountId -> { api, status } for accounts that are logged in on this server. */
const sessions = new Map();
/** loginId -> abort() for QR logins in progress. */
const pendingLogins = new Map();

function setStatus(accountId, status) {
  db.prepare("UPDATE accounts SET status = ?, updated_at = ? WHERE id = ?").run(status, now(), accountId);
  const s = sessions.get(accountId);
  if (s) s.status = status;
  broadcast("account", { id: accountId, status });
}

export function getApi(accountId) {
  const s = sessions.get(accountId);
  return s && s.status === "online" ? s.api : null;
}

export function listAccounts() {
  return db
    .prepare(
      `SELECT a.id, a.zalo_uid, a.name, a.avatar, a.phone, a.status, a.daily_limit, a.friend_daily_limit, a.note, a.created_at,
        (SELECT COUNT(*) FROM contacts c WHERE c.account_id = a.id) AS contact_count,
        (SELECT COUNT(*) FROM message_logs l WHERE l.account_id = a.id AND l.direction = 'out'
           AND l.status = 'ok' AND l.created_at >= ?) AS sent_today,
        (SELECT COUNT(*) FROM friend_requests r WHERE r.account_id = a.id AND r.status != 'pending'
           AND r.processed_at >= ?) AS friends_today
       FROM accounts a ORDER BY a.id`
    )
    .all(startOfToday(), startOfToday());
}

export function startOfToday() {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  return d.getTime();
}

/** Starts a QR login. QR images and progress are pushed to the dashboard as "qr" events tagged with loginId. */
export function startQRLogin() {
  const loginId = randomUUID();
  const zalo = new Zalo(zaloOptions);
  let credentials = null;
  const emit = (state, extra = {}) => broadcast("qr", { loginId, state, ...extra });

  zalo
    .loginQR({}, (event) => {
      switch (event.type) {
        case LoginQRCallbackEventType.QRCodeGenerated:
          pendingLogins.set(loginId, event.actions.abort);
          emit("qr", { image: `data:image/png;base64,${event.data.image}` });
          break;
        case LoginQRCallbackEventType.QRCodeExpired:
          emit("expired");
          event.actions.abort();
          break;
        case LoginQRCallbackEventType.QRCodeScanned:
          emit("scanned", { name: event.data.display_name, avatar: event.data.avatar });
          break;
        case LoginQRCallbackEventType.QRCodeDeclined:
          emit("declined");
          event.actions.abort();
          break;
        case LoginQRCallbackEventType.GotLoginInfo:
          credentials = event.data;
          break;
      }
    })
    .then(async (api) => {
      pendingLogins.delete(loginId);
      if (!api || !credentials) return emit("failed", { error: "Đăng nhập bị huỷ" });
      const accountId = await saveAccount(api, credentials);
      emit("success", { accountId });
    })
    .catch((err) => {
      pendingLogins.delete(loginId);
      emit("failed", { error: String(err?.message || err) });
    });

  return loginId;
}

export function cancelQRLogin(loginId) {
  pendingLogins.get(loginId)?.();
  pendingLogins.delete(loginId);
}

async function saveAccount(api, credentials) {
  const { profile } = await api.fetchAccountInfo();
  const ts = now();
  db.prepare(
    `INSERT INTO accounts (zalo_uid, name, avatar, phone, session_enc, status, created_at, updated_at)
     VALUES (?, ?, ?, ?, ?, 'online', ?, ?)
     ON CONFLICT (zalo_uid) DO UPDATE SET name = excluded.name, avatar = excluded.avatar,
       phone = excluded.phone, session_enc = excluded.session_enc, status = 'online', updated_at = excluded.updated_at`
  ).run(profile.userId, profile.displayName || profile.zaloName, profile.avatar, profile.phoneNumber || "", encrypt(credentials), ts, ts);
  const { id } = db.prepare("SELECT id FROM accounts WHERE zalo_uid = ?").get(profile.userId);

  sessions.get(id)?.api.listener.stop();
  attach(id, api);
  syncContacts(id).catch((err) => console.error(`[account ${id}] sync contacts failed:`, err.message));
  return id;
}

/** Reconnects an account from its stored session cookies. */
export async function connectAccount(accountId) {
  const row = db.prepare("SELECT session_enc FROM accounts WHERE id = ?").get(accountId);
  if (!row?.session_enc) return setStatus(accountId, "expired");
  setStatus(accountId, "connecting");
  try {
    const api = await new Zalo(zaloOptions).login(decrypt(row.session_enc));
    sessions.get(accountId)?.api.listener.stop();
    attach(accountId, api);
  } catch (err) {
    console.error(`[account ${accountId}] login failed:`, err.message);
    setStatus(accountId, "expired");
  }
}

export async function restoreAll() {
  const rows = db.prepare("SELECT id FROM accounts WHERE session_enc IS NOT NULL").all();
  for (const { id } of rows) await connectAccount(id);
}

function attach(accountId, api) {
  sessions.set(accountId, { api, status: "online" });
  setStatus(accountId, "online");

  const { listener } = api;
  listener.on("message", (msg) => onIncoming(accountId, msg));
  listener.on("friend_event", (ev) => {
    if (ev.type === FriendEventType.ADD && typeof ev.data === "string") onFriendAdded(accountId, ev.data);
  });
  listener.on("connected", () => setStatus(accountId, "online")); // retryOnClose nối lại được thì online trở lại
  listener.on("closed", (code, reason) => {
    // 3000 = the account was opened on Zalo Web elsewhere, 3003 = kicked by Zalo.
    console.error(`[account ${accountId}] listener closed: ${code} ${reason || ""}`);
    setStatus(accountId, code === 3000 || code === 3003 ? "kicked" : "offline");
  });
  listener.on("error", (err) => console.error(`[account ${accountId}] listener error:`, err?.message || err));
  listener.start({ retryOnClose: true });
}

function onIncoming(accountId, msg) {
  if (msg.type !== ThreadType.User) return;
  const userId = msg.threadId;
  const text = typeof msg.data.content === "string" ? msg.data.content : "[đính kèm]";
  const ts = now();
  if (msg.isSelf) {
    // Tin anh tự gửi từ điện thoại: lưu để hộp thư đủ cả 2 chiều (bỏ qua bản sao của tin tool vừa gửi).
    const echo = db
      .prepare("SELECT 1 FROM message_logs WHERE account_id = ? AND user_id = ? AND direction = 'out' AND content = ? AND created_at >= ?")
      .get(accountId, userId, text, ts - 60_000);
    if (!echo) {
      db.prepare(
        "INSERT INTO message_logs (account_id, user_id, direction, content, status, created_at) VALUES (?, ?, 'out', ?, 'phone', ?)"
      ).run(accountId, userId, text, ts);
      broadcast("incoming", { accountId, userId, ts });
    }
    return;
  }
  rememberThread(accountId, userId, { name: msg.data.dName });
  db.prepare(
    "INSERT INTO message_logs (account_id, user_id, direction, content, status, created_at) VALUES (?, ?, 'in', ?, 'ok', ?)"
  ).run(accountId, userId, text, ts);
  bus.emit("reply", { accountId, userId, name: msg.data.dName, text });

  if (OPT_OUT_KEYWORDS.has(normalize(text))) {
    db.prepare("INSERT OR IGNORE INTO opt_outs (account_id, user_id, reason, created_at) VALUES (?, ?, ?, ?)").run(
      accountId, userId, text, ts
    );
    db.prepare(
      "UPDATE campaign_targets SET status = 'opted_out' WHERE account_id = ? AND user_id = ? AND status = 'pending'"
    ).run(accountId, userId);
  } else {
    // A reply stops follow-up steps for campaigns with stop_on_reply (a human should take over the chat).
    db.prepare(
      `UPDATE campaign_targets SET status = 'replied'
       WHERE account_id = ? AND user_id = ? AND status = 'pending' AND step > 0
         AND campaign_id IN (SELECT id FROM campaigns WHERE json_extract(settings, '$.stop_on_reply') = 1)`
    ).run(accountId, userId);
  }
  broadcast("incoming", { accountId, userId, text, ts });
}

export async function syncContacts(accountId) {
  const api = getApi(accountId);
  if (!api) throw new Error("Tài khoản chưa online");

  const [friends, labelRes] = await Promise.all([api.getAllFriends(), api.getLabels().catch(() => ({ labelData: [] }))]);
  const labelsByUser = new Map();
  for (const label of labelRes.labelData || []) {
    for (const uid of label.conversations || []) {
      if (!labelsByUser.has(uid)) labelsByUser.set(uid, []);
      labelsByUser.get(uid).push(label.text);
    }
  }

  const ts = now();
  const upsert = db.prepare(
    `INSERT INTO contacts (account_id, user_id, name, zalo_name, phone, gender, avatar, labels, updated_at)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
     ON CONFLICT (account_id, user_id) DO UPDATE SET name = excluded.name, zalo_name = excluded.zalo_name,
       phone = CASE WHEN excluded.phone != '' THEN excluded.phone ELSE contacts.phone END,
       gender = excluded.gender, avatar = excluded.avatar,
       labels = (SELECT json_group_array(value) FROM (
         SELECT value FROM json_each(excluded.labels)
         UNION SELECT value FROM json_each(contacts.labels) WHERE value LIKE 'DS: %')),
       updated_at = excluded.updated_at`
  );
  db.exec("BEGIN");
  try {
    for (const f of friends) {
      upsert.run(
        accountId, f.userId, f.displayName || f.zaloName, f.zaloName, normalizePhone(f.phoneNumber) || "", f.gender ?? null,
        f.avatar, JSON.stringify(labelsByUser.get(f.userId) || []), ts
      );
    }
    // Remove people who are no longer friends.
    db.prepare("DELETE FROM contacts WHERE account_id = ? AND updated_at < ?").run(accountId, ts);
    db.exec("COMMIT");
  } catch (err) {
    db.exec("ROLLBACK");
    throw err;
  }
  broadcast("contacts", { accountId, count: friends.length });
  return friends.length;
}

export function logoutAccount(accountId) {
  sessions.get(accountId)?.api.listener.stop();
  sessions.delete(accountId);
  db.prepare("UPDATE accounts SET session_enc = NULL WHERE id = ?").run(accountId);
  setStatus(accountId, "logged_out");
}

export function deleteAccount(accountId) {
  sessions.get(accountId)?.api.listener.stop();
  sessions.delete(accountId);
  db.prepare("DELETE FROM accounts WHERE id = ?").run(accountId);
  broadcast("account", { id: accountId, deleted: true });
}
