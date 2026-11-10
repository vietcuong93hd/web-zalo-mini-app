const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const fmtTime = (ts) => (ts ? new Date(ts).toLocaleString("vi-VN") : "");

const STATUS_TEXT = {
  online: "Online", connecting: "Đang kết nối", offline: "Mất kết nối", expired: "Hết phiên – cần quét lại QR",
  kicked: "Đang mở Zalo Web nơi khác", logged_out: "Đã đăng xuất",
  draft: "Nháp", running: "Đang chạy", paused: "Tạm dừng", completed: "Hoàn thành",
  pending: "Chờ gửi", done: "Đã gửi hết", replied: "Đã trả lời", opted_out: "Từ chối nhận", failed: "Lỗi",
  ok: "Thành công", error: "Lỗi",
  sent: "Đã gửi lời mời", accepted: "Đã đồng ý", already_friend: "Đã là bạn", requested: "Đã mời trước đó",
  no_zalo: "Không dùng Zalo", blocked: "Bị chặn",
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
const loaders = { inbox: loadInbox, accounts: loadAccounts, contacts: loadContacts, friends: loadFriends, campaigns: loadCampaigns, logs: loadLogs };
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

async function loadAccounts() {
  accounts = await api("GET", "/api/accounts");
  const list = $("#account-list");
  if (!accounts.length) {
    list.innerHTML = `<div class="empty">Chưa có tài khoản nào. Bấm "Thêm tài khoản" và quét QR bằng app Zalo.</div>`;
    return;
  }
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
        <div><b>${a.sent_today}/${a.daily_limit}</b>tin hôm nay</div>
        <div><b>${a.friends_today}/${a.friend_daily_limit}</b>kết bạn hôm nay</div>
      </div>
      <div class="row">
        <label>Giới hạn tin/ngày <input type="number" min="0" value="${a.daily_limit}" data-act="limit" data-field="daily_limit"></label>
        <label>Kết bạn/ngày <input type="number" min="0" value="${a.friend_daily_limit}" data-act="limit" data-field="friend_daily_limit"></label>
      </div>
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

$("#account-list").addEventListener(
  "click",
  run(async (e) => {
    const act = e.target.dataset.act;
    const id = e.target.closest(".card")?.dataset.id;
    if (!id || !act || act === "limit") return;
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
$("#account-list").addEventListener(
  "change",
  run(async (e) => {
    if (e.target.dataset.act !== "limit") return;
    await api("PATCH", `/api/accounts/${e.target.closest(".card").dataset.id}`, { [e.target.dataset.field]: Number(e.target.value) });
    toast("Đã lưu giới hạn");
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

// ------------------------------------------------------------- phone lists & add-friend
function showDetail(title, headers, rows) {
  $("#detail-title").textContent = title;
  $("#detail-head").innerHTML = `<tr>${headers.map((h) => `<th>${esc(h)}</th>`).join("")}</tr>`;
  $("#detail-rows").innerHTML = rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("");
  $("#detail-dialog").showModal();
}
$("#detail-close").addEventListener("click", () => $("#detail-dialog").close());

// Trade-fair calendar (static data in events.json).
let fairEvents = null;
async function renderCalendar() {
  if (!fairEvents) fairEvents = await fetch(new URL("/events.json", location.origin)).then((r) => r.json()).catch(() => []);
  const DAY = 86400000;
  const today = new Date().setHours(0, 0, 0, 0);
  const fmt = (d) => new Date(d).toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric" });
  const rows = fairEvents.map((ev) => {
    const start = new Date(ev.start).getTime();
    const end = new Date(ev.end || ev.start).getTime();
    const weeks = Math.floor((start - today) / (7 * DAY));
    let phase;
    if (end < today) phase = end > today - 30 * DAY ? ["window", "Chăm sóc sau hội chợ"] : ["", "Đã qua"];
    else if (start <= today) phase = ["late", "Đang diễn ra – đi booth"];
    else if (weeks < 3) phase = ["late", `Còn ${Math.ceil((start - today) / DAY)} ngày – đi booth`];
    else if (weeks <= 8) phase = ["window", `Chạm ngay (còn ${weeks} tuần)`];
    else phase = ["early", `Chạm từ ${fmt(start - 56 * DAY)}`];
    return { ev, end, phase };
  });
  $("#event-calendar").innerHTML = `<table><thead><tr><th>Sự kiện</th><th>Ngày</th><th>Nơi</th><th>Ngành</th><th>Ưu tiên</th><th>Nên làm</th><th>Ghi chú</th></tr></thead><tbody>${rows
    .map(
      ({ ev, end, phase }) => `<tr class="${end < today - 30 * DAY ? "past" : ""}">
      <td><b>${esc(ev.name)}</b></td><td>${fmt(ev.start)}${ev.end && ev.end !== ev.start ? ` – ${fmt(ev.end)}` : ""}</td>
      <td>${esc(ev.venue)}</td><td>${esc(ev.industry)}</td><td>${"⭐".repeat(ev.priority || 1)}</td>
      <td><span class="badge ${phase[0]}">${esc(phase[1])}</span></td><td class="muted">${esc(ev.note)}</td></tr>`
    )
    .join("")}</tbody></table>`;
}

// Template library (built-in trade-fair scripts + saved templates).
const templateCache = {};
async function fillTemplateSelect(select, kind) {
  templateCache[kind] = await api("GET", `/api/templates?kind=${kind}`);
  select.innerHTML =
    `<option value="">— Tự soạn —</option>` + templateCache[kind].map((t) => `<option value="${t.id}">${esc(t.name)}</option>`).join("");
}

async function loadFriends() {
  renderCalendar();
  const [lists, jobs] = await Promise.all([api("GET", "/api/phone-lists"), api("GET", "/api/friend-jobs")]);
  $("#phone-lists").innerHTML = lists.length
    ? `<table><thead><tr><th>Danh sách</th><th>Số SĐT</th><th>Ngày tải lên</th><th></th></tr></thead><tbody>${lists
        .map(
          (l) => `<tr data-id="${l.id}"><td>${esc(l.name)}</td><td>${l.lead_count}</td><td>${fmtTime(l.created_at)}</td>
          <td><button class="small" data-act="view">Xem</button> <button class="small danger" data-act="delete">Xoá</button></td></tr>`
        )
        .join("")}</tbody></table>`
    : `<div class="empty">Chưa có danh sách nào. Tải lên file Excel/CSV có cột SĐT.</div>`;

  $("#friend-jobs").innerHTML = jobs.length
    ? jobs
        .map((j) => {
          const pct = j.total ? Math.round(((j.total - j.pending) / j.total) * 100) : 0;
          const toggle =
            j.status === "running"
              ? `<button class="small" data-act="paused">Tạm dừng</button>`
              : j.status !== "completed"
                ? `<button class="small primary" data-act="running">${j.status === "draft" ? "Bắt đầu" : "Tiếp tục"}</button>`
                : "";
          return `<div class="campaign" data-id="${j.id}">
          <div class="campaign-head">
            <div><h3>${esc(j.name)}</h3><span class="muted">Danh sách: ${esc(j.list_name || "(đã xoá)")} · chạy ${j.settings.hour_start}h–${j.settings.hour_end}h</span></div>
            <div>${badge(j.status)}</div>
          </div>
          <div class="progress"><div style="width:${pct}%"></div></div>
          <div class="muted">${j.total} SĐT · chờ ${j.pending} · đã gửi lời mời ${j.sent} · <b>đồng ý ${j.accepted}</b> · đã là bạn/đã mời ${j.existing} · không dùng Zalo ${j.no_zalo} · lỗi ${j.failed}</div>
          <div class="actions">${toggle}
            <button class="small" data-act="detail">Chi tiết</button>
            <button class="small danger" data-act="delete">Xoá</button>
          </div>
        </div>`;
        })
        .join("")
    : `<div class="empty">Chưa có chiến dịch kết bạn.</div>`;
}

$("#phone-lists").addEventListener(
  "click",
  run(async (e) => {
    const act = e.target.dataset.act;
    const row = e.target.closest("tr[data-id]");
    if (!act || !row) return;
    if (act === "view") {
      const leads = await api("GET", `/api/phone-lists/${row.dataset.id}/leads`);
      return showDetail(
        row.cells[0].textContent,
        ["SĐT", "Tên", "Brand", "Sự kiện", "Ngành", "Ghi chú", "Trạng thái kết bạn"],
        leads.map((l) => [esc(l.phone), esc(l.name), esc(l.brand), esc(l.event), esc(l.industry), esc(l.note), l.status ? badge(l.status) : ""])
      );
    }
    if (act === "delete" && confirm("Xoá danh sách này?")) await api("DELETE", `/api/phone-lists/${row.dataset.id}`);
    loadFriends();
  })
);

$("#friend-jobs").addEventListener(
  "click",
  run(async (e) => {
    const act = e.target.dataset.act;
    const card = e.target.closest(".campaign");
    if (!act || !card) return;
    const id = card.dataset.id;
    if (act === "running" || act === "paused") await api("POST", `/api/friend-jobs/${id}/status`, { status: act });
    if (act === "delete" && confirm("Xoá chiến dịch kết bạn này?")) await api("DELETE", `/api/friend-jobs/${id}`);
    if (act === "detail") {
      const rows = await api("GET", `/api/friend-jobs/${id}/requests`);
      return showDetail(
        card.querySelector("h3").textContent,
        ["SĐT", "Tên", "Tài khoản", "Trạng thái", "Thời gian", "Lỗi"],
        rows.map((r) => [esc(r.phone), esc(r.name), esc(r.account_name), badge(r.status), fmtTime(r.processed_at), `<span class="muted">${esc(r.error)}</span>`])
      );
    }
    loadFriends();
  })
);

// Upload: parse Excel/CSV in the browser with SheetJS (loaded on first use).
let uploadRows = [];
function loadSheetJS() {
  if (window.XLSX) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://cdn.sheetjs.com/xlsx-0.20.3/package/dist/xlsx.full.min.js";
    script.onload = resolve;
    script.onerror = () => reject(new Error("Không tải được thư viện đọc Excel (cần Internet)"));
    document.head.appendChild(script);
  });
}

const stripMarks = (t) => String(t ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/gi, "d").toLowerCase().trim();
const looksLikePhone = (v) => /^\+?\d[\d\s.\-]{7,13}$/.test(String(v ?? "").trim());

/** Turns a 2D array (rows of cells) into [{phone, name, note}], detecting the header row and columns. */
function rowsFromTable(table) {
  table = table.filter((r) => r.some((c) => String(c ?? "").trim()));
  if (!table.length) return [];
  const header = table[0].map(stripMarks);
  let phoneCol = header.findIndex((h) => /(sdt|so dien thoai|dien thoai|phone|mobile|so dt)/.test(h));
  let brandCol = header.findIndex((h) => /(brand|thuong hieu|cong ty|doanh nghiep|nhan hang)/.test(h));
  let eventCol = header.findIndex((h) => /(su kien|hoi cho|trien lam|event)/.test(h));
  let industryCol = header.findIndex((h) => /(nganh|industry)/.test(h));
  let nameCol = header.findIndex(
    (h, i) => ![brandCol, eventCol, industryCol].includes(i) && /(ho ten|ho va ten|^ten|name|lien he|khach hang)/.test(h)
  );
  let noteCol = header.findIndex((h) => /(ghi chu|note)/.test(h));
  const hasHeader = phoneCol >= 0;
  const body = hasHeader ? table.slice(1) : table;
  if (!hasHeader) {
    const width = Math.max(...body.map((r) => r.length));
    const cols = [...Array(width).keys()];
    const score = (i) => body.filter((r) => looksLikePhone(r[i])).length;
    phoneCol = cols.sort((a, b) => score(b) - score(a))[0];
    nameCol = cols.find((i) => i !== phoneCol && body.some((r) => /[a-zA-ZÀ-ỹ]/.test(String(r[i] ?? "")))) ?? -1;
    noteCol = brandCol = eventCol = industryCol = -1;
  }
  const cell = (r, i) => (i >= 0 ? String(r[i] ?? "").trim() : "");
  return body.map((r) => ({
    phone: String(r[phoneCol] ?? "").trim(),
    name: nameCol >= 0 ? String(r[nameCol] ?? "").trim() : "",
    note: noteCol >= 0 ? String(r[noteCol] ?? "").trim() : "",
    brand: cell(r, brandCol),
    event: cell(r, eventCol),
    industry: cell(r, industryCol),
  }));
}

function showUploadPreview() {
  const valid = uploadRows.filter((r) => looksLikePhone(r.phone));
  $("#upload-summary").textContent = uploadRows.length
    ? `Đọc được ${uploadRows.length} dòng, ${valid.length} dòng có SĐT hợp lệ. Xem trước 20 dòng đầu:`
    : "";
  $("#upload-preview").innerHTML = uploadRows.length
    ? `<table><thead><tr><th>SĐT</th><th>Tên</th><th>Brand</th><th>Sự kiện</th><th>Ngành</th><th>Ghi chú</th></tr></thead><tbody>${uploadRows
        .slice(0, 20)
        .map((r) => `<tr><td>${esc(r.phone)}${looksLikePhone(r.phone) ? "" : " ⚠️"}</td><td>${esc(r.name)}</td><td>${esc(r.brand)}</td><td>${esc(r.event)}</td><td>${esc(r.industry)}</td><td>${esc(r.note)}</td></tr>`)
        .join("")}</tbody></table>`
    : "";
}

$("#btn-upload-list").addEventListener("click", () => {
  $("#upload-form").reset();
  uploadRows = [];
  showUploadPreview();
  $("#upload-dialog").showModal();
});
$("#upload-cancel").addEventListener("click", () => $("#upload-dialog").close());
$("#upload-file").addEventListener(
  "change",
  run(async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    await loadSheetJS();
    // raw: false keeps cells as displayed text (Excel may store phone numbers as numbers).
    const wb = XLSX.read(await file.arrayBuffer());
    const table = XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]], { header: 1, raw: false, defval: "" });
    uploadRows = rowsFromTable(table);
    const nameInput = $("#upload-form").elements.name;
    if (!nameInput.value) nameInput.value = file.name.replace(/\.[^.]+$/, "");
    showUploadPreview();
  })
);
$("#upload-paste").addEventListener("input", (e) => {
  uploadRows = rowsFromTable(e.target.value.split(/\r?\n/).map((line) => line.split(/\t|,|;/)));
  showUploadPreview();
});
$("#upload-form").addEventListener(
  "submit",
  run(async (e) => {
    e.preventDefault();
    if (!uploadRows.length) throw new Error("Chưa có dữ liệu. Chọn file hoặc dán danh sách.");
    const res = await api("POST", "/api/phone-lists", { name: $("#upload-form").elements.name.value, rows: uploadRows });
    $("#upload-dialog").close();
    toast(`Đã lưu ${res.added} SĐT (${res.duplicates} trùng, ${res.invalid} không hợp lệ)`);
    loadFriends();
  })
);

// Friend job editor
const fjForm = $("#friend-job-form");
$("#btn-new-friend-job").addEventListener(
  "click",
  run(async () => {
    const [lists, accs] = await Promise.all([api("GET", "/api/phone-lists"), api("GET", "/api/accounts")]);
    if (!lists.length) throw new Error("Hãy tải lên một danh sách SĐT trước");
    fjForm.reset();
    $("#fj-preview").textContent = "";
    await fillTemplateSelect($("#fj-template"), "friend");
    fjForm.elements.list_id.innerHTML = lists.map((l) => `<option value="${l.id}">${esc(l.name)} (${l.lead_count} SĐT)</option>`).join("");
    $("#fj-accounts").innerHTML =
      accs.map((a) => `<label><input type="checkbox" value="${a.id}" ${a.status === "online" ? "checked" : ""}> ${esc(a.name)} ${badge(a.status)}</label>`).join("") ||
      `<span class="muted">Chưa có tài khoản.</span>`;
    $("#friend-job-dialog").showModal();
  })
);
$("#fj-cancel").addEventListener("click", () => $("#friend-job-dialog").close());
$("#fj-template").addEventListener("change", (e) => {
  const t = templateCache.friend?.find((x) => String(x.id) === e.target.value);
  if (t) fjForm.elements.message.value = t.content;
});
$("#fj-preview-btn").addEventListener(
  "click",
  run(async () => {
    const { text, length } = await api("POST", "/api/friend-jobs/preview", {
      list_id: Number(fjForm.elements.list_id.value),
      account_ids: [...fjForm.querySelectorAll("#fj-accounts input:checked")].map((i) => Number(i.value)),
      message: fjForm.elements.message.value,
    });
    $("#fj-preview").textContent = `Ví dụ với người đầu tiên trong danh sách (${length}/150 ký tự${length > 150 ? " – quá dài, phần cuối sẽ bị cắt, nên rút gọn" : ""}):\n\n${text}`;
  })
);
fjForm.addEventListener(
  "submit",
  run(async (e) => {
    e.preventDefault();
    const f = new FormData(fjForm);
    const res = await api("POST", "/api/friend-jobs", {
      name: f.get("name"),
      list_id: Number(f.get("list_id")),
      account_ids: [...fjForm.querySelectorAll("#fj-accounts input:checked")].map((i) => Number(i.value)),
      message: f.get("message"),
      settings: {
        delay_min: Number(f.get("delay_min")),
        delay_max: Number(f.get("delay_max")),
        hour_start: Number(f.get("hour_start")),
        hour_end: Number(f.get("hour_end")),
      },
    });
    $("#friend-job-dialog").close();
    toast(`Đã tạo: ${res.queued} SĐT chờ kết bạn${res.skipped ? `, bỏ qua ${res.skipped} số đã là bạn` : ""}. Bấm "Bắt đầu" để chạy.`);
    loadFriends();
  })
);

// ------------------------------------------------------------- campaigns
async function loadCampaigns() {
  run(loadAutopilot)();
  const list = await api("GET", "/api/campaigns");
  const el = $("#campaign-list");
  if (!list.length) {
    el.innerHTML = `<div class="empty">Chưa có kịch bản nào.</div>`;
    return;
  }
  el.innerHTML = list
    .map((c) => {
      const finished = c.total - c.pending;
      const pct = c.total ? Math.round((finished / c.total) * 100) : 0;
      const toggle =
        c.status === "running"
          ? `<button class="small" data-act="paused">Tạm dừng</button>`
          : c.status !== "completed"
            ? `<button class="small primary" data-act="running">${c.status === "draft" ? "Bắt đầu" : "Tiếp tục"}</button>`
            : "";
      return `<div class="campaign" data-id="${c.id}">
        <div class="campaign-head">
          <div><h3>${esc(c.name)}</h3><span class="muted">${c.steps.length} bước · bắt đầu ${fmtTime(c.start_at)} · gửi ${c.settings.hour_start}h–${c.settings.hour_end}h</span></div>
          <div>${badge(c.status)}</div>
        </div>
        <div class="progress"><div style="width:${pct}%"></div></div>
        <div class="muted">${c.total} người nhận · ${c.sent} tin đã gửi · chờ ${c.pending} · xong ${c.done} · trả lời ${c.replied} · từ chối ${c.opted_out} · lỗi ${c.failed}</div>
        <div class="actions">${toggle}
          <button class="small" data-act="targets">Chi tiết</button>
          <button class="small danger" data-act="delete">Xoá</button>
        </div>
      </div>`;
    })
    .join("");
}

$("#campaign-list").addEventListener(
  "click",
  run(async (e) => {
    const act = e.target.dataset.act;
    const card = e.target.closest(".campaign");
    if (!act || !card) return;
    const id = card.dataset.id;
    if (act === "running" || act === "paused") await api("POST", `/api/campaigns/${id}/status`, { status: act });
    if (act === "delete" && confirm("Xoá chiến dịch này?")) await api("DELETE", `/api/campaigns/${id}`);
    if (act === "targets") return showTargets(id, card.querySelector("h3").textContent);
    loadCampaigns();
  })
);

async function showTargets(id, name) {
  const rows = await api("GET", `/api/campaigns/${id}/targets`);
  $("#targets-title").textContent = name;
  $("#target-rows").innerHTML = rows
    .map(
      (t) => `<tr><td>${esc(t.name)}</td><td>${esc(t.account_name)}</td><td>${t.step}</td><td>${badge(t.status)}</td>
      <td>${t.status === "pending" ? fmtTime(t.due_at) : ""}</td><td class="muted">${esc(t.last_error)}</td></tr>`
    )
    .join("");
  $("#targets-dialog").showModal();
}
$("#targets-close").addEventListener("click", () => $("#targets-dialog").close());

// Campaign editor
const form = $("#campaign-form");

function addStep(content = "", delay = 24) {
  const wrap = $("#cf-steps");
  const index = wrap.children.length;
  const div = document.createElement("div");
  div.className = "step";
  div.innerHTML = `
    <div class="step-head">
      <strong>${index === 0 ? "Tin đầu tiên" : `Follow-up ${index}`}</strong>
      ${index === 0 ? "" : `<span class="muted">gửi sau <input type="number" min="1" value="${delay}" class="delay"> giờ nếu chưa trả lời</span>
        <button type="button" class="small danger remove">Xoá</button>`}
    </div>
    <textarea class="content" placeholder="{Chào|Xin chào} {ten}, ...">${esc(content)}</textarea>`;
  div.querySelector(".remove")?.addEventListener("click", () => {
    div.remove();
    [...wrap.children].forEach((s, i) => (s.querySelector("strong").textContent = i === 0 ? "Tin đầu tiên" : `Follow-up ${i}`));
  });
  wrap.appendChild(div);
}
$("#cf-add-step").addEventListener("click", () => addStep());
$("#cf-template").addEventListener("change", (e) => {
  const t = templateCache.campaign?.find((x) => String(x.id) === e.target.value);
  if (!t) return;
  $("#cf-steps").innerHTML = "";
  t.content.forEach((step) => addStep(step.content, step.delay_hours || 24));
  $("#cf-template-desc").textContent = t.description || "";
  if (!form.elements.name.value) form.elements.name.value = t.name;
});

function readForm() {
  const f = new FormData(form);
  const startAt = f.get("start_at") ? new Date(f.get("start_at")).getTime() : null;
  return {
    name: f.get("name"),
    account_ids: [...form.querySelectorAll("#cf-accounts input:checked")].map((i) => Number(i.value)),
    label: f.get("label") || null,
    gender: f.get("gender") === "" ? null : Number(f.get("gender")),
    steps: [...form.querySelectorAll(".step")].map((s) => ({
      content: s.querySelector(".content").value,
      delay_hours: Number(s.querySelector(".delay")?.value || 0),
    })),
    settings: {
      delay_min: Number(f.get("delay_min")),
      delay_max: Number(f.get("delay_max")),
      hour_start: Number(f.get("hour_start")),
      hour_end: Number(f.get("hour_end")),
      stop_on_reply: f.get("stop_on_reply") ? 1 : 0,
    },
    start_at: startAt,
  };
}

$("#btn-new-campaign").addEventListener(
  "click",
  run(async () => {
    form.reset();
    $("#cf-steps").innerHTML = "";
    $("#cf-preview").textContent = "";
    addStep();
    $("#cf-template-desc").textContent = "";
    await fillTemplateSelect($("#cf-template"), "campaign");
    accounts = await api("GET", "/api/accounts");
    $("#cf-accounts").innerHTML =
      accounts.map((a) => `<label><input type="checkbox" value="${a.id}" ${a.status === "online" ? "checked" : ""}> ${esc(a.name)} ${badge(a.status)}</label>`).join("") ||
      `<span class="muted">Chưa có tài khoản.</span>`;
    const labelOptions = await fillFilters();
    form.querySelector("[name=label]").innerHTML = `<option value="">Tất cả bạn bè</option>` + labelOptions;
    $("#campaign-dialog").showModal();
  })
);
$("#cf-cancel").addEventListener("click", () => $("#campaign-dialog").close());
$("#cf-preview-btn").addEventListener(
  "click",
  run(async () => {
    const body = readForm();
    if (!body.account_ids.length) throw new Error("Chọn ít nhất 1 tài khoản");
    const { count, samples } = await api("POST", "/api/campaigns/preview", body);
    $("#cf-preview").textContent = `Sẽ gửi tới ${count} người.\n\n` + samples.map((s, i) => `— Bước ${i + 1}:\n${s}`).join("\n\n");
  })
);
form.addEventListener(
  "submit",
  run(async (e) => {
    e.preventDefault();
    await api("POST", "/api/campaigns", readForm());
    $("#campaign-dialog").close();
    toast('Đã lưu kịch bản. Bấm "Bắt đầu" để chạy.');
    loadCampaigns();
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

async function loadInbox() {
  const threads = await api("GET", `/api/inbox?filter=${$("#inbox-filter").value}`);
  const isOpen = (t) => openThread?.user_id === t.user_id && openThread?.account_id === t.account_id;
  $("#thread-list").innerHTML =
    threads
      .map(
        (t) => `<div class="thread ${t.unread ? "unread" : ""} ${isOpen(t) ? "active" : ""}" data-account="${t.account_id}" data-user="${esc(t.user_id)}">
        <img class="avatar" src="${esc(t.avatar)}" alt="" onerror="this.style.visibility='hidden'">
        <div class="thread-main">
          <div class="thread-top"><b>${esc(t.name)}</b><span class="muted">${fmtTime(t.last_at)}</span></div>
          ${t.ref ? `<span class="badge">${esc(t.ref)}</span> ` : ""}<span class="muted">${t.last_dir === "out" ? "Bạn: " : ""}${esc((t.last_text || "").slice(0, 60))}</span>
        </div></div>`
      )
      .join("") || `<div class="empty">Chưa có khách nào trả lời.</div>`;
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

async function loadChat() {
  const { account_id, user_id } = openThread;
  const t = await api("GET", `/api/inbox/${account_id}/${encodeURIComponent(user_id)}`);
  $("#chat-head").classList.remove("muted");
  $("#chat-head").innerHTML = `<b>${esc(t.name || user_id)}</b> ${t.ref ? `<span class="badge">${esc(t.ref)}</span>` : ""}
    ${t.opted_out ? `<span class="badge opted_out">Khách đã từ chối nhận tin</span>` : ""}`;
  const body = $("#chat-body");
  body.innerHTML = t.messages
    .map(
      (m) => `<div class="msg ${m.direction}"><div class="bubble">${esc(m.content)}</div>
      <div class="meta">${fmtTime(m.created_at)}${m.status === "phone" ? " · từ điện thoại" : ""}${m.status === "error" ? ` · lỗi: ${esc(m.error)}` : ""}</div></div>`
    )
    .join("");
  body.scrollTop = body.scrollHeight;
  $("#chat-form").hidden = false;
}

$("#thread-list").addEventListener(
  "click",
  run(async (e) => {
    const el = e.target.closest(".thread");
    if (!el) return;
    openThread = { account_id: Number(el.dataset.account), user_id: el.dataset.user };
    document.querySelectorAll(".thread").forEach((t) => t.classList.toggle("active", t === el));
    el.classList.remove("unread");
    await loadChat();
    await updateUnread();
  })
);
$("#inbox-filter").addEventListener("change", run(loadInbox));
$("#chat-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    $("#chat-form").requestSubmit();
  }
});
$("#chat-form").addEventListener(
  "submit",
  run(async (e) => {
    e.preventDefault();
    const input = $("#chat-input");
    const text = input.value.trim();
    if (!text || !openThread) return;
    input.disabled = true;
    try {
      await api("POST", `/api/inbox/${openThread.account_id}/${encodeURIComponent(openThread.user_id)}`, { text });
      input.value = "";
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
["account", "contacts", "campaign", "progress", "incoming", "friend_job"].forEach((type) => events.addEventListener(type, refreshCurrent));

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
    audit_prob: d.audit_prob, service_prob: d.service_prob, daily_cap: d.daily_cap, start_hour: d.start_hour, end_hour: d.end_hour,
    gap_min_sec: d.gap_min_sec, gap_max_sec: d.gap_max_sec,
    long_pause_every: d.long_pause_every, long_pause_min_sec: d.long_pause_min_sec, long_pause_max_sec: d.long_pause_max_sec,
  };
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
      <p class="muted" style="margin:4px 0 0">Mỗi tin được ghép ngẫu nhiên từ các câu bên dưới nên gần như không trùng nhau. Anh sửa trực tiếp các ô chữ, thêm/xoá câu, thêm/xoá ảnh, rồi bấm <b>Lưu thay đổi</b> ở thanh dưới cùng.</p>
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

  // Cài đặt chung
  const fields = [
    ["daily_cap", "Trần tin mỗi ngày (tối đa 50)", 1, 1],
    ["start_hour", "Bắt đầu gửi (giờ, vd 8.5 = 8h30)", 0.5, 1],
    ["end_hour", "Ngừng gửi (giờ, vd 20.5)", 0.5, 1],
    ["gap_min_sec", "Giãn tin tối thiểu (phút)", 60, 0.1],
    ["gap_max_sec", "Giãn tin tối đa (phút)", 60, 0.1],
    ["long_pause_every", "Nghỉ dài sau mỗi (tin)", 1, 1],
    ["long_pause_min_sec", "Nghỉ dài tối thiểu (phút)", 60, 0.1],
    ["long_pause_max_sec", "Nghỉ dài tối đa (phút)", 60, 0.1],
  ];
  const st = $("#ap-settings");
  for (const [key, label, div, step] of fields) {
    const lab = document.createElement("label");
    lab.innerHTML = `${esc(label)}<input type="number" step="${step}" min="0" value="${apState[key] / div}">`;
    lab.querySelector("input").addEventListener("input", (e) => { apState[key] = Number(e.target.value) * div; apMarkDirty(); });
    st.appendChild(lab);
  }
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
