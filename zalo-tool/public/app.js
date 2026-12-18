const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const fmtTime = (ts) => (ts ? new Date(ts).toLocaleString("vi-VN") : "");

const STATUS_TEXT = {
  online: "Online", connecting: "Đang kết nối", offline: "Mất kết nối", expired: "Hết phiên – cần quét lại QR",
  kicked: "Đang mở Zalo Web nơi khác", logged_out: "Đã đăng xuất",
  opted_out: "Từ chối nhận", ok: "Thành công", error: "Lỗi", phone: "Từ điện thoại",
};
const badge = (status) => `<span class="badge ${esc(status)}">${esc(STATUS_TEXT[status] || status)}</span>`;

function toast(text) {
  const el = $("#toast");
  el.textContent = text;
  el.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => el.classList.remove("show"), 3000);
}

async function api(method, url, body) {
  // location.origin never contains user:pass@, which fetch() rejects.
  const res = await fetch(new URL(url, location.origin), {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}
const run = (fn) => async (...args) => {
  try {
    await fn(...args);
  } catch (err) {
    toast(err.message);
  }
};

// ------------------------------------------------------------- tabs
let currentTab = "accounts";
const loaders = { inbox: loadInbox, accounts: loadAccounts, contacts: loadContacts, campaigns: () => loadAutopilot(), logs: loadLogs };
document.querySelectorAll("nav button").forEach((btn) =>
  btn.addEventListener("click", () => {
    document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("active", b === btn));
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.id === `tab-${btn.dataset.tab}`));
    currentTab = btn.dataset.tab;
    run(loaders[currentTab])();
  })
);

// ------------------------------------------------------------- accounts
let accounts = [];

// Tần suất gửi của từng nick: giờ dạng 08:30, giãn tin tính bằng phút.
const toTime = (h) => `${String(Math.floor(h)).padStart(2, "0")}:${String(Math.round((h % 1) * 60)).padStart(2, "0")}`;
const fromTime = (v) => { const [h, m] = String(v || "0:0").split(":").map(Number); return h + (m || 0) / 60; };
const minutes = (sec) => Math.round((sec / 60) * 10) / 10;
function freqBlock(s) {
  const f = s.freq;
  const inp = (k, label, val, type = "number", extra = "") => `<label>${label}<input type="${type}" data-f="${k}" value="${val}" ${extra}></label>`;
  return `
    <details class="freq">
      <summary>Tần suất gửi: ${f.cap} tin/ngày · ${toTime(f.start_hour)}–${toTime(f.end_hour)} · cách ${minutes(f.gap_min_sec)}–${minutes(f.gap_max_sec)} phút</summary>
      <div class="freq-grid">
        ${inp("cap", s.primary ? "Số tin mỗi ngày" : "Số tin tối đa mỗi ngày", f.cap, "number", 'min="1" max="50" step="1"')}
        ${inp("start_hour", "Bắt đầu gửi", toTime(f.start_hour), "time")}
        ${inp("end_hour", "Ngừng gửi", toTime(f.end_hour), "time")}
        ${inp("gap_min", "Cách nhau tối thiểu (phút)", minutes(f.gap_min_sec), "number", 'min="1.5" step="0.5"')}
        ${inp("gap_max", "Cách nhau tối đa (phút)", minutes(f.gap_max_sec), "number", 'min="1.5" step="0.5"')}
        ${s.primary ? `
        ${inp("lp_every", "Nghỉ dài sau mỗi (tin)", f.long_pause_every, "number", 'min="1" step="1"')}
        ${inp("lp_min", "Nghỉ dài tối thiểu (phút)", minutes(f.long_pause_min_sec), "number", 'min="0" step="0.5"')}
        ${inp("lp_max", "Nghỉ dài tối đa (phút)", minutes(f.long_pause_max_sec), "number", 'min="0" step="0.5"')}` : ""}
      </div>
      ${s.primary ? "" : `<div class="muted">Nick mới vẫn theo lộ trình làm ấm: hôm nay tối đa ${s.ramp_cap} tin (số nhỏ hơn giữa lộ trình và ô trên).</div>`}
      <button class="small primary" data-auto="freq-save" style="margin-top:8px">Lưu tần suất</button>
    </details>`;
}
function readFreq(box) {
  const v = (k) => box.querySelector(`[data-f="${k}"]`)?.value;
  const f = {
    cap: Number(v("cap")), start_hour: fromTime(v("start_hour")), end_hour: fromTime(v("end_hour")),
    gap_min_sec: Number(v("gap_min")) * 60, gap_max_sec: Number(v("gap_max")) * 60,
  };
  if (v("lp_every") !== undefined)
    Object.assign(f, { long_pause_every: Number(v("lp_every")), long_pause_min_sec: Number(v("lp_min")) * 60, long_pause_max_sec: Number(v("lp_max")) * 60 });
  return f;
}

