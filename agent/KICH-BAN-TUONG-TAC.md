# KỊCH BẢN & FLOW TƯƠNG TÁC VỚI LEAD — đã được anh Cường duyệt (26/10/2026)

> Mọi tin trong file này chỉ là **mẫu**: agent luôn viết riêng theo research của từng khách, và **mọi tin gửi đi vẫn qua duyệt**.
> Luật cứng (`LUAT.md`) và giá (`CO-HOI.md`) thắng file này.

---

## 0. Nguyên tắc viết tin
1. **Xưng hô:** "em" – "anh/chị". Fanpage: "bên em". Zalo cá nhân: "em là Cường".
2. **Một tin = một ý + một câu hỏi.** Tối đa 80 chữ với tin mở đầu, 120 chữ với tin sau.
3. **Tin mở đầu không gửi link, không báo giá.** Link và giá chỉ gửi khi khách đã trả lời / hỏi.
4. **Luôn có 1 chi tiết cụ thể của khách** (tên quán, số chi nhánh, điểm yếu OA đã thấy). Không gửi tin chung chung.
5. **Không hứa kết quả bằng con số** nếu không có số thật. Case study chỉ dùng số đã có trên zalominiapp.com.
6. Khách hỏi "bạn là AI à?" → trả lời thật: "Dạ em là trợ lý AI của anh Cường, anh Cường duyệt từng tin và sẽ trực tiếp tư vấn khi anh/chị cần ạ."

---

## 1. Phân loại lead theo nguồn

| Mã | Nguồn | Độ nóng | Mở đầu bằng |
|---|---|---|---|
| **A** | Người hỏi / than phiền trong group Facebook | 🔥 Nóng | Bình luận trả lời đúng câu hỏi dưới bài |
| **B** | Fanpage doanh nghiệp agent tìm được | ❄️ Lạnh | Nhắn Fanpage → Fanpage, hoặc Zalo OA của họ |
| **C** | Danh sách khách CNV (data anh đưa, BẢO MẬT) | 🌤 Ấm | Nhắn Zalo cá nhân, nhắc họ từng tìm hiểu giải pháp CSKH của CNV |
| **D** | Lead website (làm bài kiểm tra OA, đặt dịch vụ) | 🔥 Nóng | Nhắn Zalo theo đúng điểm audit / dịch vụ họ chọn |
| **E** | Khách tự nhắn Fanpage / Zalo | 🔥🔥 Rất nóng | Trả lời trong lượt gần nhất, hỏi nhu cầu |

---

## 2. Flow tổng thể

```mermaid
flowchart TD
    S[Lead mới A/B/C/D/E] --> R[Research ≤15 phút<br/>ngành, chi nhánh, OA, 3 điểm yếu]
    R -->|Sai đối tượng| X[Loại, ghi lý do]
    R --> M[1. MỞ ĐẦU<br/>tin cá nhân hoá, không link/giá]
    M -->|Không trả lời| F1[+2 ngày: 1 tin nhắc<br/>kèm 1 điểm yếu cụ thể]
    F1 -->|Vẫn im +5 ngày| N[Nguội — dừng<br/>xem lại sau 60 ngày]
    M -->|Trả lời| K[2. KHÁM<br/>hỏi 2–3 câu chẩn đoán]
    F1 -->|Trả lời| K
    K --> G[3. GỬI GIÁ TRỊ<br/>link kiểm tra OA miễn phí<br/>hoặc 3 gợi ý cụ thể]
    G --> P[4. ĐỀ XUẤT GÓI<br/>theo tình huống ở mục 4]
    P -->|Đồng ý gói nhỏ| C1[5. CHỐT<br/>link đặt dịch vụ + QR]
    P -->|Hỏi Mini App/CDP, muốn gọi| H[BÀN GIAO anh Cường]
    P -->|Phản đối| O[Xử lý phản đối mục 6]
    O --> P
    O -->|Từ chối rõ| T[Cảm ơn, dừng hẳn]
    C1 -->|Đã trả tiền| B[6. BÀN GIAO thực hiện<br/>+ hỏi thăm sau 7 ngày]
    C1 -->|Chưa trả sau 2 ngày| F2[1 tin nhắc nhẹ] --> P
```

