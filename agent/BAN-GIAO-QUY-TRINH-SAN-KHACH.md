# BÀN GIAO — Quy trình tìm khách, nhắn khách, chat với khách tiềm năng

Tổng hợp ngày 17/12/2026 từ tài liệu `agent/*.md`, mã `zalo-tool/`, cấu hình `zalo-tool/data/autopilot.json`, nhật ký `agent/private/` và bộ nhớ các phiên trước.
Người giao việc: anh Cường (Nguyễn Viết Cường, chữ "Viết"), tư vấn Zalo OA / Zalo Mini App / CNV CDP, chủ zalominiapp.com.

> Đọc kèm, theo thứ tự: `agent/LUAT.md` (luật cứng, thắng mọi thứ) → file này → `agent/KICH-BAN-TUONG-TAC.md` → `agent/KE-HOACH-SAN-KHACH.md`.
> Nếu tài liệu cũ mâu thuẫn với file này, **file này đúng hơn** (tài liệu cũ viết từ 26/10–11/11, nhiều phần đã đổi).

---

## 0. Việc gấp khi nhận bàn giao (tình hình 17/12/2026)

1. **API website đang sập từ 12/12 11h.** `www.zalominiapp.com` trả 404 "Application not found" (Railway), `zalominiapp.com` không phân giải. Mọi lượt săn Facebook từ 12/12 đều dừng ở bước đầu (khoảng 28 lượt), không ghi được `run-end`, nhật ký, thẻ duyệt. Chi tiết ở `agent/private/loi.log`. Việc này anh Cường phải xử lý trên Railway; agent không deploy.
2. **Danh sách khách cho autopilot sắp cạn.** Đã nhắn 4.138 số (09/11–17/12). Còn khoảng **747 số chưa nhắn**: 629 quán F&B lẻ (`khach-maps-fnb-le-1312.csv`) + 118 khách CNV. Tốc độ ~170 tin/ngày (3 nick) → **hết khoảng 21–22/12**. Cần quét Google Maps ngành/tỉnh mới (mục 3.2) và xin anh duyệt nạp trước ngày đó.
3. **So sánh A/B chưa có kết quả.** Mạch A (`a_danh_gia_google`) cần cột `sao`, `danh_gia` nhưng các tệp Maps không có cột này → **mạch A chưa gửi lần nào**. Từ 09/12 chỉ có mạch B của loại `zalominiapp` (209 tin) và 10 mạch `cnv_fnb` (409 tin). Muốn so sánh thật phải xuất lại tệp Maps có số sao/số đánh giá.
4. Loại tin `cnv_megafest_hp` tự hết hạn sau 25/12/2026.
5. Máy: lệnh `python` trỏ vào alias Microsoft Store, dùng `py -3`.

---

## 1. Bức tranh tổng thể

| Kênh | Ai làm | Tự động? | Trạng thái 17/12 |
|---|---|---|---|
| **Zalo cá nhân — tin chào chủ động** | Autopilot trong `zalo-tool` (Node, cổng 3005) | Có, chạy 24/24 theo cấu hình anh duyệt | Đang chạy, 3 nick |
| **Zalo — trả lời khách** | **Anh Cường tự trả lời** trên tab Hộp thư của tool | Không | Đang làm |
| **Facebook — săn lead** | Tác vụ định kỳ Claude `ai-sales-agent` (9, 11, 13, 15, 17h) | Có, nhưng mọi tin gửi ra phải qua thẻ duyệt | Đứng từ 12/12 vì API sập |
| **Lead website** (bài kiểm tra OA, đặt dịch vụ) | Phiên soạn tin chăm sóc → thẻ duyệt, anh tự gửi | Bán tự động | Phụ thuộc API |
| Zalo OA của doanh nghiệp khác | — | **Không làm được** (đã thử 12/11, zca-js không thấy khung chat OA) | Bỏ |

Phễu: **Nguồn khách → tin chào (1 lần/khách) → khách trả lời → trả lời đúng câu hỏi, cho giá trị trước → bài kiểm tra OA / gửi mẫu → hẹn gọi → bàn giao anh Cường chốt.**