async function loadAccounts() {
  accounts = await api("GET", "/api/accounts");
  const ap = await api("GET", "/api/autopilot/accounts").catch(() => ({ types: [], accounts: {} }));
  const list = $("#account-list");
  if (!accounts.length) {
    list.innerHTML = `<div class="empty">Chưa có tài khoản nào. Bấm "Thêm tài khoản" và quét QR bằng app Zalo.</div>`;
    return;
  }
  // Khối tự gửi: nút bật/tắt + ô chọn loại tin của từng nick
  const autoBlock = (a) => {
    const s = ap.accounts?.[a.id];
    if (!s)
      return `<div class="auto" data-id="${a.id}"><div class="muted">Tự gửi: nick chưa có lộ trình làm ấm.</div>
        <button class="small primary" data-auto="setup" style="margin-top:8px">Thiết lập tự gửi</button></div>`;
    const types = ap.types.filter((t) => !t.primary_only || s.primary);
    const info = !ap.autopilot_on
      ? "Autopilot chung đang TẮT (tab Kịch bản gửi tin)"
      : s.send_on
        ? `Hôm nay ${s.sent_today}/${s.cap} tin · ${s.hours}${!s.primary && s.cap === 0 && s.ramp_cap === 0 ? " · chưa tới ngày gửi theo lộ trình làm ấm" : ""}`
        : `Đang tắt · trần hôm nay theo lộ trình: ${s.ramp_cap} tin`;
    return `
      <div class="auto" data-id="${a.id}">
        <div class="auto-head">
          <label class="switch"><input type="checkbox" data-auto="on" ${s.send_on ? "checked" : ""}><span></span></label>
          <b>Tự gửi ${s.send_on ? "BẬT" : "TẮT"}</b>
        </div>
        <div class="muted small-text">${esc(info)}</div>
        ${s.stopped ? `<div class="warn">⛔ Đã tự dừng vì an toàn (${esc(s.stopped)}). <button class="small" data-auto="resume">Cho chạy lại</button></div>` : ""}
        <div class="auto-types">${types
          .map((t) => `<label><input type="checkbox" data-auto="type" value="${esc(t.key)}" ${s.types.includes(t.key) ? "checked" : ""}> ${esc(t.label)}</label>`)
          .join("")}</div>
        ${freqBlock(s)}
      </div>`;
  };
  list.innerHTML = accounts
    .map(
      (a) => `
    <div class="card" data-id="${a.id}">
      <div class="card-head">
        <img class="avatar" src="${esc(a.avatar)}" alt="" onerror="this.style.visibility='hidden'">
        <div><div class="name">${esc(a.name)}</div>${badge(a.status)}</div>
      </div>
      <div class="stats">
        <div><b>${a.contact_count}</b>bạn bè</div>
        <div><b>${a.sent_today}</b>tin đã gửi hôm nay</div>
      </div>
      ${autoBlock(a)}
      <div class="actions">
        <button class="small" data-act="sync">Đồng bộ bạn bè</button>
        <button class="small" data-act="reconnect">Kết nối lại</button>
        <button class="small" data-act="logout">Đăng xuất</button>
        <button class="small danger" data-act="delete">Xoá</button>
      </div>
    </div>`
    )
    .join("");
}

// Bật/tắt tự gửi, đổi loại tin, cho nick đã dừng chạy lại
$("#account-list").addEventListener(
  "change",
  run(async (e) => {
    const box = e.target.closest(".auto");
    const kind = e.target.dataset.auto;
    if (!box || !kind || e.target.closest(".freq")) return; // ô tần suất chỉ lưu khi bấm nút
    const id = box.dataset.id;
    try {
      if (kind === "on") {
        const nick = accounts.find((a) => String(a.id) === id)?.name || "";
        if (e.target.checked && !confirm(`Bật tự gửi tin cho nick ${nick}? Tool sẽ tự nhắn khách theo các loại tin đã tick.`)) {
          e.target.checked = false;
          return;
        }
        await api("POST", `/api/autopilot/accounts/${id}`, { send_on: e.target.checked });
        toast(e.target.checked ? `Đã bật tự gửi cho ${nick}` : `Đã tắt tự gửi cho ${nick}`);
      } else if (kind === "type") {
        const types = [...box.querySelectorAll('input[data-auto="type"]:checked')].map((i) => i.value);
        await api("POST", `/api/autopilot/accounts/${id}`, types.length ? { types } : { types, send_on: false });
        toast(types.length ? "Đã lưu loại tin" : "Không còn loại tin nào nên đã tắt tự gửi");
      }
    } finally {
      loadAccounts();
    }
  })
);
$("#account-list").addEventListener(
  "click",
  run(async (e) => {
    if (e.target.dataset.auto === "setup") {
      const id = e.target.closest(".auto").dataset.id;
      const nick = accounts.find((a) => String(a.id) === id)?.name || "";
      if (!confirm(`Thiết lập tự gửi cho nick ${nick}?\n\nLộ trình làm ấm cho nick mới: 7 ngày đầu không gửi, sau đó 3 → 5 → 8 → tối đa 10 tin/ngày, 9h–17h, cách 45–60 phút, nghỉ Chủ nhật.\nSau khi thiết lập, anh tick loại tin rồi bật.`)) return;
      await api("POST", `/api/autopilot/accounts/${id}/setup`);
      toast(`Đã thiết lập lộ trình cho ${nick}. Tick loại tin rồi bật Tự gửi.`);
      return loadAccounts();
    }
    if (e.target.dataset.auto === "freq-save") {
      const box = e.target.closest(".auto");
      await api("POST", `/api/autopilot/accounts/${box.dataset.id}`, { freq: readFreq(box) });
      toast("Đã lưu tần suất gửi, áp dụng từ tin kế tiếp");
      return loadAccounts();
    }
    if (e.target.dataset.auto === "resume") {
      const id = e.target.closest(".auto").dataset.id;
      if (confirm("Cho nick này chạy lại? Nên kiểm tra nick trên điện thoại trước.")) await api("POST", `/api/autopilot/accounts/${id}/resume`);
      return loadAccounts();
    }
  })
);
$("#account-list").addEventListener(
  "click",
  run(async (e) => {
    const act = e.target.dataset.act;
    const id = e.target.closest(".card")?.dataset.id;
    if (!id || !act) return;
    if (act === "sync") {
      e.target.disabled = true;
      const { count } = await api("POST", `/api/accounts/${id}/sync`).finally(() => (e.target.disabled = false));
      toast(`Đã đồng bộ ${count} bạn bè`);
    }
    if (act === "reconnect") await api("POST", `/api/accounts/${id}/reconnect`);
    if (act === "logout" && confirm("Đăng xuất tài khoản này khỏi tool?")) await api("POST", `/api/accounts/${id}/logout`);
    if (act === "delete" && confirm("Xoá tài khoản cùng toàn bộ danh bạ & lịch sử?")) await api("DELETE", `/api/accounts/${id}`);
    loadAccounts();
  })
);
// QR login
let qrLoginId = null;
$("#btn-add-account").addEventListener(
  "click",
  run(async () => {
    $("#qr-box").textContent = "Đang tạo mã…";
    $("#qr-dialog").showModal();
    qrLoginId = (await api("POST", "/api/accounts/login-qr")).loginId;
  })
);
$("#qr-close").addEventListener("click", () => {
  if (qrLoginId) api("POST", `/api/accounts/login-qr/${qrLoginId}/cancel`).catch(() => {});
  qrLoginId = null;
  $("#qr-dialog").close();
});