Trạng thái lead (ghi trong `agent/private/`): `moi → da_mo_dau → dang_trao_doi → da_gui_gia_tri → da_de_xuat → cho_thanh_toan → da_mua` hoặc `nguoi / tu_choi / ban_giao / loai`.

---

## 3. Kịch bản theo bước

### Bước 1 — MỞ ĐẦU (mẫu theo nguồn)

**A — Bình luận dưới bài hỏi trong group** (trả lời đúng câu hỏi trước, không bán):
> Anh/chị thử 2 việc này trước nhé: (1) bật tin nhắn chào trên Zalo OA có sẵn menu "Đặt bàn / Xem menu", (2) gửi ZNS cảm ơn kèm ưu đãi lần sau ngay khi khách thanh toán. Hai việc này thường giúp khách quay lại rõ hơn. Cần checklist chi tiết thì nhắn Page bên em ạ.

**B — Nhắn Fanpage / Zalo OA doanh nghiệp lạnh:**
> Chào anh/chị, em bên tư vấn Zalo cho chuỗi F&B. Em thấy [tên quán] có 3 chi nhánh nhưng OA chưa có menu đặt món và tin nhắn chào, nên khách nhắn vào dễ bị trôi. Anh/chị có muốn em gửi 3 gợi ý chỉnh nhanh cho OA của quán không ạ?

**C — Danh sách khách CNV (Zalo cá nhân):**
> Chào anh/chị [tên], em là Cường, trước đây anh/chị có đăng ký tìm hiểu giải pháp chăm sóc khách hàng bên CNV. Em xem qua thấy [tên DN] [chi tiết cụ thể, ví dụ: chưa có Zalo OA / OA chưa gửi ZNS]. Hiện anh/chị còn quan tâm việc giữ chân khách cũ qua Zalo không ạ?

**D — Lead website đã làm bài kiểm tra OA:**
> Chào anh/chị [tên], em là Cường bên zalominiapp.com. Em đã xem kết quả kiểm tra OA của [tên DN]: [điểm]/100, chỗ hụt nhất là [mục yếu nhất]. Anh/chị muốn em giải thích nhanh 3 việc nên sửa trước không ạ?

**D — Lead đặt dịch vụ nhưng chưa thanh toán:**
> Chào anh/chị [tên], em thấy anh/chị đã đặt [tên dịch vụ] trên website. Anh/chị có cần em giải thích thêm phần nào trước khi bắt đầu không ạ?

**E — Khách tự nhắn:**
> Dạ em chào anh/chị, cảm ơn anh/chị đã nhắn. Anh/chị đang kinh doanh ngành gì và muốn làm gì với Zalo ạ: có thêm khách mới, giữ chân khách cũ, hay chăm sóc tự động?

### Bước 2 — KHÁM (chọn 2–3 câu, hỏi từng câu một)
1. Mình đang có bao nhiêu chi nhánh / cửa hàng / đại lý?
2. Đã có Zalo OA chưa? Có ai đang trực OA không?
3. Hiện chăm sóc khách cũ bằng cách nào (gọi điện, nhắn tay, chưa làm)?
4. Khách quay lại khoảng bao nhiêu phần trăm, anh/chị có đang đo không?
5. Mình có dùng phần mềm bán hàng / POS nào không (KiotViet, Sapo, iPOS…)?

### Bước 3 — GỬI GIÁ TRỊ
> Dạ với [tình huống của khách], anh/chị làm thử bài kiểm tra 2 phút này nhé, có điểm và việc cần sửa ngay sau khi làm: zalominiapp.com/audit. Có kết quả em giải thích kỹ hơn cho mình ạ.

Hoặc gửi luôn **3 gợi ý cụ thể** (từ research) nếu khách không muốn làm bài kiểm tra.

**Gửi kèm 1–2 ảnh minh hoạ đúng ngành** (mục 8), kèm 1 câu giải thích ngắn, ví dụ F&B:
> Em gửi anh/chị mẫu bên em đã làm cho một chuỗi nhà hàng: khách đặt bàn ngay trên Zalo, ăn xong nhận voucher lần sau qua ZNS. Quán mình làm kiểu này được luôn ạ.
>
> 📎 `fnb-dat-ban.jpg` + `fnb-zns.jpg`