---

## 2. Luật không được phá (rút gọn từ LUAT.md + các quyết định sau đó)

- **Không phiên AI nào gửi tin Zalo** (từ 09/11). Zalo chỉ đi qua autopilot. Không chạy `send-one.js`, không soạn thẻ Zalo hàng loạt, không mở `chat.zalo.me` (sẽ đá tool ra khỏi nick).
- **Không tự bật/tắt autopilot, không sửa mẫu tin, tỉ lệ ngành, trần tin trong `autopilot.json` khi anh chưa duyệt.** Đổi mẫu = phải xin duyệt lại. Tăng quá mức hiện tại cũng phải xin.
- Mọi tin/bình luận/bài đăng ra ngoài dưới tên anh hoặc Fanpage → thẻ duyệt (`approval-add`), chỉ gửi khi `approved`, gửi **nguyên văn**. Ngoại lệ: xin vào group Facebook bằng Fanpage (≤ 5 group/ngày, cách ≥ 10 phút); group bắt tick nội quy thì điền sẵn, không bấm Gửi, gom vào một thẻ.
- Không tự đặt `approved` cho thẻ.
- **Bảo mật danh sách khách CNV (Odoo):** không nhắc nguồn này ở nơi công khai, không ghi SĐT đầy đủ ngoài file CSV, chỉ dùng mã `OD-…`/`GM-…` và số che (`09xx xxx 123`). Không copy ra ngoài `agent/private/`. Dữ liệu Maps bảo mật như vậy.
- Trung thực: không bịa số liệu, case study, review. Giá chỉ lấy từ skill `cnv-pricing-2025` / `cnv-cdp-knowledge`; không tự giảm giá.
- **Xưng hô:** như nhân viên tư vấn bình thường ("em là {tên}, tư vấn viên Zalo OA bên …"). **Không xưng "trợ lý AI của anh Cường"** trong mẫu tin (anh chốt 25/11). Khách hỏi thẳng "có phải AI không" thì trả lời thật.
- Mini App: **không viết "khách tải app"** — điểm mạnh là dùng ngay trong Zalo, không cần tải.
- Giọng lịch sự, chuyên nghiệp; không "em đố", "hỏi thật". Không xin SĐT khi chưa giúp được gì (đang chat Zalo là đã có số).
- Máy ít RAM: tối đa 2 tab, xem xong đóng ngay; cuối lượt đóng hết tab của mình; tiến trình nền (máy quét Maps…) dùng xong tắt.
- Nói với anh Cường 100% tiếng Việt.

---

## 3. TÌM KHÁCH

### 3.1 Nguồn 1 — Danh sách khách CNV (Odoo)
- File: `C:\Users\Admin\Desktop\zalominiapp-agent\agent\private\data-odoo\khach-tiem-nang.csv` (1.994 dòng; cột `ma,ten,nganh,tinh,diem,uu_tien_nganh,co_mst,email_dn,sdt,trang_thai,ghi_chu`; mã `OD-…`).
- Là khách "ấm" (từng tìm hiểu giải pháp CNV). Còn ~118 số chưa nhắn.

### 3.2 Nguồn 2 — Google Maps (nguồn chính hiện nay)
- Công cụ: `C:\Users\Admin\Desktop\maps-scraper` (repo MIT google-maps-scraper-kit).
- Chạy:
  ```
  py -3 scripts/engine.py start
  py -3 scripts/scrape.py "nha khoa" <lat> <lon> --lang vi --country vn --no-email --no-socials --has-phone --out <file>
  py -3 scripts/engine.py stop      # tắt ngay, máy ít RAM
  ```
  - Truyền toạ độ (geocode `--city` bị chặn mạng): Hà Nội `21.0285 105.8542`, Hải Phòng `20.8449 106.6881`, TP.HCM tự tra.
  - Nhiều từ khoá: lặp `--keyword`, **không** dùng `--keywords-file` kèm toạ độ.
  - Mỗi lần tìm tối đa ~120 kết quả.