function onQrEvent(ev) {
  if (ev.loginId !== qrLoginId) return;
  const box = $("#qr-box");
  if (ev.state === "qr") box.innerHTML = `<img src="${ev.image}" alt="QR">`;
  if (ev.state === "scanned") box.innerHTML = `<div><img class="avatar" src="${esc(ev.avatar)}"><p>${esc(ev.name)}<br>Xác nhận đăng nhập trên điện thoại…</p></div>`;
  if (ev.state === "expired") box.innerHTML = `<p>Mã QR đã hết hạn.<br><button onclick="document.querySelector('#btn-add-account').click()">Tạo mã mới</button></p>`;
  if (ev.state === "declined") box.textContent = "Bạn đã từ chối đăng nhập trên điện thoại.";
  if (ev.state === "failed") box.textContent = `Đăng nhập thất bại: ${ev.error}`;
  if (ev.state === "success") {
    qrLoginId = null;
    $("#qr-dialog").close();
    toast("Đã thêm tài khoản. Đang đồng bộ bạn bè…");
    loadAccounts();
  }
}

// ------------------------------------------------------------- contacts
async function fillFilters() {
  if (!accounts.length) accounts = await api("GET", "/api/accounts");
  const labels = await api("GET", "/api/labels");
  const accSel = $("#contact-account");
  const keep = accSel.value;
  accSel.innerHTML = `<option value="">Tất cả tài khoản</option>` + accounts.map((a) => `<option value="${a.id}">${esc(a.name)}</option>`).join("");
  accSel.value = keep;
  const labelOptions = labels.map((l) => `<option>${esc(l)}</option>`).join("");
  const labSel = $("#contact-label");
  const keepLabel = labSel.value;
  labSel.innerHTML = `<option value="">Tất cả nhãn</option>` + labelOptions;
  labSel.value = keepLabel;
  return labelOptions;
}

async function loadContacts() {
  await fillFilters();
  const params = new URLSearchParams({ account_id: $("#contact-account").value, label: $("#contact-label").value, q: $("#contact-q").value });
  const rows = await api("GET", `/api/contacts?${params}`);
  $("#contact-count").textContent = `${rows.length} liên hệ${rows.length === 1000 ? " (hiển thị tối đa 1000)" : ""}`;
  $("#contact-rows").innerHTML = rows
    .map(
      (c) => `<tr>
      <td>${esc(c.name)}</td><td>${esc(c.phone)}</td>
      <td>${c.labels.map((l) => `<span class="badge">${esc(l)}</span>`).join(" ")}</td>
      <td>${esc(c.account_name)}</td>
      <td><input type="checkbox" ${c.opted_out ? "" : "checked"} data-account="${c.account_id}" data-user="${esc(c.user_id)}"></td>
    </tr>`
    )
    .join("");
}
["#contact-account", "#contact-label"].forEach((s) => $(s).addEventListener("change", run(loadContacts)));
$("#contact-q").addEventListener("input", () => {
  clearTimeout(loadContacts.timer);
  loadContacts.timer = setTimeout(run(loadContacts), 300);
});
$("#contact-rows").addEventListener(
  "change",
  run(async (e) => {
    const { account, user } = e.target.dataset;
    await api("POST", "/api/opt-outs", { account_id: Number(account), user_id: user, opted_out: !e.target.checked });
    toast(e.target.checked ? "Đã cho phép nhận tin" : "Đã chặn gửi tin cho người này");
  })
);

// ------------------------------------------------------------- logs
async function loadLogs() {
  const rows = await api("GET", "/api/logs");
  $("#log-rows").innerHTML = rows
    .map(
      (l) => `<tr><td>${fmtTime(l.created_at)}</td><td>${esc(l.account_name)}</td><td>${esc(l.contact_name || l.user_id)}</td>
      <td>${l.direction === "out" ? "→ gửi" : "← nhận"}</td><td class="content">${esc(l.content)}</td>
      <td>${badge(l.status)} <span class="muted">${esc(l.error)}</span></td></tr>`
    )
    .join("");
}
$("#btn-refresh-logs").addEventListener("click", run(loadLogs));

// ------------------------------------------------------------- inbox
let openThread = null; // { account_id, user_id }
let inboxAccount = null; // hộp thư đang xem của nick nào

// Hàng tab: mỗi nick một hộp thư riêng, kèm số cuộc chat chưa đọc.
async function renderInboxAccounts() {
  accounts = await api("GET", "/api/accounts");
  const waiting = await api("GET", "/api/inbox?filter=waiting");
  if (!accounts.some((a) => a.id === inboxAccount)) inboxAccount = accounts[0]?.id ?? null;
  $("#inbox-accounts").innerHTML = accounts
    .map((a) => {
      const n = waiting.filter((t) => t.account_id === a.id).length;
      return `<button class="${a.id === inboxAccount ? "active" : ""}" data-id="${a.id}" title="Số khách đang chờ trả lời">${esc(a.name)}${n ? ` <span class="count">${n}</span>` : ""}</button>`;
    })
    .join("");
}

