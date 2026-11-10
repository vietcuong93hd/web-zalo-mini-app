import express from "express";
import path from "node:path";
import { timingSafeEqual } from "node:crypto";
import { db, parseJSON, ROOT_DIR } from "./db.js";
import { addClient } from "./events.js";
import * as accounts from "./accounts.js";
import * as campaigns from "./campaigns.js";
import * as friends from "./friends.js";
import * as templates from "./templates.js";
import * as direct from "./direct.js";
import * as inbox from "./inbox.js";
import * as autopilot from "./autopilot.js";

const PORT = Number(process.env.PORT || 3000);
const USER = process.env.APP_USER || "admin";
const PASSWORD = process.env.APP_PASSWORD;
if (!PASSWORD) {
  console.error("Thiếu APP_PASSWORD. Tạo file .env (xem .env.example) rồi chạy lại.");
  process.exit(1);
}

const app = express();
app.use(express.json({ limit: "10mb" }));

// Internal tool: HTTP Basic auth for the whole app (dashboard, API and event stream).
const safeEqual = (a, b) => a.length === b.length && timingSafeEqual(Buffer.from(a), Buffer.from(b));
app.use((req, res, next) => {
  const [scheme, encoded] = (req.headers.authorization || "").split(" ");
  if (scheme === "Basic" && encoded) {
    const [user, ...rest] = Buffer.from(encoded, "base64").toString().split(":");
    if (safeEqual(user, USER) && safeEqual(rest.join(":"), PASSWORD)) return next();
  }
  res.set("WWW-Authenticate", 'Basic realm="Zalo Tool"').status(401).send("Cần đăng nhập");
});

app.use(express.static(path.join(ROOT_DIR, "public")));

const route = (fn) => async (req, res) => {
  try {
    res.json((await fn(req, res)) ?? { ok: true });
  } catch (err) {
    res.status(400).json({ error: String(err?.message || err) });
  }
};
const id = (req) => Number(req.params.id);

app.get("/api/events", (req, res) => addClient(res));

// ---- accounts
app.get("/api/accounts", route(() => accounts.listAccounts()));
app.post("/api/accounts/login-qr", route(() => ({ loginId: accounts.startQRLogin() })));
app.post("/api/accounts/login-qr/:loginId/cancel", route((req) => accounts.cancelQRLogin(req.params.loginId)));
app.post("/api/accounts/:id/reconnect", route((req) => accounts.connectAccount(id(req))));
app.post("/api/accounts/:id/sync", route(async (req) => ({ count: await accounts.syncContacts(id(req)) })));
app.post("/api/accounts/:id/logout", route((req) => accounts.logoutAccount(id(req))));
app.patch(
  "/api/accounts/:id",
  route((req) => {
    const { daily_limit, friend_daily_limit, note } = req.body;
    if (daily_limit != null) db.prepare("UPDATE accounts SET daily_limit = ? WHERE id = ?").run(Math.max(0, Number(daily_limit)), id(req));
    if (friend_daily_limit != null)
      db.prepare("UPDATE accounts SET friend_daily_limit = ? WHERE id = ?").run(Math.max(0, Number(friend_daily_limit)), id(req));
    if (note != null) db.prepare("UPDATE accounts SET note = ? WHERE id = ?").run(String(note), id(req));
  })
);
app.delete("/api/accounts/:id", route((req) => accounts.deleteAccount(id(req))));

// ---- contacts
app.get(
  "/api/contacts",
  route((req) => {
    const { account_id, q = "", label = "" } = req.query;
    let sql = `SELECT c.*, a.name AS account_name,
        EXISTS (SELECT 1 FROM opt_outs o WHERE o.account_id = c.account_id AND o.user_id = c.user_id) AS opted_out
      FROM contacts c JOIN accounts a ON a.id = c.account_id WHERE 1 = 1`;
    const params = [];
    if (account_id) (sql += " AND c.account_id = ?"), params.push(Number(account_id));
    if (q) (sql += " AND (c.name LIKE ? OR c.phone LIKE ?)"), params.push(`%${q}%`, `%${q}%`);
    if (label) (sql += " AND EXISTS (SELECT 1 FROM json_each(c.labels) WHERE value = ?)"), params.push(label);
    sql += " ORDER BY c.name LIMIT 1000";
    return db.prepare(sql).all(...params).map((c) => ({ ...c, labels: parseJSON(c.labels, []) }));
  })
);
app.get(
  "/api/labels",
  route(() => db.prepare("SELECT DISTINCT j.value AS label FROM contacts c, json_each(c.labels) j ORDER BY 1").all().map((r) => r.label))
);
app.post(
  "/api/opt-outs",
  route((req) => {
    const { account_id, user_id, opted_out } = req.body;
    if (opted_out) {
      db.prepare("INSERT OR IGNORE INTO opt_outs (account_id, user_id, reason, created_at) VALUES (?, ?, 'thủ công', ?)").run(account_id, user_id, Date.now());
      db.prepare("UPDATE campaign_targets SET status = 'opted_out' WHERE account_id = ? AND user_id = ? AND status = 'pending'").run(account_id, user_id);
    } else {
      db.prepare("DELETE FROM opt_outs WHERE account_id = ? AND user_id = ?").run(account_id, user_id);
    }
  })
);