- Dữ liệu thô ra `zalominiapp-agent/agent/private/data-maps/<nganh>-<tinh>.csv`. Đã quét: spa, nha khoa, giáo dục, bán lẻ, F&B × HN/HCM/HP → **các tệp thô gần như cạn**; lần tới phải quét **ngành hoặc tỉnh mới**.
- Lọc → tệp nạp autopilot (định dạng `ma,ten,nganh,tinh,diem,sdt,trang_thai,loai_tin,ghi_chu`):
  - chỉ số di động, bỏ số đã có ở mọi tệp trước và trong `autopilot_log`, mỗi thương hiệu 1 số;
  - mã mới tiếp nối (đã dùng GM-1…, GM-1001–1100, GM-2001…, GM_3001+, GM_4001+, GM_5001+ → lần tới dùng GM_6001+);
  - **giữ thêm cột `sao`, `danh_gia`** để mạch A dùng được;
  - `loai_tin` để trống = mọi nick nhận; điền = chỉ nick có loại đó nhận.
  - Xuất **file mới**, không ghi đè file đã gửi (vd `khach-maps-<ddmm>.csv`).
- Xin anh duyệt rồi mới thêm đường dẫn vào `audience_extra` trong `autopilot.json`.
- Tỉ lệ thực tế: ~16% số không có Zalo (`no_zalo` 684/4.139).

### 3.3 Nguồn 3 — Facebook (tác vụ `ai-sales-agent`)
- Prompt tác vụ: `C:\Users\Admin\.claude\scheduled-tasks\ai-sales-agent\SKILL.md`. Làm việc **chỉ trong** `C:\Users\Admin\Desktop\zalominiapp-agent` (bản clone sparse, `git pull` đầu lượt, chỉ ghi vào `agent/private/`). Không đụng thư mục `web zalo mini app`.
- Trình duyệt: Claude in Chrome, profile "Agent", **phải đúng 1 trình duyệt kết nối**, Facebook ở hồ sơ Fanpage "Nguyễn Viết Cường - Giải pháp Zalo Mini App". Có 2 trình duyệt / captcha / bị đăng xuất → dừng, tạo thẻ `--kind other` báo anh.
- Mỗi lượt (~30 phút): `desk-tasks claude-san-khach` → `run-start` → khoá `agent/private/dang-chay.lock` → **đọc `agent/private/bai-hoc.md` TRƯỚC khi chọn từ khoá** → ≥ 5 từ khoá, mỗi từ khoá đọc ≥ 20 bài "Bài viết gần đây" → ghi lead vào `agent/private/hang-doi/fb-YYYY-MM-DD.md` (ghi nối, không ghi đè) → `run-end` có số thật → xoá khoá, đóng tab.
- **Từ khoá ra lead tốt** (đúc kết từ bai-hoc.md): "tìm nhà phân phối + <ngành/sản phẩm>", "tuyển đại lý + <sản phẩm>" (yến sào, sơn, máy lọc nước, bánh kẹo Tết, trà, gia dụng), "nhượng quyền + <món>" (lẩu, cà phê muối, bánh bao, bánh mì), "khai trương cơ sở 2/3", "chi nhánh thứ 3", "khai trương cửa hàng thứ 3".
- **Từ khoá bỏ hẳn** (0 lead, toàn bên bán phần mềm/rao vặt): "zalo oa", "làm zalo oa", "phần mềm tích điểm…", "khách không quay lại quán", "giữ chân khách cũ", "zalo mini app", "khai trương chi nhánh <ngành lớn>" (ra chuỗi lớn).
- Mẹo kỹ thuật: gom chữ bài bằng JS theo `[aria-posinset]` trong lúc cuộn (FB ảo hoá danh sách), in 8–10 bài/lần (đầu ra bị cắt ~1.000 ký tự), bỏ ký tự `= & ?`, không `await` dài quá 45 giây, định nghĩa lại hàm sau mỗi lần điều hướng.
- Chấm điểm 1–5 theo `agent/PHEU.md`: +1 ≥ 2 chi nhánh; +1 OA yếu; +1 tín hiệu đau trong 30 ngày; +1 thuộc 5 ngành ưu tiên (F&B, Bán lẻ, Sản xuất, Nha khoa, Giáo dục); +1 có dấu hiệu ngân sách. Chỉ xử lý tiếp ≥ 4 điểm.
- Lead FB **không có SĐT** → không vào autopilot. Tiếp cận: bình luận bằng Fanpage dưới bài (trả lời chuyên môn, không chào bán) → Fanpage nhắn Fanpage → OA của họ. Mọi nội dung qua thẻ duyệt. Fanpage không được nhắn người dùng cá nhân chưa từng nhắn Page.
- Quy tắc đổi vai: 3 ngày liền < 1 lead/lượt → chuyển lượt Claude sang soạn nội dung Fanpage/blog.
- Thực tế: lead ghi được đều (vd 12/12 lượt 9h: 9 lead/249 bài) nhưng **hầu như chưa thẻ Facebook nào được gửi ra** — khâu chuyển lead FB thành tin tiếp cận đang là điểm nghẽn.