async function loadInbox() {
  await renderInboxAccounts();
  if (openThread && openThread.account_id !== inboxAccount) {
    openThread = null;
    $("#chat-head").className = "chat-head muted";
    $("#chat-head").textContent = "Chọn 1 cuộc chat bên trái";
    $("#chat-body").innerHTML = "";
    $("#chat-form").hidden = true;
    $("#quick-replies").hidden = true;
  }
  const params = new URLSearchParams({ filter: $("#inbox-filter").value });
  if (inboxAccount) params.set("account_id", inboxAccount);
  const threads = await api("GET", `/api/inbox?${params}`);
  const isOpen = (t) => openThread?.user_id === t.user_id && openThread?.account_id === t.account_id;
  $("#thread-list").innerHTML =
    threads
      .map(
        (t) => `<div class="thread ${t.unread ? "unread" : ""} ${isOpen(t) ? "active" : ""}" data-account="${t.account_id}" data-user="${esc(t.user_id)}">
        <img class="avatar" src="${esc(t.avatar)}" alt="" onerror="this.style.visibility='hidden'">
        <div class="thread-main">
          <div class="thread-top"><b>${esc(t.name)}${t.waiting ? `<span class="wait">chờ ${waitAge(t.last_human_at)}</span>` : ""}</b><span class="muted">${fmtTime(t.last_at)}</span></div>
          ${t.ref ? `<span class="badge">${esc(t.ref)}</span> ` : ""}<span class="muted">${t.last_dir === "out" ? "Bạn: " : ""}${esc((t.last_text || "").slice(0, 60))}</span>
        </div></div>`
      )
      .join("") || `<div class="empty">${$("#inbox-filter").value === "waiting" ? "Không còn khách nào đang chờ trả lời." : "Chưa có khách nào trả lời."}</div>`;
  if (openThread) await loadChat();
  await updateUnread();
}

async function updateUnread() {
  const all = await api("GET", "/api/inbox?filter=replied");
  const n = all.filter((t) => t.unread).length;
  const el = $("#inbox-unread");
  el.textContent = n;
  el.hidden = !n;
}

// Hiện tin đính kèm: ảnh/nhãn dán xem trực tiếp, ghi âm/video phát được, tệp/liên kết bấm mở.
function attachHtml(a, label) {
  const u = esc(a.url || ""), link = (inner) => (u ? `<a href="${u}" target="_blank" rel="noopener noreferrer">${inner}</a>` : inner);
  const kb = a.size ? ` (${a.size > 1048576 ? (a.size / 1048576).toFixed(1) + " MB" : Math.ceil(a.size / 1024) + " KB"})` : "";
  if ((a.kind === "image" || a.kind === "sticker") && u)
    return link(`<img class="att-img ${a.kind}" src="${u}" referrerpolicy="no-referrer" alt="${esc(label)}" onerror="this.replaceWith(document.createTextNode('${esc(label)} (ảnh không tải được)'))">`);
  if (a.kind === "voice" && u) return `<audio controls preload="none" src="${u}"></audio>`;
  if (a.kind === "video" && u) return `<video class="att-img" controls preload="none" src="${u}" poster="${esc(a.thumb || "")}"></video>`;
  if (u) return link(`📎 ${esc(a.title || label)}${kb}`);
  return esc(label);
}

async function loadChat() {
  const { account_id, user_id } = openThread;
  const t = await api("GET", `/api/inbox/${account_id}/${encodeURIComponent(user_id)}`);
  $("#chat-head").classList.remove("muted");
  const nick = accounts.find((a) => a.id === account_id)?.name;
  $("#chat-head").innerHTML = `<b>${esc(t.name || user_id)}</b>${nick ? ` <span class="badge">trả lời bằng nick ${esc(nick)}</span>` : ""} ${t.ref ? `<span class="badge">${esc(t.ref)}</span>` : ""}
    ${t.opted_out ? `<span class="badge opted_out">Khách đã từ chối nhận tin</span>` : ""}
    <button id="btn-thread-done" type="button" style="float:right;font-size:12px" title="Bỏ cuộc chat này khỏi danh sách đang chờ (không cần trả lời)">Đánh dấu đã xử lý</button>`;
  const body = $("#chat-body");
  body.innerHTML = t.messages
    .map(
      (m) => `<div class="msg ${m.direction}"><div class="bubble">${m.attach ? attachHtml(m.attach, m.content) : esc(m.content)}</div>
      <div class="meta">${fmtTime(m.created_at)}${m.status === "phone" ? " · từ điện thoại" : ""}${m.status === "error" ? ` · lỗi: ${esc(m.error)}` : ""}</div></div>`
    )
    .join("");
  body.scrollTop = body.scrollHeight;
  $("#chat-form").hidden = false;
  $("#quick-replies").hidden = false;
  const ans = findAuditAnswer(t.messages);
  auditText = ans ? auditResult(ans) : null;
  renderQuickReplies();
}

// Khách chờ bao lâu rồi (tính từ tin chữ mới nhất của khách).
function waitAge(ts) {
  const h = (Date.now() - ts) / 3600e3;
  return h < 1 ? `${Math.max(1, Math.round(h * 60))} phút` : h < 24 ? `${Math.round(h)} giờ` : `${Math.round(h / 24)} ngày`;
}

