import { ThreadType } from "zca-js";
import { db, now, parseJSON } from "./db.js";
import { getApi, startOfToday } from "./accounts.js";
import { broadcast } from "./events.js";

const HOUR = 3600_000;
const MAX_ATTEMPTS = 3;

export const DEFAULT_SETTINGS = {
  delay_min: 60, // seconds between two messages of the same account
  delay_max: 180,
  hour_start: 8, // only send within [hour_start, hour_end)
  hour_end: 21,
  stop_on_reply: 1, // a reply cancels the remaining follow-up steps
};

const lastWord = (s) => (s || "").trim().split(/\s+/).pop() || "";

/**
 * Renders a template. Variables:
 *   {ten} {ten_day_du} {ten_zalo} – the recipient; {brand} {su_kien} {nganh} – from the uploaded phone list;
 *   {nguoi_gui} – first name of the sending account.
 * Then spin syntax {a|b|c} picks one variant at random.
 */
export function renderTemplate(template, contact, senderName = "") {
  const vars = {
    ten: lastWord(contact.name) || "bạn",
    ten_day_du: contact.name || "bạn",
    ten_zalo: contact.zalo_name || contact.name || "bạn",
    brand: contact.brand || "anh/chị",
    su_kien: contact.event || "hội chợ sắp tới",
    nganh: contact.industry || "",
    nguoi_gui: lastWord(senderName) || "em",
  };
  return template
    .replace(/\{(ten|ten_day_du|ten_zalo|brand|su_kien|nganh|nguoi_gui)\}/gi, (_, key) => vars[key.toLowerCase()])
    .replace(/\{([^{}]*\|[^{}]*)\}/g, (_, options) => {
      const list = options.split("|");
      return list[Math.floor(Math.random() * list.length)];
    });
}

/** Zalo limits friend-request messages to 150 characters: cut at a word boundary instead of mid-word. */
export function fitFriendMessage(text, max = 150) {
  if (text.length <= max) return text;
  const cut = text.slice(0, max - 1);
  return cut.slice(0, cut.lastIndexOf(" ") > 0 ? cut.lastIndexOf(" ") : cut.length).trimEnd() + "…";
}

/** Throws when a template still contains a [placeholder] that the user must fill in by hand (e.g. [Link OA]). */
export function assertNoPlaceholders(text) {
  const left = text.match(/\[[^\]\n]{2,40}\]/);
  if (left) throw new Error(`Kịch bản còn chỗ cần thay: ${left[0]}`);
}

function validate({ name, steps, account_ids }) {
  if (!name?.trim()) throw new Error("Thiếu tên chiến dịch");
  if (!Array.isArray(steps) || !steps.length || steps.some((s) => !s.content?.trim()))
    throw new Error("Kịch bản cần ít nhất 1 bước có nội dung");
  steps.forEach((s) => assertNoPlaceholders(s.content));
  if (!Array.isArray(account_ids) || !account_ids.length) throw new Error("Chọn ít nhất 1 tài khoản gửi");
}

/** Contacts of the given accounts that match the filter and have not opted out. */
export function findAudience({ account_ids, label, gender }) {
  const placeholders = account_ids.map(() => "?").join(",");
  let sql = `SELECT c.account_id, c.user_id, c.name, c.zalo_name, c.labels, c.gender, c.brand, c.event, c.industry FROM contacts c
    WHERE c.account_id IN (${placeholders})
      AND NOT EXISTS (SELECT 1 FROM opt_outs o WHERE o.account_id = c.account_id AND o.user_id = c.user_id)`;
  const params = [...account_ids];
  if (label) {
    sql += " AND EXISTS (SELECT 1 FROM json_each(c.labels) WHERE value = ?)";
    params.push(label);
  }
  if (gender === 0 || gender === 1) {
    sql += " AND c.gender = ?";
    params.push(gender);
  }
  return db.prepare(sql).all(...params);
}

export function createCampaign(input) {
  validate(input);
  const settings = { ...DEFAULT_SETTINGS, ...(input.settings || {}) };
  const steps = input.steps.map((s, i) => ({ content: s.content, delay_hours: i === 0 ? 0 : Number(s.delay_hours) || 24 }));
  const startAt = input.start_at ? Number(input.start_at) : now();
  const audience = findAudience(input);
  if (!audience.length) throw new Error("Không có người nhận nào khớp bộ lọc");

  db.exec("BEGIN");
  try {
    const { lastInsertRowid: id } = db
      .prepare("INSERT INTO campaigns (name, status, steps, settings, start_at, created_at) VALUES (?, 'draft', ?, ?, ?, ?)")
      .run(input.name.trim(), JSON.stringify(steps), JSON.stringify(settings), startAt, now());
    const insert = db.prepare(
      "INSERT OR IGNORE INTO campaign_targets (campaign_id, account_id, user_id, name, due_at) VALUES (?, ?, ?, ?, ?)"
    );
    for (const c of audience) insert.run(id, c.account_id, c.user_id, c.name, startAt);
    db.exec("COMMIT");
    return Number(id);
  } catch (err) {
    db.exec("ROLLBACK");
    throw err;
  }
}

export function listCampaigns() {
  return db
    .prepare(
      `SELECT c.*,
        COUNT(t.id) AS total,
        SUM(t.status = 'pending') AS pending,
        SUM(t.status = 'done') AS done,
        SUM(t.status = 'replied') AS replied,
        SUM(t.status = 'opted_out') AS opted_out,
        SUM(t.status = 'failed') AS failed,
        (SELECT COUNT(*) FROM message_logs l WHERE l.campaign_id = c.id AND l.status = 'ok') AS sent
       FROM campaigns c LEFT JOIN campaign_targets t ON t.campaign_id = c.id
       GROUP BY c.id ORDER BY c.id DESC`
    )
    .all()
    .map((c) => ({ ...c, steps: parseJSON(c.steps, []), settings: parseJSON(c.settings, {}) }));
}

