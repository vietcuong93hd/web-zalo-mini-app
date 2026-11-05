// Lệnh cho agent gửi 1 khách qua tool. Tool chưa chạy thì tự bật nền (log ở data/server.log) rồi chờ nick online.
//   node scripts/send-one.js status   (đầu mỗi lượt agent: bật tool + xem số tin còn lại)
//   node scripts/send-one.js --phone 09.. --message-file tin.txt [--note-file loimoi.txt] [--image a.jpg] [--ref OD-123] [--force]
// Kết quả in ra dạng JSON, SĐT đã che.
import { readFileSync, openSync } from "node:fs";
import { spawn } from "node:child_process";
import path from "node:path";

const ROOT = path.resolve(import.meta.dirname, "..");
try {
  process.loadEnvFile(path.join(ROOT, ".env"));
} catch {}
const base = `http://localhost:${process.env.PORT || 3000}`;
const auth = "Basic " + Buffer.from(`${process.env.APP_USER || "admin"}:${process.env.APP_PASSWORD || ""}`).toString("base64");

const args = process.argv.slice(2);
const opt = (name) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 ? args[i + 1] : undefined;
};
const all = (name) => args.flatMap((a, i) => (a === `--${name}` ? [args[i + 1]] : []));
const readText = (f) => (f ? readFileSync(f, "utf8").trim() : undefined);

async function call(method, url, body) {
  const res = await fetch(base + url, {
    method,
    headers: { authorization: auth, "content-type": "application/json" },
    body: body && JSON.stringify(body),
  }).catch((err) => {
    throw new Error(`Tool chưa chạy (${base}): ${err.message}`);
  });
  const data = await res.json().catch(() => ({ error: `HTTP ${res.status}` }));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const isUp = () => fetch(base + "/api/direct/status", { headers: { authorization: auth } }).then(() => true, () => false);

/** Bật tool chạy nền nếu chưa chạy, chờ server lên và nick Zalo online (tối đa ~90 giây). */
async function ensureRunning() {
  if (!(await isUp())) {
    const log = openSync(path.join(ROOT, "data", "server.log"), "a");
    spawn(process.execPath, ["--env-file-if-exists=.env", "--disable-warning=ExperimentalWarning", "src/server.js"], {
      cwd: ROOT, detached: true, stdio: ["ignore", log, log], windowsHide: true,
    }).unref();
    for (let i = 0; i < 30 && !(await isUp()); i++) await sleep(2000);
  }
  for (let i = 0; i < 30; i++) {
    try {
      return await call("GET", "/api/direct/status");
    } catch (err) {
      if (!/online/.test(err.message)) throw err;
      await sleep(2000); // server vừa lên, đang khôi phục phiên Zalo
    }
  }
  return call("GET", "/api/direct/status");
}

try {
  const status = await ensureRunning();
  const out =
    args[0] === "status"
      ? status
      : await call("POST", "/api/direct/send", {
          phone: opt("phone"),
          message: readText(opt("message-file")),
          friend_note: readText(opt("note-file")),
          images: all("image").map((f) => path.resolve(f)),
          ref: opt("ref"),
          force: args.includes("--force"),
        });
  console.log(JSON.stringify(out, null, 2));
} catch (err) {
  console.log(JSON.stringify({ error: err.message }));
  process.exit(1);
}