// Câu trả lời mẫu theo cách bán hàng "khách tự tìm đến": trả lời đúng câu khách hỏi, cho giá trị trước,
// hỏi về tình hình của khách; không xin số điện thoại khi chưa giúp được gì (đang nhắn trên Zalo là đã có số).
// Bấm để chèn vào ô soạn tin, anh sửa chỗ trong [ ] rồi mới gửi.
// Bài kiểm tra OA dạng ảnh (8 câu giống zalominiapp.com/audit), để khách ngại bấm đường dẫn vẫn làm được.
const AUDIT_IMAGES = ["kiem-tra-oa-1.jpg", "kiem-tra-oa-2.jpg", "kiem-tra-oa-3.jpg"];
const AUDIT_SCORES = [[0, 5, 10, 15], [0, 3, 7, 10], [0, 4, 9, 15], [0, 5, 10, 15], [0, 5, 10, 15], [0, 3, 6, 10], [0, 3, 7, 10], [0, 3, 7, 10]];
const AUDIT_ADVICE = [
  "Giao một người phụ trách OA và lên lịch nội dung, gửi tin định kỳ cho khách đã quan tâm.",
  "Đặt mã QR quan tâm OA tại quầy hoặc trên hoá đơn, kèm một ưu đãi nhỏ khi khách quan tâm.",
  "Bật tin ZNS tự động cho 1–2 việc trước: xác nhận đơn và nhắc lịch.",
  "Chia khách thành vài nhóm (khách mới, khách quen, lâu chưa quay lại) và gửi nội dung riêng cho từng nhóm.",
  "Dựng chuỗi chăm sóc sau mua: cảm ơn, hỏi thăm sau vài ngày, mời quay lại.",
  "Đưa danh sách khách từ phần mềm bán hàng hoặc Excel về chung với Zalo OA để gửi đúng người.",
  "Cài trả lời tự động ngoài giờ và quy định thời gian trả lời trong giờ làm việc.",
  "Theo dõi số đơn và số khách quay lại sau mỗi đợt gửi tin Zalo.",
];
// Tìm đáp án khách nhắn kiểu "1B 2A 3C ..." (đủ 8 câu) trong các tin gần nhất của khách.
function findAuditAnswer(messages) {
  for (const m of [...messages].reverse()) {
    if (m.direction !== "in" || m.attach) continue;
    const ans = {};
    for (const [, n, c] of String(m.content).matchAll(/\b([1-8])\s*[.:\-)]?\s*([a-dA-D])\b/g)) ans[n] = c.toUpperCase();
    if (Object.keys(ans).length === 8) return ans;
  }
  return null;
}
function auditResult(ans) {
  const pts = AUDIT_SCORES.map((s, i) => s["ABCD".indexOf(ans[i + 1])]);
  const score = pts.reduce((a, b) => a + b, 0);
  const level = score >= 70 ? "Tốt, đang khai thác hiệu quả" : score >= 40 ? "Trung bình, còn nhiều chỗ chưa khai thác" : "Yếu, đang bỏ phí kênh Zalo";
  // 3 việc nên làm trước: những câu bị trừ nhiều điểm nhất.
  const weak = pts.map((p, i) => ({ i, lost: AUDIT_SCORES[i][3] - p })).filter((x) => x.lost > 0).sort((a, b) => b.lost - a.lost).slice(0, 3);
  const todo = weak.map((x, k) => `${k + 1}. ${AUDIT_ADVICE[x.i]}`).join("\n");
  return {
    score,
    text: `Dạ em đã chấm bài của anh/chị: Zalo OA bên mình đạt ${score}/100, mức ${level}.\n\n${todo ? `3 việc em gợi ý làm trước:\n${todo}\n\n` : ""}Anh/chị muốn em nói kỹ hơn việc nào trước ạ?`,
  };
}

const QUICK_REPLIES = [
  ["Gửi mẫu", "Dạ em gửi anh/chị mẫu ạ. Đây là tin Zalo gửi tự động cho khách của [ngành]: [mô tả ngắn mẫu]. Khách bấm là xem và làm tiếp được ngay trong Zalo.\nHiện bên mình đang [làm việc này] bằng cách nào ạ?"],
  ["Đã có OA (gửi bài kiểm tra)", "Dạ vâng ạ. Em gửi anh/chị bài tự kiểm tra Zalo OA miễn phí trong 3 ảnh dưới, không cần mở đường dẫn nào. Anh/chị chọn A, B, C hoặc D cho 8 câu rồi nhắn lại một dòng, ví dụ: 1B 2A 3C 4B 5A 6C 7B 8A. Em chấm điểm và gửi lại 3 việc nên làm trước cho OA của mình ạ.", AUDIT_IMAGES],
  ["Chưa có OA", "Dạ vâng ạ. Mở Zalo OA cho doanh nghiệp mất khoảng 1–2 ngày, bên em hỗ trợ xác minh. Em gửi anh/chị mẫu OA của [ngành] để xem trước.\nHiện bên mình đang chăm khách cũ bằng cách nào ạ: Zalo cá nhân, nhóm Zalo hay gọi điện?"],
  ["Hỏi cách làm", "Dạ, ví dụ với [ngành] của mình: khách mua xong được mời quan tâm Zalo OA, sau đó hệ thống tự gửi tin cảm ơn, tích điểm, báo hàng mới hoặc ưu đãi, khách nhắn hỏi luôn trên Zalo. Không cần nhắn tay từng người ạ.\nBên mình đã có Zalo OA chưa ạ?"],
  ["Hỏi giá", "Dạ chi phí tuỳ việc mình muốn chạy tự động. Gói cơ bản (Mini App + tự động hoá tin nhắn) từ khoảng 20 triệu/năm, chưa gồm phí gửi tin trả cho Zalo.\nEm gọi anh/chị khoảng 15 phút để hỏi 2–3 câu rồi báo giá sát nhất được không ạ? Khung giờ nào tiện cho mình ạ?"],
  ["Hẹn gọi", "Dạ em cảm ơn anh/chị. Em gọi lại khoảng [giờ] [ngày] được không ạ? Em hỏi nhanh 2–3 câu để đề xuất đúng việc bên mình cần."],
  ["Không có nhu cầu", "Dạ em cảm ơn anh/chị đã trả lời. Thỉnh thoảng em gửi anh/chị vài mẹo dùng Zalo chăm khách, nếu không tiện anh/chị cứ nhắn em dừng nhé. Chúc bên mình buôn bán thuận lợi ạ."],
  ["Khách CNV phàn nàn", "Dạ em xin lỗi anh/chị vì đã để chờ lâu. Em đã chuyển thông tin cho bộ phận hỗ trợ CNV, trong hôm nay sẽ có người liên hệ trực tiếp. Em theo dõi đến khi xử lý xong ạ."],
];
let pendingImages = []; // ảnh sẽ gửi kèm tin đang soạn (từ câu mẫu có ảnh)
let auditText = null; // kết quả chấm bài kiểm tra OA của cuộc chat đang mở
function renderQuickReplies() {
  const extra = auditText ? `<button type="button" data-audit="1" class="primary">Chấm bài: ${auditText.score}/100</button>` : "";
  const note = pendingImages.length ? `<span class="muted" style="font-size:12px;align-self:center">· kèm ${pendingImages.length} ảnh <a href="#" data-clear-img="1">bỏ ảnh</a></span>` : "";
  $("#quick-replies").innerHTML = extra + QUICK_REPLIES.map(([label, , imgs], i) => `<button type="button" data-i="${i}">${esc(label)}${imgs ? " 🖼" : ""}</button>`).join("") + note;
}
renderQuickReplies();
$("#quick-replies").addEventListener("click", (e) => {
  const input = $("#chat-input");
  if (e.target.closest("[data-clear-img]")) { e.preventDefault(); pendingImages = []; return renderQuickReplies(); }
  if (e.target.closest("[data-audit]")) { input.value = auditText.text; pendingImages = []; renderQuickReplies(); return input.focus(); }
  const b = e.target.closest("button[data-i]");
  if (!b) return;
  pendingImages = QUICK_REPLIES[b.dataset.i][2] || [];
  renderQuickReplies();
  input.value = QUICK_REPLIES[b.dataset.i][1];
  input.focus();
  const at = input.value.indexOf("[");
  if (at >= 0) input.setSelectionRange(at, input.value.indexOf("]", at) + 1); // bôi đen chỗ cần sửa
});

