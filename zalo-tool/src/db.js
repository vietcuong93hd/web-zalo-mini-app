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

CREATE TABLE IF NOT EXISTS message_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  user_id TEXT NOT NULL,
  direction TEXT NOT NULL,
  content TEXT,
  status TEXT NOT NULL,
  error TEXT,
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_logs_account_time ON message_logs (account_id, direction, created_at);
`);
// Dữ liệu gốc của tin đính kèm (ảnh, tệp, nhãn dán...) để hộp thư hiện được.
try { db.exec("ALTER TABLE message_logs ADD COLUMN attachment TEXT"); } catch {}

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
