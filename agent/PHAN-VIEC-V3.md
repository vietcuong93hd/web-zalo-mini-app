# PHÂN VIỆC V3 — Claude + GPT chạy đủ công suất (05/11/2026)

Thay cho bảng lịch ở `PHAN-VIEC-CLAUDE-GPT.md`. Luật cứng ở `LUAT.md` vẫn thắng mọi thứ.

## 1. Vì sao hiệu suất thấp (số thật, 26/10–05/11)

| Chỉ số | Thực tế | Nguyên nhân |
|---|---|---|
| Tin Zalo gửi/ngày | 29/10: 42 tin; từ 30/10 đến 04/11 chỉ 0–4 tin/ngày; 05/11 lúc 10h: 3/50 | (1) Zalo tool hay tắt, đã sửa: bật web là tool bật theo. (2) Lệnh tự gửi hàng loạt bị môi trường GPT chặn ngày 04/11, nên chỉ gửi được thẻ đã duyệt. (3) Không ai chuẩn bị đủ 50 thẻ mỗi ngày. (4) Khoảng 40% số không dùng được (không có Zalo, chặn người lạ). |
| Lead Facebook (Claude) | Khoảng 0 lead đủ 4 điểm trong 10 ngày | Mỗi lượt chỉ 2 phút, 1 từ khoá; nhiều lượt không có Chrome kết nối; bỏ bước ghi lượt |
| Doanh thu | 0đ xác nhận | Chưa có phản hồi đo được; hộp thư chưa được ghi nhận vào hồ sơ |

Kết luận: **nút thắt là khâu chuẩn bị thẻ và gửi, không phải thiếu khách**. Danh sách Odoo có gần 2.000 dòng và hội chợ vẫn dồi dào. Lead Facebook là nguồn phụ.

## 2. Mô hình mới: Chuẩn bị → Duyệt → Gửi

| Pha | Ai | Khi nào | Việc | Đầu ra |
|---|---|---|---|---|
| A. Chuẩn bị | GPT | 07:30 | Soạn **đủ 50 thẻ riêng từng khách** cho ngày: 10 chăm data cũ + 40 khách mới (≥10 trong 40 cho AI Nhật Ký; còn lại hội chợ, lead nền tảng, khách đã có Mini App cần vận hành). Loại số đã `no_zalo/blocked/opted_out/stranger_blocked`. Tin không dùng một mẫu chung. | 50 thẻ ở nhóm "Cần anh duyệt" |
| B. Duyệt | **Anh Cường** | 08:45 và 13:00, mỗi lần ~3 phút | Xem, sửa, bỏ thẻ không ưng, rồi bấm **Duyệt tất cả**. Admin → Agent → Chờ duyệt | Thẻ `approved` |
| C. Gửi | GPT | 09:00, 12:00, 15:00, 18:00 | Chỉ gửi thẻ **đã duyệt**, nguyên văn, bằng `send-one.js`, cách ≥ 180 giây, 08–21h. Mỗi lượt ≤ 15 tin (~45 phút). Dừng khi chạm 50/ngày hoặc hết thẻ. Ghi `approval-sent/failed` | Số tin gửi thật |
| D. Review | GPT | 20:30 | Đối soát số thật, loại lỗi, đổi mở đầu/góc giá trị nếu có dữ liệu; soạn trước thẻ ngày mai; báo cáo ngày (thẻ riêng tư) | `review-phien/YYYY-MM-DD-2030.md` |
| Facebook | Claude | 09:00 và 16:00 | Xem mục 3 | Lead vào `hang-doi/`, bài Fanpage, nhật ký |

Giữ đúng: không tự `approved` thẻ, không dùng worker/lịch gửi hàng loạt để né chặn, không chạy `chay-hai-luong-worker.py`.

## 3. Việc của Claude (tối đa 2 lượt/ngày, ~30 phút/lượt, vì quota thấp)

Chỉ làm việc **bắt buộc phải có Chrome Facebook**:
1. Đăng bài/bình luận Fanpage đã duyệt (kèm ảnh).
2. Săn lead: **tối thiểu 5 từ khoá/lượt** (F&B, bán lẻ, điện máy, spa/clinic, sản xuất/NPP), mỗi từ khoá đọc ≥ 20 bài gần đây; thêm feed 2–3 group đã vào. Ghi lead (link, ngành, tín hiệu nhu cầu, ngày) vào `agent/private/hang-doi/fb-YYYY-MM-DD.md`. Mục tiêu ≥ 3 lead/lượt.
3. Xin vào group (không cần duyệt, tối đa 5/ngày).
4. Bắt buộc ghi lượt: `run-start claude-san-khach`, `run-end` có số thật, khoá `dang-chay.lock`.

**Quy tắc đổi vai:** nếu 3 ngày liên tiếp (6 lượt) Claude ghi < 1 lead/lượt, chuyển lượt Claude sang việc khác (soạn bài Fanpage, blog), không đốt quota vào săn Facebook.

## 4. Chỉ tiêu

- **Ngày:** 50 tin gửi thật (hoặc hết thẻ hợp lệ); ≥ 6 lead Facebook; 1 bài Fanpage; mọi tin lỗi có lý do.
- **Tuần (thứ Hai):** số khách trả lời, quan tâm, hẹn gọi, đơn đã nhận tiền. Chưa có dữ liệu thì ghi "chưa rõ", không ghi 0%.
- Anh Cường: duyệt 2 lần/ngày, trực Hộp thư, cập nhật phản hồi vào hồ sơ khách (tab Khách).

## 5. Lời nhắc dán vào Codex

Làm việc trong `C:\Users\Admin\Desktop\zalominiapp-agent`. `git pull`. Đọc `agent/LUAT.md`, `agent/PHAN-VIEC-V3.md`, `agent/LUOT-CHAY.md`. Không mở Facebook và `chat.zalo.me`. Chạy `run-start` và `run-end` cho bàn của mình.

- **07:30 Chuẩn bị:** tạo đủ 50 thẻ theo mục 2 (pha A), kiểm trùng bằng `approvals`, không tạo thẻ cho số đã loại. Không gửi gì.
- **09:00 / 12:00 / 15:00 / 18:00 Gửi:** lấy thẻ `approved` kênh zalo; gửi tối đa 15 thẻ bằng `node C:/Users/Admin/Desktop/zalo-tool/scripts/send-one.js` nguyên văn, cách ≥ 180 giây; ghi `approval-sent` hoặc `approval-failed` theo `status` trả về (`no_zalo`, `stranger_messages_blocked`, `blocked`, `opted_out` là loại hẳn, không gửi lại). Dừng khi tool báo hết hạn mức ngày.
- **20:30 Review:** đối soát số thật, đọc `hang-doi/` của Claude, soạn trước thẻ ngày mai, ghi `review-phien/`.

Không tự đổi trạng thái thẻ sang `approved`. Thẻ chưa duyệt thì chờ anh Cường.