### 3.4 Nguồn 4 — Lead website
- `py -3 agent/agent_cli.py leads` → lead `new` → soạn tin chăm sóc theo điểm bài kiểm tra + ngành → `approval-add --channel zalo` (bản nháp để anh tự gửi).

---

## 4. NHẮN KHÁCH — Autopilot Zalo

### 4.1 Vị trí và lệnh
- Mã: `web zalo mini app/zalo-tool/src/autopilot.js` (chọn khách, ghép tin + ảnh, lịch, tổng kết). Tool tự bật khi chạy `python app.py` / `start.cmd` ở máy (không chạy trên Railway). Giao diện: `http://localhost:3005`.
  `C:\Users\Admin\Desktop\zalo-tool` là đường nối tới cùng thư mục.
- Cấu hình: `zalo-tool/data/autopilot.json` (không commit). Trước mỗi thay đổi đã duyệt, chép bản lưu `data/autopilot-YYYYMMDD.json`.
- Xem tình trạng (chỉ đọc, được phép): `node zalo-tool/scripts/autopilot.js status`
- Bật/tắt (chỉ khi anh bảo): `node zalo-tool/scripts/autopilot.js on|off`; cho nick phụ chạy lại sau khi tự dừng: `... resume <account_id>`.
- Thử ghép tin không gửi: `node zalo-tool/scripts/test-autopilot-senders.js`.
- Số liệu: SQLite `zalo-tool/data/app.db`, bảng `autopilot_log` (phone, ref, industry, status, account_id, content_type, track, created_at) và `message_logs` (tin vào/ra). Mở **chỉ đọc**.

### 4.2 Cách chạy
- Mỗi 30 giây xét có tới lượt gửi chưa. **Mỗi khách chỉ nhắn 1 lần** (mọi nick dùng chung danh sách, nick gửi nhiều nhận nhiều).
- Người lạ: gửi lời mời kết bạn kèm ghi chú + tin. Kết quả: `friend_request+message` (đa số), `message`, `friend_request` (tin chưa tới), `no_zalo`, `blocked`, `error`.
- An toàn: 3 lỗi liên tiếp → nghỉ 1 giờ. Nick phụ bị chặn hoặc 2 lỗi/ngày → **dừng hẳn**, cảnh báo hiện trên trang tool (không còn gửi Telegram), anh xem rồi bấm "Cho chạy lại".
- Tần suất mỗi nick hiện tại: 50 tin/ngày, 8h30–20h30, giãn 200–300 giây, nghỉ 5–10 phút sau mỗi 10 tin, chạy cả Chủ nhật. Chỉnh trên tab Tài khoản (anh tự chỉnh).
- Tỉ lệ ngành (`mix`): F&B 15, Bán lẻ 13, Sản xuất 9, Giáo dục 5, Nha khoa 4, Spa 4, Chưa rõ 5.
- Mỗi tin **bắt buộc kèm 1 ảnh** minh hoạ theo ngành/mạch (ảnh ở `zalominiapp-agent/agent/private/hinh-anh/`), ưu tiên ảnh lâu chưa dùng. Đã bỏ ảnh Tasco Mall (khách thật), thay bằng ảnh thương hiệu giả định.

