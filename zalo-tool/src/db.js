import { DatabaseSync } from "node:sqlite";
import { mkdirSync } from "node:fs";
import path from "node:path";

export const ROOT_DIR = path.resolve(import.meta.dirname, "..");
export const DATA_DIR = path.resolve(ROOT_DIR, process.env.DATA_DIR || "data");
mkdirSync(DATA_DIR, { recursive: true });

export const db = new DatabaseSync(path.join(DATA_DIR, "app.db"));
db.exec("PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;");

db.exec(`
CREATE TABLE IF NOT EXISTS accounts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  zalo_uid TEXT UNIQUE,
  name TEXT,
  avatar TEXT,
  phone TEXT,
  session_enc TEXT,
  status TEXT NOT NULL DEFAULT 'offline',
  daily_limit INTEGER NOT NULL DEFAULT 40,
  note TEXT,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS contacts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  user_id TEXT NOT NULL,
  name TEXT,
  zalo_name TEXT,
  phone TEXT,
  gender INTEGER,
  avatar TEXT,
  labels TEXT NOT NULL DEFAULT '[]',
  updated_at INTEGER NOT NULL,
  UNIQUE (account_id, user_id)
);

CREATE TABLE IF NOT EXISTS opt_outs (
  account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  user_id TEXT NOT NULL,
  reason TEXT,
  created_at INTEGER NOT NULL,
  PRIMARY KEY (account_id, user_id)
);

CREATE TABLE IF NOT EXISTS campaigns (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'draft',
  steps TEXT NOT NULL,
  settings TEXT NOT NULL,
  start_at INTEGER,
  created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS campaign_targets (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  campaign_id INTEGER NOT NULL REFERENCES campaigns(id) ON DELETE CASCADE,
  account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  user_id TEXT NOT NULL,
  name TEXT,
  step INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'pending',
  due_at INTEGER NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0,
  last_error TEXT,
  last_sent_at INTEGER,
  UNIQUE (campaign_id, account_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_targets_due ON campaign_targets (campaign_id, account_id, status, due_at);

CREATE TABLE IF NOT EXISTS message_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  user_id TEXT NOT NULL,
  campaign_id INTEGER,
  direction TEXT NOT NULL,
  content TEXT,
  status TEXT NOT NULL,
  error TEXT,
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_logs_account_time ON message_logs (account_id, direction, created_at);

CREATE TABLE IF NOT EXISTS phone_lists (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS leads (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  list_id INTEGER NOT NULL REFERENCES phone_lists(id) ON DELETE CASCADE,
  phone TEXT NOT NULL,
  name TEXT,
  note TEXT,
  UNIQUE (list_id, phone)
);

CREATE TABLE IF NOT EXISTS friend_jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  list_id INTEGER REFERENCES phone_lists(id) ON DELETE SET NULL,
  status TEXT NOT NULL DEFAULT 'draft',
  message TEXT NOT NULL DEFAULT '',
  settings TEXT NOT NULL,
  created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS friend_requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id INTEGER NOT NULL REFERENCES friend_jobs(id) ON DELETE CASCADE,
  account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  phone TEXT NOT NULL,
  name TEXT,
  list_name TEXT,
  uid TEXT,
  status TEXT NOT NULL DEFAULT 'pending',
  error TEXT,
  attempts INTEGER NOT NULL DEFAULT 0,
  due_at INTEGER NOT NULL,
  processed_at INTEGER,
  UNIQUE (job_id, phone)
);
CREATE INDEX IF NOT EXISTS idx_fr_due ON friend_requests (job_id, account_id, status, due_at);
CREATE INDEX IF NOT EXISTS idx_fr_uid ON friend_requests (account_id, uid);
`);

db.exec(`
CREATE TABLE IF NOT EXISTS templates (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL,          -- 'friend' (lời mời kết bạn) | 'campaign' (kịch bản nhiều bước)
  name TEXT NOT NULL UNIQUE,
  content TEXT NOT NULL,       -- friend: text; campaign: JSON [{content, delay_hours}]
  description TEXT
);
`);

// Columns added after the first release.
function addColumn(table, column, definition) {
  const columns = db.prepare(`PRAGMA table_info(${table})`).all().map((c) => c.name);
  if (!columns.includes(column)) db.exec(`ALTER TABLE ${table} ADD COLUMN ${column} ${definition}`);
}
addColumn("accounts", "friend_daily_limit", "INTEGER NOT NULL DEFAULT 20");
// Brand / event / industry of a lead, used by the {brand} {su_kien} {nganh} template variables.
for (const table of ["leads", "friend_requests", "contacts"]) {
  addColumn(table, "brand", "TEXT");
  addColumn(table, "event", "TEXT");
  addColumn(table, "industry", "TEXT");
}

/** Normalizes Vietnamese phone numbers to 84xxxxxxxxx. Returns null when it does not look like a phone number. */
export function normalizePhone(raw) {
  let p = String(raw ?? "").replace(/[^\d+]/g, "");
  if (p.startsWith("+")) p = p.slice(1);
  if (p.startsWith("0")) p = "84" + p.slice(1);
  else if (/^[35789]\d{8}$/.test(p)) p = "84" + p; // leading 0 dropped by Excel
  return /^84\d{9}$/.test(p) ? p : null;
}

/** Shows 84xxxxxxxxx as 0xxxxxxxxx. */
export const displayPhone = (p) => (p?.startsWith("84") ? "0" + p.slice(2) : p || "");

export const now = () => Date.now();

export function parseJSON(text, fallback) {
  try {
    return JSON.parse(text);
  } catch {
    return fallback;
  }
}
