# Hướng dẫn cài máy 24/24 cho AI Sales Agent

Có 3 nơi, mỗi nơi một việc:

| Nơi | Việc | Ai dùng |
|---|---|---|
| **Máy cá nhân của anh** | Sửa code website, đẩy lên GitHub/Railway | Anh + Claude |
| **Website zalominiapp.com (Railway)** | Lưu nhật ký, bảng việc, sổ tiền, hàng chờ duyệt. Trang `/ai-nhat-ky` công khai, tab **🤖 AI Agent** trong `/admin` để duyệt | Anh duyệt (cả trên điện thoại) |
| **Máy 24/24** | Chỉ chạy agent: mở Facebook/Zalo đã đăng nhập, research, gửi tin đã duyệt, ghi nhật ký qua API | Agent |

Máy 24/24 **không chạy website** và **không sửa code**. Nó chỉ gọi API của website bằng một mã bí mật `AGENT_TOKEN`.

---

## Phần A — Làm trên máy cá nhân / Railway (1 lần)

1. **Tạo mã bí mật** (chạy trên máy cá nhân):
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
   Lưu chuỗi này lại, dùng ở bước 2 và bước B5. Không gửi qua chat, không dán vào file sẽ commit.

2. **Railway → project zalominiapp → Variables → New Variable**
   - Tên: `AGENT_TOKEN`
   - Giá trị: chuỗi vừa tạo

3. **Deploy code mới** (commit + push như mọi lần). Railway tự tạo bảng `agent_*` khi khởi động.

4. Kiểm tra:
   - Mở `https://www.zalominiapp.com/ai-nhat-ky` → thấy trang nhật ký "Ngày thứ 1".
   - Mở `/admin` → menu **🤖 AI Agent** → tab **⚙️ Cài đặt**: điền **Phí gói AI mỗi tháng (VNĐ)** (giá gói Claude anh đang trả), sửa tên agent nếu muốn → Lưu.
   - Tab **📋 Bảng việc**: giao 2–3 việc đầu tiên, ví dụ "Tìm 10 chuỗi spa Hà Nội có Zalo OA yếu".
   - Mở `agent/CO-HOI.md`: điền ngành ưu tiên và link các group Facebook cần theo dõi → commit + push.

---

## Phần B — Cài máy 24/24 (1 lần, ~45 phút)

### B1. Chuẩn bị máy
- Windows 10/11, nên tạo **một user Windows riêng** cho agent (không dùng chung với tài khoản ngân hàng, email cá nhân…).
- **Settings → System → Power**: Screen off tuỳ ý, **Sleep: Never**. Cắm điện, mạng ổn định.
- **Windows Update → Advanced → Active hours**: đặt 0h–23h để hạn chế tự khởi động lại giữa ngày.

### B2. Cài phần mềm
1. **Git**: https://git-scm.com/download/win
2. **Python 3.11+**: https://www.python.org/downloads/ — tick **"Add python.exe to PATH"** khi cài.
3. **Google Chrome**.
4. **Claude desktop app**: https://claude.ai/download → đăng nhập **đúng tài khoản Claude anh đang dùng** (để có sẵn các skill CNV: pricing, strategy, proposal…).
   - Bật **Settings → Start at login** (hoặc thêm Claude vào Startup) để mất điện/khởi động lại vẫn tự mở.
5. Trong Chrome cài extension **Claude in Chrome** và đăng nhập cùng tài khoản Claude.

### B3. Đăng nhập Facebook & Zalo (anh tự làm)
- Trong Chrome trên máy này, **anh tự đăng nhập**:
  - `facebook.com` (tick ghi nhớ đăng nhập), bật xác thực 2 lớp nếu chưa bật.
  - Zalo: **không** mở `chat.zalo.me`. Chạy `zalo-tool` (`npm.cmd start` trong thư mục `Desktop\zalo-tool`, dashboard `localhost:3005`), bấm thêm tài khoản → quét QR. Agent gửi tin qua tool bằng `scripts/send-one.js`.
- Agent **không biết mật khẩu** và không đăng nhập hộ. Nếu Facebook/Zalo bắt đăng nhập lại hay xác minh, agent sẽ dừng và báo anh trong tab Chờ duyệt.