export function getCampaignTargets(campaignId, limit = 500) {
  return db
    .prepare(
      `SELECT t.*, a.name AS account_name FROM campaign_targets t JOIN accounts a ON a.id = t.account_id
       WHERE t.campaign_id = ? ORDER BY t.id LIMIT ?`
    )
    .all(campaignId, limit);
}

export function setCampaignStatus(id, status) {
  if (!["running", "paused"].includes(status)) throw new Error("Trạng thái không hợp lệ");
  db.prepare("UPDATE campaigns SET status = ? WHERE id = ? AND status != 'completed'").run(status, id);
  broadcast("campaign", { id, status });
}

export function deleteCampaign(id) {
  db.prepare("DELETE FROM campaigns WHERE id = ?").run(id);
  broadcast("campaign", { id, deleted: true });
}

// ---------------------------------------------------------------- worker

/** accountId -> earliest timestamp the account may send its next message (shared across campaigns). */
const nextSendAt = new Map();
let busy = false;

const randomDelay = (s) => (s.delay_min + Math.random() * Math.max(0, s.delay_max - s.delay_min)) * 1000;

function sentToday(accountId) {
  return db
    .prepare("SELECT COUNT(*) AS n FROM message_logs WHERE account_id = ? AND direction = 'out' AND status = 'ok' AND created_at >= ?")
    .get(accountId, startOfToday()).n;
}

async function tick() {
  if (busy) return;
  busy = true;
  try {
    const campaigns = db.prepare("SELECT * FROM campaigns WHERE status = 'running' ORDER BY id").all();
    const usedThisTick = new Set();
    for (const campaign of campaigns) await runCampaign(campaign, usedThisTick);
  } catch (err) {
    console.error("[worker]", err);
  } finally {
    busy = false;
  }
}

async function runCampaign(campaign, usedThisTick) {
  const settings = { ...DEFAULT_SETTINGS, ...parseJSON(campaign.settings, {}) };
  const steps = parseJSON(campaign.steps, []);
  const ts = now();
  if (campaign.start_at && ts < campaign.start_at) return;

  const remaining = db
    .prepare("SELECT COUNT(*) AS n FROM campaign_targets WHERE campaign_id = ? AND status = 'pending'")
    .get(campaign.id).n;
  if (!remaining) {
    db.prepare("UPDATE campaigns SET status = 'completed' WHERE id = ?").run(campaign.id);
    broadcast("campaign", { id: campaign.id, status: "completed" });
    return;
  }

  const hour = new Date().getHours();
  if (hour < settings.hour_start || hour >= settings.hour_end) return;

  const accountIds = db
    .prepare("SELECT DISTINCT account_id FROM campaign_targets WHERE campaign_id = ? AND status = 'pending' AND due_at <= ?")
    .all(campaign.id, ts)
    .map((r) => r.account_id);

  for (const accountId of accountIds) {
    if (usedThisTick.has(accountId) || (nextSendAt.get(accountId) || 0) > ts) continue;
    const api = getApi(accountId);
    if (!api) continue;
    const { daily_limit } = db.prepare("SELECT daily_limit FROM accounts WHERE id = ?").get(accountId);
    if (sentToday(accountId) >= daily_limit) continue;

    const target = db
      .prepare(
        "SELECT * FROM campaign_targets WHERE campaign_id = ? AND account_id = ? AND status = 'pending' AND due_at <= ? ORDER BY due_at, id LIMIT 1"
      )
      .get(campaign.id, accountId, ts);
    if (!target) continue;

    usedThisTick.add(accountId);
    nextSendAt.set(accountId, ts + randomDelay(settings));
    await sendStep(campaign, steps, target, api);
  }
}

async function sendStep(campaign, steps, target, api) {
  const contact = db
    .prepare("SELECT name, zalo_name, brand, event, industry FROM contacts WHERE account_id = ? AND user_id = ?")
    .get(target.account_id, target.user_id) || { name: target.name };
  const sender = db.prepare("SELECT name FROM accounts WHERE id = ?").get(target.account_id)?.name;
  const content = renderTemplate(steps[target.step].content, contact, sender);
  const ts = now();
  const log = db.prepare(
    "INSERT INTO message_logs (account_id, user_id, campaign_id, direction, content, status, error, created_at) VALUES (?, ?, ?, 'out', ?, ?, ?, ?)"
  );

  try {
    await api.sendMessage(content, target.user_id, ThreadType.User);
    log.run(target.account_id, target.user_id, campaign.id, content, "ok", null, ts);
    const nextStep = target.step + 1;
    if (nextStep < steps.length) {
      db.prepare("UPDATE campaign_targets SET step = ?, due_at = ?, attempts = 0, last_sent_at = ? WHERE id = ?").run(
        nextStep, ts + steps[nextStep].delay_hours * HOUR, ts, target.id
      );
    } else {
      db.prepare("UPDATE campaign_targets SET status = 'done', step = ?, last_sent_at = ? WHERE id = ?").run(nextStep, ts, target.id);
    }
  } catch (err) {
    const message = String(err?.message || err);
    log.run(target.account_id, target.user_id, campaign.id, content, "error", message, ts);
    const attempts = target.attempts + 1;
    db.prepare("UPDATE campaign_targets SET attempts = ?, last_error = ?, status = ?, due_at = ? WHERE id = ?").run(
      attempts, message, attempts >= MAX_ATTEMPTS ? "failed" : "pending", ts + 10 * 60_000, target.id
    );
  }
  broadcast("progress", { campaignId: campaign.id, accountId: target.account_id });
}

export function startWorker() {
  setInterval(tick, 5000);
}
