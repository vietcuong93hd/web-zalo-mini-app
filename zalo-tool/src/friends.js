import { db, now, parseJSON, normalizePhone, displayPhone } from "./db.js";
import { getApi, startOfToday } from "./accounts.js";
import { renderTemplate, assertNoPlaceholders, fitFriendMessage } from "./campaigns.js";
import { broadcast } from "./events.js";

const MAX_ATTEMPTS = 3;
const RETRY_DELAY = 30 * 60_000;
const ERROR_BACKOFF = 15 * 60_000;

export const DEFAULT_FRIEND_SETTINGS = {
  delay_min: 120, // seconds between two friend requests of the same account
  delay_max: 300,
  hour_start: 8,
  hour_end: 21,
};

/** Label added to contacts that came from a phone list, so message campaigns can target them. */
export const listLabel = (listName) => `DS: ${listName}`;

// ---------------------------------------------------------------- phone lists

export function createPhoneList(name, rows) {
  if (!name?.trim()) throw new Error("Thiếu tên danh sách");
  if (!Array.isArray(rows) || !rows.length) throw new Error("Danh sách trống");

  let added = 0;
  let invalid = 0;
  db.exec("BEGIN");
  try {
    const { lastInsertRowid } = db.prepare("INSERT INTO phone_lists (name, created_at) VALUES (?, ?)").run(name.trim(), now());
    const insert = db.prepare(
      "INSERT OR IGNORE INTO leads (list_id, phone, name, note, brand, event, industry) VALUES (?, ?, ?, ?, ?, ?, ?)"
    );
    const t = (v) => String(v ?? "").trim();
    for (const row of rows) {
      const phone = normalizePhone(row.phone);
      if (!phone) {
        invalid++;
        continue;
      }
      added += Number(insert.run(lastInsertRowid, phone, t(row.name), t(row.note), t(row.brand), t(row.event), t(row.industry)).changes);
    }
    db.exec("COMMIT");
    return { id: Number(lastInsertRowid), added, invalid, duplicates: rows.length - added - invalid };
  } catch (err) {
    db.exec("ROLLBACK");
    throw err;
  }
}

export function listPhoneLists() {
  return db
    .prepare(
      `SELECT l.*, (SELECT COUNT(*) FROM leads WHERE list_id = l.id) AS lead_count
       FROM phone_lists l ORDER BY l.id DESC`
    )
    .all();
}

export function getLeads(listId) {
  return db
    .prepare(
      `SELECT l.phone, l.name, l.brand, l.event, l.industry, l.note,
        (SELECT r.status FROM friend_requests r JOIN friend_jobs j ON j.id = r.job_id
          WHERE j.list_id = l.list_id AND r.phone = l.phone ORDER BY r.id DESC LIMIT 1) AS status
       FROM leads l WHERE l.list_id = ? ORDER BY l.id LIMIT 2000`
    )
    .all(listId)
    .map((l) => ({ ...l, phone: displayPhone(l.phone) }));
}

export function deletePhoneList(id) {
  db.prepare("DELETE FROM phone_lists WHERE id = ?").run(id);
}

// ---------------------------------------------------------------- jobs

export function createFriendJob({ name, list_id, account_ids, message, settings }) {
  if (!name?.trim()) throw new Error("Thiếu tên chiến dịch");
  if (!Array.isArray(account_ids) || !account_ids.length) throw new Error("Chọn ít nhất 1 tài khoản");
  const list = db.prepare("SELECT * FROM phone_lists WHERE id = ?").get(list_id);
  if (!list) throw new Error("Chọn danh sách SĐT");
  assertNoPlaceholders(message || "");

  const leads = db.prepare("SELECT phone, name, brand, event, industry FROM leads WHERE list_id = ? ORDER BY id").all(list_id);
  const ts = now();
  let skipped = 0;
  db.exec("BEGIN");
  try {
    const { lastInsertRowid: jobId } = db
      .prepare("INSERT INTO friend_jobs (name, list_id, status, message, settings, created_at) VALUES (?, ?, 'draft', ?, ?, ?)")
      .run(name.trim(), list_id, message || "", JSON.stringify({ ...DEFAULT_FRIEND_SETTINGS, ...(settings || {}) }), ts);
    const insert = db.prepare(
      `INSERT OR IGNORE INTO friend_requests (job_id, account_id, phone, name, list_name, brand, event, industry, due_at)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`
    );
    // Numbers that one of the selected accounts already has as a friend are skipped.
    const known = db.prepare(
      `SELECT 1 FROM contacts WHERE account_id IN (${account_ids.map(() => "?").join(",")}) AND phone = ? LIMIT 1`
    );
    // Split the list evenly across accounts (round robin).
    let i = 0;
    for (const lead of leads) {
      if (known.get(...account_ids, lead.phone)) {
        skipped++;
        continue;
      }
      insert.run(jobId, account_ids[i++ % account_ids.length], lead.phone, lead.name, list.name, lead.brand, lead.event, lead.industry, ts);
    }
    db.exec("COMMIT");
    return { id: Number(jobId), queued: leads.length - skipped, skipped };
  } catch (err) {
    db.exec("ROLLBACK");
    throw err;
  }
}