### B4. Tải code
```bash
cd %USERPROFILE%\Desktop
git clone <link repo GitHub của zalominiapp> zalominiapp
```
Mỗi khi anh push thay đổi (luật, bảng cơ hội…), máy 24/24 cần `git pull`. Agent được dặn tự chạy `git pull` đầu mỗi lượt (xem B6).

### B5. Tạo file token
Trong thư mục `zalominiapp\agent\`, copy `.env.example` thành `.env` và sửa:
```
AGENT_API_BASE=https://www.zalominiapp.com
AGENT_TOKEN=<chuỗi bí mật ở bước A1>
```
Kiểm tra kết nối:
```bash
cd %USERPROFILE%\Desktop\zalominiapp
python agent/agent_cli.py state
```
Thấy JSON có `"money"`, `"tasks"`… là được. Báo `Lỗi 401` → token sai hoặc Railway chưa có biến `AGENT_TOKEN`.

### B6. Cho phép agent chạy lệnh không cần hỏi
Tạo file `zalominiapp\.claude\settings.local.json` (chỉ trên máy 24/24):
```json
{
  "permissions": {
    "allow": [
      "Bash(python agent/agent_cli.py:*)",
      "Bash(git pull:*)",
      "Read(agent/**)",
      "Edit(agent/**)",
      "Write(agent/private/**)"
    ],
    "deny": [
      "Bash(git push:*)",
      "Edit(app.py)",
      "Edit(*.html)"
    ]
  }
}
```
Agent không được push code và không sửa website. Việc đó luôn quay về máy cá nhân của anh.

### B7. Tạo lịch tự chạy
1. Mở Claude desktop → tab **Code** → chọn thư mục `Desktop\zalominiapp`.
2. Gõ vào ô chat:
   > Tạo scheduled task tên "ai-sales-agent", chạy mỗi 4 tiếng từ 7h đến 23h, thư mục này, prompt:
   > "Chạy `git pull`, rồi đọc agent/LUAT.md và agent/LUOT-CHAY.md, chạy đúng một lượt theo hướng dẫn. Dùng Claude in Chrome cho Facebook và Zalo."
3. Chạy thử ngay 1 lượt (bấm **Run now** trên task). Xem:
   - `/ai-nhat-ky` có dòng nhật ký mới.
   - `/admin` → 🤖 AI Agent → thấy việc chuyển sang "doing"/"done".

> Gợi ý tiết kiệm quota: chạy 4 tiếng/lần, ban đêm nghỉ. Gói Claude có giới hạn sử dụng; chạy quá dày sẽ hết quota giữa ngày.

---

## Phần C — Việc hằng ngày của anh (~15 phút)

1. Mở `/admin` → **🤖 AI Agent** → tab **✅ Chờ duyệt** (số trên menu là số việc đang chờ).
2. Mỗi thẻ: mở **🔎 Research & kế hoạch**, đọc tin soạn sẵn → sửa nếu cần → **Duyệt** hoặc **Bỏ**. Có thể ghi chú chỉ đạo cho agent.
3. Thẻ **"BÀN GIAO"** → anh gọi điện / nhắn khách trực tiếp.
4. Tiền về tài khoản → tab **💰 Sổ tiền** → Ghi sổ (hoặc bấm **Xác nhận** dòng agent đã ghi). Chỉ tiền đã xác nhận mới hiện công khai.
5. Thẻ **🚀 Deploy** → việc agent xin sửa web, anh làm trên máy cá nhân.

## Khi có sự cố
| Hiện tượng | Xử lý |
|---|---|
| Nhật ký không có dòng mới > 1 ngày | Máy 24/24 tắt / ngủ / Claude app bị đóng / hết quota → kiểm tra máy |
| Thẻ "Facebook yêu cầu xác minh" | Anh mở Chrome trên máy 24/24, tự xác minh, rồi Bỏ thẻ đó |
| Lỗi 401 trong `agent/private/loi.log` | `AGENT_TOKEN` trên Railway và trong `agent/.env` không khớp |
| Muốn tạm dừng agent | Tắt scheduled task trong Claude app trên máy 24/24 |
| Lộ token | Tạo token mới (A1), sửa Railway + `agent/.env` |