$("#thread-list").addEventListener(
  "click",
  run(async (e) => {
    const el = e.target.closest(".thread");
    if (!el) return;
    openThread = { account_id: Number(el.dataset.account), user_id: el.dataset.user };
    chatFiles = []; // ảnh đang chọn không mang sang cuộc chat khác
    renderChatFiles();
    document.querySelectorAll(".thread").forEach((t) => t.classList.toggle("active", t === el));
    el.classList.remove("unread");
    await loadChat();
    await updateUnread();
  })
);
$("#inbox-filter").addEventListener("change", run(loadInbox));
$("#chat-head").addEventListener(
  "click",
  run(async (e) => {
    if (!e.target.closest("#btn-thread-done") || !openThread) return;
    await api("POST", `/api/inbox/${openThread.account_id}/${encodeURIComponent(openThread.user_id)}/done`);
    toast("Đã bỏ khỏi danh sách đang chờ");
    await loadInbox();
  })
);
$("#inbox-accounts").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-id]");
  if (!b) return;
  inboxAccount = Number(b.dataset.id);
  run(loadInbox)();
});
$("#chat-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    $("#chat-form").requestSubmit();
  }
});
// Ảnh anh tự chọn hoặc dán (Ctrl+V) khi chat tay: xem trước, bấm × để bỏ, gửi cùng tin.
let chatFiles = []; // [{ name, data }] data = data URL
const MAX_IMG = 8 * 1024 * 1024;
function renderChatFiles() {
  const box = $("#chat-files");
  box.hidden = !chatFiles.length;
  box.innerHTML = chatFiles.map((f, i) => `<div class="f"><img src="${f.data}" alt="${esc(f.name)}" title="${esc(f.name)}"><button type="button" data-rm="${i}" title="Bỏ ảnh">×</button></div>`).join("");
}
function addChatFiles(files) {
  for (const file of files) {
    if (!/^image\/(jpeg|png|webp|gif)$/.test(file.type)) { toast(`Bỏ qua ${file.name || "tệp"}: chỉ nhận ảnh jpg, png, webp, gif`); continue; }
    if (file.size > MAX_IMG) { toast(`Bỏ qua ${file.name}: ảnh quá 8 MB`); continue; }
    if (chatFiles.length >= 10) { toast("Tối đa 10 ảnh mỗi lần gửi"); break; }
    const r = new FileReader();
    r.onload = () => { chatFiles.push({ name: file.name || "anh-dan.png", data: r.result }); renderChatFiles(); };
    r.readAsDataURL(file);
  }
}
$("#btn-chat-file").addEventListener("click", () => $("#chat-file").click());
$("#chat-file").addEventListener("change", (e) => { addChatFiles([...e.target.files]); e.target.value = ""; });
$("#chat-files").addEventListener("click", (e) => {
  const b = e.target.closest("[data-rm]");
  if (b) { chatFiles.splice(Number(b.dataset.rm), 1); renderChatFiles(); }
});
$("#chat-input").addEventListener("paste", (e) => {
  const imgs = [...(e.clipboardData?.files || [])].filter((f) => f.type.startsWith("image/"));
  if (imgs.length) { e.preventDefault(); addChatFiles(imgs); }
});

$("#chat-form").addEventListener(
  "submit",
  run(async (e) => {
    e.preventDefault();
    const input = $("#chat-input");
    const text = input.value.trim();
    if ((!text && !chatFiles.length && !pendingImages.length) || !openThread) return;
    input.disabled = true;
    try {
      await api("POST", `/api/inbox/${openThread.account_id}/${encodeURIComponent(openThread.user_id)}`, { text, images: pendingImages, uploads: chatFiles });
      input.value = "";
      chatFiles = [];
      renderChatFiles();
      pendingImages = [];
      await loadChat();
    } finally {
      input.disabled = false;
      input.focus();
    }
  })
);

// ------------------------------------------------------------- realtime
const events = new EventSource(new URL("/api/events", location.origin));
events.addEventListener("qr", (e) => onQrEvent(JSON.parse(e.data)));
let refreshTimer;
const refreshCurrent = () => {
  clearTimeout(refreshTimer);
  refreshTimer = setTimeout(run(() => loaders[currentTab]()), 500);
};
["account", "contacts", "incoming"].forEach((type) => events.addEventListener(type, refreshCurrent));

events.addEventListener("incoming", (e) => {
  const m = JSON.parse(e.data);
  if (m.text && currentTab !== "inbox") toast("Tin mới từ khách — mở tab Hộp thư");
  run(updateUnread)();
});

run(loadAccounts)();
run(updateUnread)();

// ------------------------------------------------------------- autopilot: kịch bản có ảnh (xem và chỉnh sửa)
let apState = null; // bản đang chỉnh trên màn hình
let apDirty = false;
const apImg = (f) => `/api/autopilot/image/${encodeURIComponent(f)}`;
const apHour = (h) => `${Math.floor(h)}h${String(Math.round((h % 1) * 60)).padStart(2, "0")}`;
const apMin = (sec) => Math.round((sec / 60) * 10) / 10;
const clone = (o) => JSON.parse(JSON.stringify(o));

function apMarkDirty() {
  apDirty = true;
  const el = $("#ap-dirty");
  if (el) el.hidden = false;
}