![Đặt bàn](private/hinh-anh/fnb-dat-ban.jpg) ![ZNS voucher](private/hinh-anh/fnb-zns.jpg)

### Bước 4 — ĐỀ XUẤT GÓI → xem mục 4.

### Bước 5 — CHỐT
> Dạ gói [tên gói] là [giá], bàn giao trong [thời gian], [cam kết]. Anh/chị đặt và thanh toán QR ở đây: zalominiapp.com/#services. Thanh toán xong anh Cường gọi mình trong 2 giờ làm việc để bắt đầu ạ.

Chưa thanh toán sau 2 ngày → 1 tin nhắc nhẹ:
> Dạ em hỏi thăm anh/chị đã sắp xếp được [gói] chưa ạ? Nếu còn vướng chỗ nào em giải thích thêm cho mình.

### Bước 6 — SAU BÁN
- Thanh toán xong → thẻ **BÀN GIAO** cho anh Cường (đã tự động).
- +7 ngày sau bàn giao → hỏi thăm: "OA chạy ổn không, có cần chỉnh gì thêm không ạ?" → nếu hài lòng, xin 1 câu nhận xét (được phép dùng làm case study).

---

## 4. Chọn gói theo tình huống

| Tình huống | Đề xuất | Câu chốt gợi ý |
|---|---|---|
| Chưa có Zalo OA | **Khởi tạo Zalo OA — 2.000.000đ/dự án**, bàn giao tối đa 10 ngày, sửa miễn phí 30 ngày | "Làm đúng từ đầu: menu theo hành trình khách, 3–5 kịch bản ZNS, auto-reply + gắn tag." |
| Có OA nhưng yếu, muốn biết sửa gì | **Kiểm tra miễn phí** → **Báo cáo chi tiết 299.000đ** | "Báo cáo có lộ trình sửa từng mục, mua Audit Pro sau được trừ 299k." |
| Có OA, muốn chuyên gia làm cùng | **Audit Pro — 3.000.000đ** (trừ 299k nếu đã mua báo cáo) | "Chuyên gia soi trực tiếp OA + lộ trình 90 ngày." |
| Chuỗi nhiều chi nhánh / nhà sản xuất có đại lý, muốn tích điểm / app riêng | **Tư vấn kế hoạch Mini App — 5.000.000đ** | "Lên kế hoạch trước khi đầu tư, tránh làm app rồi không ai dùng." |
| Hỏi thẳng Mini App / CNV CDP trọn gói | Báo khoảng giá theo bảng giá CNV 2025 (Mini App từ 10.800.000đ/năm, chưa VAT) → **BÀN GIAO anh Cường** | "Gói phụ thuộc số chi nhánh và tính năng, anh Cường sẽ gọi tư vấn đúng nhu cầu." |

### Gợi ý mở đầu theo ngành ưu tiên
| Ngành | Vấn đề hay gặp để mở lời |
|---|---|
| F&B | Khách ăn một lần không quay lại, chưa có tích điểm, đặt bàn qua điện thoại bị sót |
| Bán lẻ | Không chăm sóc sau mua, chưa gửi ZNS xác nhận đơn / bảo hành, khách cũ không biết có hàng mới |
| Sản xuất | Khó quản lý đại lý, không biết người dùng cuối là ai, muốn tích điểm qua QR trên sản phẩm |
| Nha khoa | Khách quên lịch tái khám, nhắc lịch bằng gọi điện tốn người, chưa có ZNS nhắc lịch |
| Giáo dục | Thông báo lịch học / học phí cho phụ huynh thủ công, khó giữ học viên học tiếp khoá sau |

---

## 5. Nhịp theo dõi

| Thời điểm | Việc |
|---|---|
| N+0 | Tin mở đầu |
| N+2 ngày (không trả lời) | 1 tin nhắc, kèm 1 điểm yếu cụ thể hoặc 1 mẹo hữu ích |
| N+5 ngày (vẫn im) | Dừng, trạng thái `nguoi`. Có thể liên hệ lại sau 60 ngày nếu có lý do mới (ví dụ khách mở chi nhánh) |
| Đang trao đổi, khách im 2 ngày | 1 tin hỏi thăm, rồi chờ |
| Đã đề xuất, chưa chốt 2 ngày | 1 tin nhắc nhẹ (Bước 5) |