export function listFriendJobs() {
  return db
    .prepare(
      `SELECT j.*, l.name AS list_name,
        COUNT(r.id) AS total,
        SUM(r.status = 'pending') AS pending,
        SUM(r.status = 'sent') AS sent,
        SUM(r.status = 'accepted') AS accepted,
        SUM(r.status IN ('already_friend', 'requested')) AS existing,
        SUM(r.status = 'no_zalo') AS no_zalo,
        SUM(r.status IN ('failed', 'blocked')) AS failed
       FROM friend_jobs j LEFT JOIN phone_lists l ON l.id = j.list_id
       LEFT JOIN friend_requests r ON r.job_id = j.id
       GROUP BY j.id ORDER BY j.id DESC`
    )
    .all()
    .map((j) => ({ ...j, settings: parseJSON(j.settings, {}) }));
}

export function getFriendRequests(jobId) {
  return db
    .prepare(
      `SELECT r.*, a.name AS account_name FROM friend_requests r JOIN accounts a ON a.id = r.account_id
       WHERE r.job_id = ? ORDER BY r.id LIMIT 2000`
    )
    .all(jobId)
    .map((r) => ({ ...r, phone: displayPhone(r.phone) }));
}

export function setFriendJobStatus(id, status) {
  if (!["running", "paused"].includes(status)) throw new Error("Trạng thái không hợp lệ");
  db.prepare("UPDATE friend_jobs SET status = ? WHERE id = ? AND status != 'completed'").run(status, id);
  broadcast("friend_job", { id, status });
}

export function deleteFriendJob(id) {
  db.prepare("DELETE FROM friend_jobs WHERE id = ?").run(id);
  broadcast("friend_job", { id, deleted: true });
}

/** Called by the account listener when someone accepts (or sends) a friend request. */
export function onFriendAdded(accountId, uid) {
  const req = db
    .prepare("SELECT * FROM friend_requests WHERE account_id = ? AND uid = ? ORDER BY id DESC LIMIT 1")
    .get(accountId, uid);
  if (!req) return false;
  db.prepare("UPDATE friend_requests SET status = 'accepted' WHERE id = ?").run(req.id);
  db.prepare(
    `INSERT INTO contacts (account_id, user_id, name, zalo_name, phone, labels, brand, event, industry, updated_at)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
     ON CONFLICT (account_id, user_id) DO UPDATE SET phone = excluded.phone,
       brand = COALESCE(NULLIF(excluded.brand, ''), contacts.brand),
       event = COALESCE(NULLIF(excluded.event, ''), contacts.event),
       industry = COALESCE(NULLIF(excluded.industry, ''), contacts.industry),
       labels = (SELECT json_group_array(DISTINCT value) FROM (
         SELECT value FROM json_each(contacts.labels) UNION SELECT value FROM json_each(excluded.labels)))`
  ).run(accountId, uid, req.name || displayPhone(req.phone), req.name, req.phone, JSON.stringify([listLabel(req.list_name)]), req.brand, req.event, req.industry, now());
  broadcast("friend_job", { id: req.job_id });
  return true;
}

// ---------------------------------------------------------------- worker

const nextActionAt = new Map();
let busy = false;

const randomDelay = (s) => (s.delay_min + Math.random() * Math.max(0, s.delay_max - s.delay_min)) * 1000;

function processedToday(accountId) {
  return db
    .prepare("SELECT COUNT(*) AS n FROM friend_requests WHERE account_id = ? AND processed_at >= ? AND status != 'pending'")
    .get(accountId, startOfToday()).n;
}