// Danh sách câu chữ chỉnh được: sửa trực tiếp, xoá, thêm.
function apListEditor(arr, hint) {
  const wrap = document.createElement("div");
  const paint = () => {
    wrap.innerHTML = `<div class="ap-edit-list">${arr
      .map((s, i) => `<div class="ap-row"><textarea data-i="${i}">${esc(s)}</textarea><button class="small danger" data-del="${i}" title="Xoá câu này">✕</button></div>`)
      .join("")}</div><button class="small" data-add style="margin-top:6px">+ Thêm câu</button>${hint ? `<div class="muted" style="margin-top:4px">${hint}</div>` : ""}`;
    wrap.querySelectorAll("textarea").forEach((ta) => ta.addEventListener("input", () => { arr[ta.dataset.i] = ta.value; apMarkDirty(); }));
    wrap.querySelectorAll("[data-del]").forEach((b) => (b.onclick = () => { arr.splice(Number(b.dataset.del), 1); apMarkDirty(); paint(); }));
    wrap.querySelector("[data-add]").onclick = () => { arr.push(""); apMarkDirty(); paint(); wrap.querySelectorAll("textarea")[arr.length - 1]?.focus(); };
  };
  paint();
  return wrap;
}

async function apSave() {
  const d = apState;
  const body = {
    compose: d.compose, mix: d.mix, images: d.images,
    audit_prob: d.audit_prob, service_prob: d.service_prob,
  }; // tần suất gửi chỉnh theo từng nick ở tab Tài khoản
  await api("POST", "/api/autopilot/config", body);
  apDirty = false;
  toast("Đã lưu kịch bản. Autopilot dùng nội dung mới từ tin kế tiếp.");
  loadAutopilot();
}