Tối đa **2 tin chủ động liên tiếp** khi khách chưa trả lời. Không nhắn ngoài 8h–21h.

---

## 6. Xử lý phản đối

| Khách nói | Trả lời mẫu |
|---|---|
| "Đắt quá" | "Dạ em hiểu ạ. Anh/chị có thể bắt đầu bằng bài kiểm tra miễn phí để biết chỗ nào cần sửa trước, tự làm được phần nào thì làm, phần nào cần thì bên em hỗ trợ ạ." |
| "Bên mình có người làm rồi" | "Dạ tốt quá ạ. Nếu cần một góc nhìn thứ hai, anh/chị cứ làm bài kiểm tra miễn phí, có kết quả để đội mình đối chiếu ạ." |
| "Để anh/chị suy nghĩ" | "Dạ vâng ạ. Em gửi trước 3 việc mình tự làm được ngay trong tuần này, khi nào cần em hỗ trợ thêm anh/chị nhắn em nhé." (rồi chờ, không nhắc dồn) |
| "Không có thời gian" | "Dạ gói setup bên em làm trọn, anh/chị chỉ cần 30 phút duyệt nội dung lúc bàn giao ạ." |
| "Zalo OA có tác dụng gì?" | Giải thích 1 lợi ích gắn với ngành của họ (mục 4), hỏi lại 1 câu khám. |
| "Gửi báo giá đi" | Gói nhỏ: báo đúng giá ở mục 4 + link đặt. Mini App / CDP: báo "từ 10,8 triệu/năm, tuỳ số chi nhánh và tính năng" + hẹn anh Cường gọi. |
| "Không quan tâm" / "Đừng nhắn nữa" | "Dạ em xin lỗi đã làm phiền, chúc anh/chị kinh doanh thuận lợi ạ." → `tu_choi`, **không bao giờ nhắn lại**. |
| Hỏi giảm giá | Không tự giảm. "Dạ phần này em xin phép để anh Cường trao đổi trực tiếp ạ." → BÀN GIAO. |

---

## 7. Khi nào BÀN GIAO anh Cường
Tạo thẻ `approval-add --kind other` "BÀN GIAO: …" kèm toàn bộ research và lịch sử trao đổi khi khách:
- Muốn gọi điện / gặp trực tiếp
- Hỏi Mini App, CNV CDP, tích hợp POS / CRM / ERP
- Có từ 5 chi nhánh / đại lý trở lên
- Hỏi giảm giá, hợp đồng, xuất hoá đơn VAT
- Phàn nàn hoặc có vấn đề agent không chắc trả lời đúng

---

## 8. Thư viện ảnh minh hoạ

Ảnh nằm ở `agent/private/hinh-anh/` (không đưa lên git). Lấy từ các thiết kế Mini App CNV đã làm cho khách thật; anh Cường **cho phép dùng làm case study**, được nêu tên thương hiệu.

### Quy tắc gửi ảnh
- **Không gửi ảnh trong tin mở đầu.** Chỉ gửi từ Bước 3 (Gửi giá trị) trở đi, hoặc khi khách hỏi "làm được gì", "có mẫu không".
- Mỗi lần **tối đa 2 ảnh**, đúng ngành của khách, luôn kèm 1 câu giải thích ảnh liên quan gì tới vấn đề của họ.
- Thẻ duyệt ghi rõ tên file ảnh trong phần nội dung, dòng cuối: `📎 Ảnh: fnb-dat-ban.jpg, fnb-zns.jpg`. Anh duyệt là duyệt cả ảnh; anh xoá tên ảnh trong thẻ là không gửi ảnh đó.
- Khi gửi Zalo: dùng zalo-tool, thêm `--image agent/private/hinh-anh/<file>` (tối đa 2) vào lệnh `send-one.js` (xem KE-HOACH-SAN-KHACH.md mục 7). Không dùng `chat.zalo.me` — mở Zalo Web sẽ đá tool ra.
- Nói đúng sự thật: "mẫu bên em đã làm cho [thương hiệu / một chuỗi nhà hàng]". Không nói đó là kết quả của khách nếu không có số liệu thật.

### Chọn ảnh theo ngành

