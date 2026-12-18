// Đóng gói zalo-tool để chuyển sang máy khác: mã nguồn + thư viện + dữ liệu (phiên Zalo, lịch sử gửi, cấu hình)
// + danh sách khách và ảnh mà autopilot.json trỏ ra ngoài thư mục tool. Ra một file .zip.
//
//   node scripts/dong-goi.js [thư-mục-ra]      (mặc định: Desktop\dong-goi-zalo-tool)
//
// GÓI CÓ MẬT KHẨU, PHIÊN ĐĂNG NHẬP ZALO VÀ SỐ ĐIỆN THOẠI KHÁCH: chỉ chép bằng USB/ổ riêng, không đưa lên GitHub,
// không gửi qua nhóm chat. Chạy NGAY SAU KHI TẮT tool ở máy cũ để lịch sử gửi trong gói là mới nhất.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { DatabaseSync } from "node:sqlite";
import os from "node:os";
import path from "node:path";

const ROOT = path.resolve(import.meta.dirname, "..");
const DATA = path.join(ROOT, "data");
const outDir = path.resolve(process.argv[2] || path.join(os.homedir(), "Desktop", "dong-goi-zalo-tool"));
const stamp = new Date().toLocaleString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).replace(/[-: ]/g, "").slice(0, 12);
const work = path.join(os.tmpdir(), `zalo-tool-goi-${stamp}`);
const stage = path.join(work, "zalo-tool");

function copy(rel) {
  const src = path.join(ROOT, rel);
  if (existsSync(src)) cpSync(src, path.join(stage, rel), { recursive: true });
}

rmSync(work, { recursive: true, force: true });
mkdirSync(path.join(stage, "data"), { recursive: true });

// 1. Mã nguồn, thư viện, cấu hình chạy
for (const rel of ["src", "public", "scripts", "node_modules", "package.json", "package-lock.json", "README.md",
  "HUONG-DAN-CHUYEN-MAY.md", "start-tool.cmd", ".env"]) copy(rel);

// 2. Dữ liệu: mọi thứ trong data/ trừ cơ sở dữ liệu đang mở (chụp riêng bên dưới) và nhật ký máy chủ
const SKIP = new Set(["app.db", "app.db-wal", "app.db-shm", "server.log"]);
for (const name of readdirSync(DATA)) if (!SKIP.has(name)) cpSync(path.join(DATA, name), path.join(stage, "data", name), { recursive: true });

// Chụp cơ sở dữ liệu nhất quán (an toàn cả khi tool đang chạy)
const dbCopy = path.join(stage, "data", "app.db");
const src = new DatabaseSync(path.join(DATA, "app.db"));
src.exec(`VACUUM INTO '${dbCopy.replace(/'/g, "''")}'`);
src.close();

// 3. Danh sách khách + ảnh nằm ngoài tool → đưa vào data/khach, data/hinh-anh, đổi cấu hình sang đường dẫn tương đối
const cfgFile = path.join(DATA, "autopilot.json");
const missing = [];
if (existsSync(cfgFile)) {
  const cfg = JSON.parse(readFileSync(cfgFile, "utf8").replace(/^\uFEFF/, ""));
  const used = new Set();
  const moveCsv = (p) => {
    if (!p) return p;
    const abs = path.resolve(DATA, p);
    if (!existsSync(abs)) { missing.push(abs); return p; }
    let name = path.basename(abs);
    for (let i = 2; used.has(name.toLowerCase()); i++) name = path.basename(abs, ".csv") + `-${i}.csv`;
    used.add(name.toLowerCase());
    mkdirSync(path.join(stage, "data", "khach"), { recursive: true });
    cpSync(abs, path.join(stage, "data", "khach", name));
    return `khach/${name}`;
  };
  cfg.audience_csv = moveCsv(cfg.audience_csv);
  cfg.audience_extra = (cfg.audience_extra || []).map(moveCsv);
  if (cfg.images_dir) {
    const abs = path.resolve(DATA, cfg.images_dir);
    if (existsSync(abs)) {
      cpSync(abs, path.join(stage, "data", "hinh-anh"), { recursive: true });
      cfg.images_dir = "hinh-anh";
    } else missing.push(abs);
  }
  writeFileSync(path.join(stage, "data", "autopilot.json"), JSON.stringify(cfg, null, 2), "utf8");
}

// 4. Nén
mkdirSync(outDir, { recursive: true });
const zip = path.join(outDir, `zalo-tool-${stamp}.zip`);
rmSync(zip, { force: true });
const tar = process.platform === "win32" ? path.join(process.env.SystemRoot || "C:\\Windows", "System32", "tar.exe") : "tar";
execFileSync(tar, ["-a", "-c", "-f", zip, "-C", work, "zalo-tool"], { stdio: "inherit" });

// 5. Tóm tắt
const snap = new DatabaseSync(dbCopy, { readOnly: true });
const sent = snap.prepare("SELECT count(DISTINCT phone) n FROM autopilot_log").get().n;
const accs = snap.prepare("SELECT count(*) n FROM accounts").get().n;
snap.close();
rmSync(work, { recursive: true, force: true });
console.log(`\nĐã đóng gói: ${zip}`);
console.log(`Dung lượng: ${(statSync(zip).size / 1048576).toFixed(1)} MB · ${accs} nick Zalo · lịch sử gửi ${sent} khách`);
if (missing.length) console.log(`CẢNH BÁO — không tìm thấy, chưa đưa vào gói:\n  ${missing.join("\n  ")}`);
console.log("Gói có mật khẩu, phiên Zalo và số điện thoại khách: chỉ chép bằng USB/ổ riêng, không đưa lên GitHub.");