async function loadAutopilot() {
  const el = $("#autopilot-panel");
  const d = await api("GET", "/api/autopilot");
  if (!d) { el.innerHTML = ""; return; }
  apState = clone(d);
  apDirty = false;
  const s = d.status;
  const c = apState.compose;
  c.service_lines = c.service_lines || [];
  el.innerHTML = `
    <div class="card" style="margin-bottom:16px">
      <div class="ap-head">
        <div>
          <div style="font-size:18px;font-weight:700">Autopilot — tự gửi tin mỗi ngày
            <span class="badge ${s.enabled ? "ok" : "failed"}">${s.enabled ? "Đang BẬT" : "Đang TẮT"}</span></div>
          <div class="ap-stats" style="margin-top:6px">
            <span>Hôm nay: <b>${s.sent_today}/${s.cap}</b> tin</span>
            <span>Mỗi tin: <b>1 ảnh bắt buộc</b></span>
          </div>
        </div>
        <button class="${s.enabled ? "danger" : "primary"}" id="ap-toggle">${s.enabled ? "Tắt autopilot" : "Bật autopilot"}</button>
      </div>
      <p class="muted" style="margin:6px 0 0">${esc(d.approved_note || "")}</p>
      <p class="muted" style="margin:4px 0 0">Số tin/ngày, giờ gửi và giãn tin chỉnh theo từng nick ở tab <b>Tài khoản</b>. Mỗi tin được ghép ngẫu nhiên từ các câu bên dưới nên gần như không trùng nhau. Anh sửa trực tiếp các ô chữ, thêm/xoá câu, thêm/xoá ảnh, rồi bấm <b>Lưu thay đổi</b> ở thanh dưới cùng.</p>
      <div class="ap-settings" id="ap-settings"></div>
    </div>
    <div class="ap-section">Kịch bản theo ngành</div>
    <div id="ap-industries"></div>
    <div class="card" id="ap-shared" style="margin-bottom:16px"><h3 style="margin:0 0 4px">Câu dùng chung cho mọi ngành</h3>
      <div class="muted">Trong câu có thể dùng <b>{n}</b> (tên doanh nghiệp) và <b>{desc}</b> (mô tả ảnh).</div></div>
    <div class="ap-savebar"><span><span class="ap-dirty" id="ap-dirty" hidden>Có thay đổi chưa lưu</span><span class="muted" id="ap-clean"> Đang dùng bản đã lưu</span></span>
      <span><button id="ap-revert">Hoàn tác</button> <button class="primary" id="ap-save">Lưu thay đổi</button></span></div>`;

  $("#ap-toggle").onclick = run(async () => {
    await api("POST", "/api/autopilot/toggle", { enabled: !s.enabled });
    toast(s.enabled ? "Đã tắt autopilot" : "Đã bật autopilot");
    loadAutopilot();
  });
  $("#ap-save").onclick = run(apSave);
  $("#ap-revert").onclick = run(async () => { await loadAutopilot(); toast("Đã hoàn tác về bản đã lưu"); });

  // Cài đặt chung (tần suất gửi đã chuyển sang từng nick ở tab Tài khoản)
  const st = $("#ap-settings");
  const lab = document.createElement("label");
  lab.innerHTML = `Tỉ lệ tin có link kiểm tra OA (%)<input type="number" step="5" min="0" max="100" value="${Math.round(apState.audit_prob * 100)}">`;
  lab.querySelector("input").addEventListener("input", (e) => { apState.audit_prob = Number(e.target.value) / 100; apMarkDirty(); });
  st.appendChild(lab);
  const lab2 = document.createElement("label");
  lab2.innerHTML = `Tỉ lệ tin có dòng giới thiệu gói vận hành (%)<input type="number" step="5" min="0" max="100" value="${Math.round((apState.service_prob || 0) * 100)}">`;
  lab2.querySelector("input").addEventListener("input", (e) => { apState.service_prob = Number(e.target.value) / 100; apMarkDirty(); });
  st.appendChild(lab2);

  // Từng ngành
  const wrap = $("#ap-industries");
  for (const industry of Object.keys(apState.mix)) {
    const imgs = apState.images[industry];
    const box = document.createElement("div");
    box.className = "card ap-industry";
    box.innerHTML = `
      <div>
        <h3>${esc(industry)}</h3>
        <div class="ap-quota">Số tin mỗi ngày: <input type="number" min="0" max="50" value="${apState.mix[industry]}" data-quota></div>
        <div class="ap-label" style="margin-top:12px">Ảnh minh hoạ của ngành (${imgs.length}) — bấm ảnh để xem tin đi kèm</div>
        <div class="ap-gallery" data-gallery></div>
        <div class="ap-label" style="margin-top:14px">Câu mở đầu riêng của ngành (${c.openers[industry].length})</div>
        <div data-openers></div>
      </div>
      <div>
        <div class="ap-chat" data-preview></div>
        <button class="small" data-more style="margin-top:8px">Tạo mẫu khác</button>
        <div class="muted" style="margin-top:6px">Xem trước theo bản đã lưu. Sửa xong bấm Lưu thay đổi rồi bấm “Tạo mẫu khác”.</div>
      </div>`;
    wrap.appendChild(box);
    box.querySelector("[data-quota]").addEventListener("input", (e) => { apState.mix[industry] = Number(e.target.value); apMarkDirty(); });
    box.querySelector("[data-openers]").appendChild(apListEditor(c.openers[industry], "Dùng {n} cho tên doanh nghiệp."));

    const show = run(async (file) => {
      const p = await api("GET", `/api/autopilot/preview?industry=${encodeURIComponent(industry)}${file ? `&image=${encodeURIComponent(file)}` : ""}`);
      box.querySelectorAll(".ap-thumb").forEach((t) => t.classList.toggle("sel", t.dataset.file === p.image));
      box.querySelector("[data-preview]").innerHTML = `
        <div class="ap-label">Lời mời kết bạn (gửi trước, ≤150 ký tự)</div>
        <div class="ap-bubble note">${esc(p.friend_note)}</div>
        <div class="ap-label">Tin nhắn kèm ảnh</div>
        <div class="ap-bubble"><img src="${apImg(p.image)}" alt="">${esc(p.message)}</div>
        <div class="muted">“Tên Doanh Nghiệp” sẽ được thay bằng tên khách thật.</div>`;
    });
    const paintGallery = () => {
      const g = box.querySelector("[data-gallery]");
      g.innerHTML = imgs.map((i, k) => `
        <div class="ap-thumb" data-file="${esc(i.file)}">
          <button class="x" data-rm="${k}" title="Bỏ ảnh này khỏi ngành">✕</button>
          <img loading="lazy" src="${apImg(i.file)}" alt="">
          <input value="${esc(i.desc)}" data-desc="${k}" title="Mô tả ảnh (dùng trong câu giới thiệu)">
        </div>`).join("") + `<button class="ap-add" data-up>+ Thêm ảnh<br>(.jpg / .png)</button><input type="file" accept="image/jpeg,image/png" hidden data-file>`;
      g.querySelectorAll(".ap-thumb").forEach((t) => (t.onclick = (e) => { if (e.target.tagName !== "INPUT" && !e.target.dataset.rm) show(t.dataset.file); }));
      g.querySelectorAll("[data-desc]").forEach((inp) => inp.addEventListener("input", () => { imgs[inp.dataset.desc].desc = inp.value; apMarkDirty(); }));
      g.querySelectorAll("[data-rm]").forEach((b) => (b.onclick = () => {
        if (imgs.length <= 1 && apState.mix[industry] > 0) return toast("Mỗi ngành cần ít nhất 1 ảnh");
        imgs.splice(Number(b.dataset.rm), 1); apMarkDirty(); paintGallery();
      }));
      const fi = g.querySelector("[data-file]");
      g.querySelector("[data-up]").onclick = () => fi.click();
      fi.onchange = run(async () => {
        const f = fi.files[0];
        if (!f) return;
        const desc = prompt("Mô tả ngắn cho ảnh này (dùng trong câu “Em gửi kèm ảnh minh hoạ…”). Ví dụ: đặt bàn trực tiếp trên Zalo", "");
        if (!desc) return;
        const data = await new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(f); });
        const out = await api("POST", "/api/autopilot/image", { industry, desc, name: f.name, data });
        imgs.push({ file: out.file, desc: out.desc });
        toast("Đã thêm ảnh");
        paintGallery();
        show(out.file);
      });
    };
    paintGallery();
    box.querySelector("[data-more]").onclick = () => show(null);
    show(imgs[0]?.file ?? null);
  }

  // Câu dùng chung
  const shared = $("#ap-shared");
  for (const [key, label] of [["greetings", "Lời chào"], ["image_lines", "Câu giới thiệu ảnh"], ["audit_lines", "Dòng mời kiểm tra Zalo OA (chèn ngẫu nhiên)"], ["service_lines", "Dòng giới thiệu gói Vận hành Mini App 5tr/10tr (chèn ngẫu nhiên)"], ["closings", "Câu kết"], ["friend_notes", "Ghi chú lời mời kết bạn (tối đa 130 ký tự mỗi câu)"]]) {
    const h = document.createElement("div");
    h.className = "ap-label";
    h.style.marginTop = "16px";
    h.textContent = `${label} (${c[key].length})`;
    shared.appendChild(h);
    shared.appendChild(apListEditor(c[key]));
  }
}

// ── Cảnh báo của chế độ gửi tự động (hết khách, nick bị dừng, thiếu ảnh, tổng kết ngày) ──
async function loadAlerts() {
  const box = $("#alerts");
  let list = [];
  try { list = await api("GET", "/api/autopilot/alerts"); } catch { return; }
  const open = list.filter((a) => !a.seen);
  box.hidden = !open.length;
  if (!open.length) { box.innerHTML = ""; return; }
  const when = (t) => new Date(t).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" });
  box.innerHTML = open.slice(0, 5).map((a) => `
    <div class="alert alert-${a.level === "info" ? "info" : "warn"}">
      <div class="alert-text"><b>${esc(when(a.at))}</b> ${esc(a.text).replace(/\n/g, "<br>")}</div>
      <button class="small" data-alert="${a.id}">Đã xem</button>
    </div>`).join("") + (open.length > 1 ? `<div class="alert-all"><button class="small" data-alert="all">Đã xem tất cả (${open.length})</button></div>` : "");
}
$("#alerts").addEventListener("click", run(async (e) => {
  const id = e.target.dataset.alert;
  if (!id) return;
  await api("POST", "/api/autopilot/alerts/seen", id === "all" ? {} : { id: Number(id) });
  loadAlerts();
}));
loadAlerts();
setInterval(loadAlerts, 60_000);