### 4.3 Nick gửi (17/12)
| Nick | account_id | Bật | Loại tin |
|---|---|---|---|
| Cường (nick chính, `DIRECT_ACCOUNT_ID=1` trong `zalo-tool/.env`) | 1 | Có | cnv_miniapp, cnv_megafest_hp, cnv_fnb, cnv_chua_ro |
| Ngọc Hân | 3 | Có | zalominiapp, cnv_chua_ro |
| Nguyễn Tiến | 7 | Có | cnv_miniapp, cnv_megafest_hp, cnv_fnb, cnv_chua_ro |
| Hoàng Chung | 5 | **Tắt** (hết phiên) | — |

Nick mới: kết nối bằng QR trên tab Tài khoản → nút "Thiết lập tự gửi" tạo lộ trình làm ấm (tuần đầu không gửi, rồi 3 → 5 → 8 → tối đa 10 tin/ngày) → anh tự tick loại tin và bật.

### 4.4 Loại tin (`content_types`, đều đã duyệt)
| Khoá | Nội dung | Ghi chú |
|---|---|---|
| `zalominiapp` | Dịch vụ zalominiapp.com: kiểm tra OA, khởi tạo OA, vận hành | Không giá, không link; mạch A/B |
| `cnv_miniapp` | Giải pháp Mini App + OA của CNV CDP | Không link/giá; mạch A/B |
| `cnv_fnb` | 10 kịch bản riêng F&B + ảnh riêng (thành viên, tích điểm, voucher, mini game, sinh nhật, phân nhóm, khách cũ, check-in, sau mua, khung giờ vàng) | `industries: ["F&B"]` → khách F&B ưu tiên loại này |
| `cnv_chua_ro` | Tin ngắn hỏi về Zalo OA cho công ty chưa rõ ngành | `industries: ["Chưa rõ"]` |
| `cnv_megafest_hp` | Quán F&B Hải Phòng dịp Mega Fest | `only_tagged`, hết hạn 25/12/2026 |
| `cnv_sukien` | Thu lead gian hàng sự kiện | **Đã gỡ khỏi mọi nick** (08/12) |

Mạch A/B (từ 09/12): A `a_danh_gia_google` — "Em được biết {n} có {sao} sao với {danhgia} đánh giá trên Google…" (chỉ khách ≥ 20 đánh giá, ≥ 4,0 sao); B `b_tinh_huong` — "Em xin phép hỏi: …" theo ngành. Xem mục 0.3: A chưa từng được gửi.

**Mẫu tin chuẩn anh duyệt (30/11):** chào 1 dòng + 1 câu hỏi về chính hoạt động của khách + "Em gửi mẫu… nhé?", không link, kèm ảnh, ≤ 300 ký tự.

### 4.5 Kết quả đo được
- 30/10–04/11 (phiên AI soạn thẻ, duyệt từng thẻ): 0–4 tin/ngày → bỏ cách này, chuyển sang autopilot.
- Đến 27/11: 1.391 khách đã nhắn, ~25 người trả lời bằng chữ (~2%), ~8 quan tâm (< 1%); phần lớn "phản hồi" là bot tự trả lời / chấp nhận kết bạn.
- 30/11–08/12: 1.345 khách, 44 trả lời chữ, ~14 quan tâm thật, **11 khách quan tâm không ai trả lời**; khách được trả lời thì bị hỏi xin SĐT → **lỗi chính ở khâu trả lời**, không chỉ tin đầu.
- Tổng 09/11–17/12: 4.138 số đã xử lý; 3.066 tin kèm kết bạn, 96 tin thường, 288 chỉ kết bạn, 684 không có Zalo, 5 lỗi.

---

## 5. CHAT VỚI KHÁCH TIỀM NĂNG

### 5.1 Ai trả lời
**Anh Cường tự trực và tự trả lời** trên tab Hộp thư của zalo-tool (tách tab theo nick). Agent không mở Messenger/Zalo để đọc hay trả lời khách (tác vụ `ai-sales-inbox` đã tắt từ 26/10). Agent có thể **soạn gợi ý** khi anh nhờ.