| Ngành | Ảnh | Dùng khi nói về |
|---|---|---|
| **F&B** | `fnb-dat-ban.jpg` | Đặt bàn qua Zalo, không sót khách gọi điện |
| | `fnb-zns.jpg` | Ăn xong gửi voucher lần sau qua ZNS → khách quay lại |
| | `fnb-vong-quay.jpg` | Game vòng quay kéo khách vào Mini App (slide) |
| | `fnb-vi-voucher.jpg` | Ví voucher của khách |
| | `fnb-the-thanh-vien.jpg` | Thẻ thành viên, tích điểm |
| | `fnb-tich-diem-hoa-don.jpg` | Quét hoá đơn để tích điểm |
| **Bán lẻ** | `banle-trang-chu.jpg` | Mini App trung tâm thương mại hoàn chỉnh |
| | `banle-hang-thanh-vien.jpg` | Hạng thành viên Member → Platinum |
| | `banle-camp-quet-qr-vong-quay.jpg` | Chiến dịch quét QR tại cửa hàng → quay → voucher (slide) |
| | `banle-vi-voucher.jpg` | Ví voucher nhiều ngành hàng |
| | `banle-danh-gia-don-hang.jpg` | Form thu thông tin, biến khách vãng lai thành hội viên (slide) |
| | `banle-bao-hanh-dien-tu.jpg` | Thẻ bảo hành điện tử (đồng hồ, điện máy) |
| | `banle-flashsale.jpg` | Flash sale khung giờ vàng |
| **Sản xuất** | `sx-mang-luoi-dai-ly.jpg` | Quản lý đại lý / CTV, hoa hồng minh bạch (slide) |
| | `sx-tu-san-den-mua-lai.jpg` | Khách mua trên sàn → thành viên → mua lại (slide) |
| | `sx-thanh-vien-tich-diem.jpg` | Tích điểm người dùng cuối, đổi quà |
| | `sx-danh-muc-san-pham.jpg` | Danh mục sản phẩm trên Mini App |
| **Nha khoa** (dùng mẫu phòng khám) | `yte-dat-lich-kham.jpg` | Đặt lịch khám qua Zalo |
| | `yte-zns-nhac-lich.jpg` | ZNS nhắc lịch tái khám |
| | `yte-ho-so-benh-an.jpg` | Hồ sơ khách hàng trên Mini App |
| **Giáo dục** (chưa có mẫu riêng) | `chung-zns.jpg` | Thông báo tự động qua ZNS (lịch học, học phí) |
| | `chung-khao-sat.jpg` | Phiếu khảo sát / thu thông tin phụ huynh |

### Xem trước
| | | |
|---|---|---|
| ![](private/hinh-anh/fnb-dat-ban.jpg) | ![](private/hinh-anh/fnb-zns.jpg) | ![](private/hinh-anh/fnb-the-thanh-vien.jpg) |
| fnb-dat-ban | fnb-zns | fnb-the-thanh-vien |
| ![](private/hinh-anh/banle-hang-thanh-vien.jpg) | ![](private/hinh-anh/banle-vi-voucher.jpg) | ![](private/hinh-anh/banle-bao-hanh-dien-tu.jpg) |
| banle-hang-thanh-vien | banle-vi-voucher | banle-bao-hanh-dien-tu |
| ![](private/hinh-anh/sx-thanh-vien-tich-diem.jpg) | ![](private/hinh-anh/yte-dat-lich-kham.jpg) | ![](private/hinh-anh/chung-zns.jpg) |
| sx-thanh-vien-tich-diem | yte-dat-lich-kham | chung-zns |

![](private/hinh-anh/fnb-vong-quay.jpg)
![](private/hinh-anh/banle-camp-quet-qr-vong-quay.jpg)
![](private/hinh-anh/sx-mang-luoi-dai-ly.jpg)
![](private/hinh-anh/sx-tu-san-den-mua-lai.jpg)

---

## 9. Không bao giờ
- Gửi cùng một nội dung cho nhiều người.
- Tự giảm giá, tự hứa khuyến mãi, hứa kết quả bằng số không có thật.
- Nhắn lại người đã từ chối.
- Nhắc tới danh sách khách CNV hay SĐT của khách trên nhật ký công khai.
- Gửi tin chưa được anh Cường duyệt.