const SAMPLE_CONTACT = { name: "Nguyễn Văn An", zalo_name: "An Nguyễn", brand: "Brand ABC", event: "Vietbaby Fair 2027", industry: "Mẹ & bé" };

// ---- templates
app.get("/api/templates", route((req) => templates.listTemplates(req.query.kind)));
app.post("/api/templates", route((req) => templates.saveTemplate(req.body)));
app.delete("/api/templates/:id", route((req) => templates.deleteTemplate(id(req))));

// ---- campaigns
app.get("/api/campaigns", route(() => campaigns.listCampaigns()));
app.post("/api/campaigns/preview", route((req) => {
  const audience = campaigns.findAudience(req.body);
  const sample = audience[0] || SAMPLE_CONTACT;
  const sender = db.prepare("SELECT name FROM accounts WHERE id = ?").get(req.body.account_ids?.[0])?.name;
  return {
    count: audience.length,
    samples: (req.body.steps || []).map((s) => campaigns.renderTemplate(s.content || "", sample, sender)),
  };
}));
app.post("/api/campaigns", route((req) => ({ id: campaigns.createCampaign(req.body) })));
app.get("/api/campaigns/:id/targets", route((req) => campaigns.getCampaignTargets(id(req))));
app.post("/api/campaigns/:id/status", route((req) => campaigns.setCampaignStatus(id(req), req.body.status)));
app.delete("/api/campaigns/:id", route((req) => campaigns.deleteCampaign(id(req))));

// ---- phone lists & auto add-friend
app.get("/api/phone-lists", route(() => friends.listPhoneLists()));
app.post("/api/phone-lists", route((req) => friends.createPhoneList(req.body.name, req.body.rows)));
app.get("/api/phone-lists/:id/leads", route((req) => friends.getLeads(id(req))));
app.delete("/api/phone-lists/:id", route((req) => friends.deletePhoneList(id(req))));
app.get("/api/friend-jobs", route(() => friends.listFriendJobs()));
app.post("/api/friend-jobs/preview", route((req) => {
  const lead = db.prepare("SELECT name, brand, event, industry FROM leads WHERE list_id = ? ORDER BY id LIMIT 1").get(req.body.list_id);
  const sender = db.prepare("SELECT name FROM accounts WHERE id = ?").get(req.body.account_ids?.[0])?.name;
  const text = campaigns.renderTemplate(req.body.message || "", lead || SAMPLE_CONTACT, sender);
  return { text: campaigns.fitFriendMessage(text), length: text.length };
}));
app.post("/api/friend-jobs", route((req) => friends.createFriendJob(req.body)));
app.get("/api/friend-jobs/:id/requests", route((req) => friends.getFriendRequests(id(req))));
app.post("/api/friend-jobs/:id/status", route((req) => friends.setFriendJobStatus(id(req), req.body.status)));
app.delete("/api/friend-jobs/:id", route((req) => friends.deleteFriendJob(id(req))));

// ---- gửi lẻ 1 khách (agent, sau khi đã duyệt)
app.get("/api/direct/status", route((req) => direct.directStatus(req.query.account_id)));
app.post("/api/direct/send", route((req) => direct.sendOne(req.body)));

// ---- hộp thư (chat trực tiếp với khách)
app.get("/api/inbox", route((req) => {
  inbox.fillMissingNames().catch(() => {});
  return inbox.listThreads(req.query);
}));
app.get("/api/inbox/:accountId/:userId", route((req) => inbox.getThread(Number(req.params.accountId), req.params.userId)));
app.post("/api/inbox/:accountId/:userId", route((req) => inbox.reply(Number(req.params.accountId), req.params.userId, req.body)));

// ---- logs
app.get(
  "/api/logs",
  route((req) =>
    db
      .prepare(
        `SELECT l.*, a.name AS account_name, c.name AS contact_name FROM message_logs l
         JOIN accounts a ON a.id = l.account_id
         LEFT JOIN contacts c ON c.account_id = l.account_id AND c.user_id = l.user_id
         ORDER BY l.id DESC LIMIT ?`
      )
      .all(Math.min(Number(req.query.limit) || 200, 1000))
  )
);

// ---- autopilot (kịch bản tự gửi hằng ngày)
app.get("/api/autopilot", route(() => autopilot.overview()));
app.get("/api/autopilot/preview", route((req) => autopilot.previewFor(String(req.query.industry || ""), req.query.image ? String(req.query.image) : null)));
app.post("/api/autopilot/config", route((req) => autopilot.saveEditable(req.body || {})));
app.post("/api/autopilot/image", route((req) => autopilot.addImage(req.body || {})));
app.post("/api/autopilot/toggle", route((req) => autopilot.setEnabled(req.body?.enabled)));
app.get("/api/autopilot/image/:file", (req, res) => {
  const p = autopilot.imagePath(req.params.file);
  if (!p) return res.status(404).json({ error: "Không có ảnh" });
  res.sendFile(p);
});

templates.seedTemplates();

app.listen(PORT, async () => {
  console.log(`Zalo Tool: http://localhost:${PORT}`);
  await accounts.restoreAll();
  campaigns.startWorker();
  friends.startFriendWorker();
  autopilot.startAutopilot();
});