### 5.2 Công cụ trong Hộp thư (từ 08–09/12)
- Lọc **"Khách đang chờ trả lời"**: tin chữ mới nhất của khách đến sau tin cuối của mình, đã bỏ tin máy tự trả lời.
- **"Đánh dấu đã xử lý"**: cuộc chat rời danh sách chờ tới khi khách nhắn tiếp.
- **8 nút câu mẫu** (chèn vào ô soạn, sửa chỗ `[ ]` rồi gửi) — `zalo-tool/public/app.js`, `QUICK_REPLIES`:
  1. **Gửi mẫu** — mô tả mẫu tin tự động của ngành, hỏi hiện làm việc đó thế nào.
  2. **Đã có OA → gửi bài kiểm tra** — kèm 3 ảnh `data/mau-tra-loi/kiem-tra-oa-1..3.jpg` (8 câu, khách ngại bấm link), khách trả lời một dòng "1B 2A 3C …".
  3. **Chưa có OA** — mở OA mất 1–2 ngày, bên em hỗ trợ xác minh; hỏi đang chăm khách cũ bằng gì.
  4. **Hỏi cách làm** — ví dụ luồng tự động theo ngành; hỏi đã có OA chưa.
  5. **Hỏi giá** — gói cơ bản (Mini App + tự động hoá) từ khoảng 20 triệu/năm, chưa gồm phí gửi tin; xin 15 phút gọi để báo sát.
  6. **Hẹn gọi** — đề xuất giờ cụ thể.
  7. **Không có nhu cầu** — cảm ơn, cho phép nhắn dừng.
  8. **Khách CNV phàn nàn** — xin lỗi, chuyển bộ phận hỗ trợ CNV, theo dõi tới khi xong.
- **Tự chấm bài kiểm tra OA:** khi khách nhắn đủ 8 đáp án, tool chấm /100 (≥ 70 Tốt, ≥ 40 Trung bình, còn lại Yếu) và soạn sẵn 3 việc nên làm trước (câu bị trừ điểm nhiều nhất), kết bằng "Anh/chị muốn em nói kỹ hơn việc nào trước ạ?".
- Khách nhắn `STOP` / `hủy` / `từ chối` tự vào danh sách không nhận tin.

### 5.3 Nguyên tắc trả lời (anh chốt 08–09/12, cách "khách tự tìm đến")
1. Trả lời **đúng câu khách hỏi**, trong lượt gần nhất — không để khách quan tâm chờ.
2. **Cho giá trị trước** (mẫu, bài kiểm tra OA, 3 gợi ý cụ thể), rồi mới đề xuất.
3. **Không xin SĐT** khi chưa giúp được gì.
4. Một tin = một ý + một câu hỏi về tình hình của khách; ≤ 120 chữ.
5. Lịch sự, chuyên nghiệp.

### 5.4 Luồng hội thoại (KICH-BAN-TUONG-TAC.md)
Mở đầu → (không trả lời: +2 ngày nhắc 1 lần kèm 1 điểm yếu/mẹo; +5 ngày im → nguội, xem lại sau 60 ngày) → **Khám** (hỏi 2–3 câu, từng câu) → **Gửi giá trị** (bài kiểm tra / mẫu, tối đa 2 ảnh đúng ngành) → **Đề xuất gói** → **Chốt** hoặc **bàn giao anh Cường**.
Trạng thái lead: `moi → da_mo_dau → dang_trao_doi → da_gui_gia_tri → da_de_xuat → cho_thanh_toan → da_mua` / `nguoi / tu_choi / ban_giao / loai`.
Tối đa 2 tin chủ động liên tiếp khi khách chưa trả lời; không nhắn ngoài 8h–21h. (Autopilot hiện chỉ gửi 1 tin chào, **không có follow-up tự động**.)