async function tick() {
  if (busy) return;
  busy = true;
  try {
    const jobs = db.prepare("SELECT * FROM friend_jobs WHERE status = 'running' ORDER BY id").all();
    const used = new Set();
    for (const job of jobs) await runJob(job, used);
  } catch (err) {
    console.error("[friend worker]", err);
  } finally {
    busy = false;
  }
}

async function runJob(job, used) {
  const settings = { ...DEFAULT_FRIEND_SETTINGS, ...parseJSON(job.settings, {}) };
  const ts = now();
  const remaining = db.prepare("SELECT COUNT(*) AS n FROM friend_requests WHERE job_id = ? AND status = 'pending'").get(job.id).n;
  if (!remaining) {
    db.prepare("UPDATE friend_jobs SET status = 'completed' WHERE id = ?").run(job.id);
    broadcast("friend_job", { id: job.id, status: "completed" });
    return;
  }
  const hour = new Date().getHours();
  if (hour < settings.hour_start || hour >= settings.hour_end) return;

  const accountIds = db
    .prepare("SELECT DISTINCT account_id FROM friend_requests WHERE job_id = ? AND status = 'pending' AND due_at <= ?")
    .all(job.id, ts)
    .map((r) => r.account_id);

  for (const accountId of accountIds) {
    if (used.has(accountId) || (nextActionAt.get(accountId) || 0) > ts) continue;
    const api = getApi(accountId);
    if (!api) continue;
    const { friend_daily_limit } = db.prepare("SELECT friend_daily_limit FROM accounts WHERE id = ?").get(accountId);
    if (processedToday(accountId) >= friend_daily_limit) continue;

    const req = db
      .prepare("SELECT * FROM friend_requests WHERE job_id = ? AND account_id = ? AND status = 'pending' AND due_at <= ? ORDER BY due_at, id LIMIT 1")
      .get(job.id, accountId, ts);
    if (!req) continue;

    used.add(accountId);
    nextActionAt.set(accountId, ts + randomDelay(settings));
    await processRequest(job, req, api, accountId);
  }
}

async function processRequest(job, req, api, accountId) {
  const update = (status, fields = {}) => {
    db.prepare("UPDATE friend_requests SET status = ?, uid = ?, error = ?, processed_at = ? WHERE id = ?").run(
      status, fields.uid ?? req.uid, fields.error ?? null, now(), req.id
    );
  };

  let uid = req.uid;
  try {
    if (!uid) {
      const user = await api.findUser(req.phone);
      uid = user?.uid;
      if (!uid) return update("no_zalo");
    }

    const status = await api.getFriendRequestStatus(uid).catch(() => null);
    if (status?.is_friend) return update("already_friend", { uid });
    if (status?.is_requesting) return update("requested", { uid });

    const sender = db.prepare("SELECT name FROM accounts WHERE id = ?").get(accountId)?.name;
    const message = fitFriendMessage(renderTemplate(job.message || "", { ...req, zalo_name: req.name }, sender));
    await api.sendFriendRequest(message, uid);
    update("sent", { uid });
  } catch (err) {
    const code = err?.code;
    const msg = String(err?.message || err);
    if (code === 225) return update("already_friend", { uid });
    // 222: they had already sent us a request, so ours counted as accepting it.
    if (code === 222) {
      update("sent", { uid });
      onFriendAdded(accountId, uid);
      return;
    }
    if (code === 215) return update("blocked", { uid, error: msg });

    // Unknown error (often rate limiting): retry later and slow this account down.
    nextActionAt.set(accountId, now() + ERROR_BACKOFF);
    const attempts = req.attempts + 1;
    db.prepare("UPDATE friend_requests SET attempts = ?, uid = ?, error = ?, status = ?, due_at = ?, processed_at = ? WHERE id = ?").run(
      attempts, uid ?? null, `${code ?? ""} ${msg}`.trim(), attempts >= MAX_ATTEMPTS ? "failed" : "pending", now() + RETRY_DELAY,
      attempts >= MAX_ATTEMPTS ? now() : null, req.id
    );
  } finally {
    broadcast("friend_job", { id: job.id });
  }
}

export function startFriendWorker() {
  setInterval(tick, 5000);
}