Chọn gói theo tình huống:
| Tình huống | Mời gì |
|---|---|
| Chưa có OA | Khởi tạo Zalo OA — 2.000.000đ (menu theo hành trình khách, 3–5 kịch bản ZNS, trả lời tự động + gắn nhãn, SOP; bàn giao ≤ 10 ngày, sửa miễn phí 30 ngày) |
| Có OA nhưng yếu | Bài kiểm tra OA miễn phí → Báo cáo chi tiết 299.000đ / Audit Pro 3.000.000đ |
| Cần người vận hành | Gói Vận hành 5tr / 10tr mỗi tháng (thu phí định kỳ, trang `/thanh-toan`) |
| Chuỗi nhiều chi nhánh / nhà SX có đại lý | Tư vấn kế hoạch Mini App 5.000.000đ; Mini App / CNV CDP theo báo giá → bàn giao anh |

Xử lý phản đối: xem bảng mục 6 của KICH-BAN-TUONG-TAC.md ("đắt quá", "có người làm rồi", "để suy nghĩ", "gửi báo giá"…). "Không quan tâm / đừng nhắn" → xin lỗi, `tu_choi`, **không bao giờ nhắn lại**.

### 5.5 Khi nào bàn giao anh Cường (Zalo 0826 990 868)
Khách muốn gọi/gặp; hỏi Mini App, CNV CDP, tích hợp POS/CRM/ERP; có ≥ 5 chi nhánh/đại lý; hỏi giảm giá, hợp đồng, hoá đơn VAT; phàn nàn; hoặc câu hỏi agent không chắc. Tạo thẻ `approval-add --kind other` "BÀN GIAO: …" kèm research + lịch sử trao đổi.

---

## 6. Hệ thống báo cáo và lệnh

- API agent: `py -3 agent/agent_cli.py <lệnh>` (trong `zalominiapp-agent`): `state`, `brief`, `leads`, `customers`, `approvals approved`, `approval-add`, `approval-sent/failed`, `task-add/start/done/drop`, `desk-tasks`, `run-start/run-end`, `log [--private|--kind learn]`, `kv`, `ledger`. Token đọc tự từ `agent/.env` (không mở file này).
- Văn phòng AI: `/admin/office` — bàn `claude-san-khach` (Facebook), các bàn GPT (`gpt-dieu-phoi`, `gpt-research`, `gpt-noi-dung`). Trạng thái bàn chỉ lấy từ `run-start/run-end`, nên phải báo đúng.
- Ghi chép riêng: `agent/private/pheu-so-lieu.md` (số phễu), `bai-hoc.md` (bài học — đọc đầu lượt), `nguon.md` (group/fanpage), `khach-YYYY-MM.md`, `hang-doi/fb-*.md`, `research-YYYY-MM-DD/`, `review-phien/`, `loi.log`.
- Đếm hiệu quả theo mạch: đếm khách trả lời bằng chữ (bỏ tin máy tự trả lời) trong `message_logs` theo `autopilot_log.track` / `content_type`, giữ cách có tỉ lệ cao hơn, đề xuất cho anh duyệt.

---

## 7. Bài học lớn (đừng lặp lại)

1. Phụ thuộc phiên AI + duyệt từng thẻ → gần như không gửi được gì. Gửi theo **chiến dịch đã duyệt** chạy đều hơn nhiều.
2. Tin dài, có link, có giá → tỉ lệ trả lời ~2%. Tin ngắn 1 câu hỏi + ảnh là mẫu hiện hành.
3. Điểm nghẽn thật là **khâu trả lời**: khách quan tâm bị bỏ sót hoặc bị xin số quá sớm.
4. Hết danh sách mà không ai biết (9/12–13/12 autopilot không có khách, báo Telegram lỗi) → phải theo dõi số khách còn lại và báo trước khi cạn.
5. Săn Facebook: từ khoá kiểu "khách hỏi / nỗi đau" chỉ ra bên bán phần mềm; từ khoá "tuyển đại lý / nhà phân phối / nhượng quyền / cơ sở 2–3" mới ra chủ doanh nghiệp.
6. Hai trình duyệt cùng kết nối, Chrome Agent mất kết nối, máy hết RAM do tồn tab → lượt săn đứng nhiều ngày. Kiểm tra đầu lượt, đóng tab cuối lượt.
7. Nhắn vào Zalo OA bằng nick cá nhân: không làm được, đừng thử lại cùng cách.
