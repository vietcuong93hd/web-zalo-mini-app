import { db, parseJSON } from "./db.js";

// Built-in templates (outreach to brands exhibiting at trade fairs). Re-seeded on every startup,
// so built-in names always match this file; save under a new name to keep your own variant.
// [Link OA] is a placeholder the user must replace before a campaign can be saved.
const BUILT_IN = [
  {
    kind: "friend",
    name: "Hội chợ – Lời mời kết bạn (trước sự kiện)",
    description: "≤150 ký tự. Dùng cho danh sách brand sắp tham gia hội chợ.",
    content:
      "Chào {ten}, em là {nguoi_gui} – CNV, đối tác Kim Cương Zalo. Thấy {brand} dự {su_kien}, em xin kết bạn gửi ý tưởng thu lead booth ạ.",
  },
  {
    kind: "friend",
    name: "Hội chợ – Lời mời kết bạn (sau sự kiện)",
    description: "Cho brand vừa tham gia hội chợ: pitch chăm sóc lại lead.",
    content:
      "Chào {ten}, em là {nguoi_gui} – CNV, đối tác Kim Cương Zalo. Em có cách giúp {brand} chăm sóc lại khách từ {su_kien} qua Zalo ạ.",
  },
  {
    kind: "friend",
    name: "Hội chợ – Lời mời kết bạn (được CSKH giới thiệu)",
    description: "Khi đầu mối được CSKH/OA của brand giới thiệu.",
    content:
      "Chào {ten}, em là {nguoi_gui} – CNV. Em được CSKH {brand} giới thiệu, xin kết bạn gửi ý tưởng thu khách Zalo cho booth {su_kien} ạ.",
  },
  {
    kind: "campaign",
    name: "Hội chợ – Chào giải pháp (3 bước)",
    description: "Tin 1 ngay sau khi kết bạn → follow-up sau 48 giờ → tin cuối sau 3 ngày nữa. Thay [Link OA] trước khi lưu.",
    content: [
      {
        delay_hours: 0,
        content: `Cảm ơn {ten} đã kết bạn ạ!

Hội chợ nào cũng vậy: booth đông khách nhưng hết sự kiện thì không giữ lại được ai. Bên em giúp {brand} giải bài toán này chỉ bằng 1 mã QR tại booth:

1. Khách quét QR → mở Mini App của chính {brand} trên Zalo → chơi vòng quay / cào voucher
2. Khách quan tâm OA để nhận quà → {brand} có SĐT + Zalo để chăm sóc tiếp
3. Sau hội chợ hệ thống tự gửi tin nhắc dùng voucher, mời mua lại, hoàn toàn trên Zalo OA

Case Mobifone: triển khai 5 ngày, +380% lượt quan tâm OA, hơn 11.000 lượt chơi.

{ten} có muốn em dựng thử 1 bản demo gắn logo {brand} để mình xem luồng khách quét QR không ạ?`,
      },
      {
        delay_hours: 48,
        content: `{ten} ơi, em gửi thêm con số để dễ hình dung: booth 3 ngày có khoảng 1.000–3.000 lượt ghé. Nếu 30% để lại Zalo thì {brand} có ngay vài trăm khách để remarketing, với 4 tin OA miễn phí/khách/tháng.

Em có bộ checklist "Biến booth hội chợ thành khách Zalo" (1 trang). {ten} bấm quan tâm OA bên em là nhận được ngay ạ: [Link OA]`,
      },
      {
        delay_hours: 72,
        content: `Em không làm phiền {ten} thêm nữa ạ. Nếu sau {su_kien} {brand} cần chăm sóc lại danh sách khách hội chợ (gửi voucher, nhắc mua lại tự động trên Zalo) thì cứ nhắn em nhé. Chúc {brand} một kỳ hội chợ thật đông khách!`,
      },
    ],
  },
  {
    kind: "campaign",
    name: "Hội chợ – Chăm sóc sau sự kiện (2 bước)",
    description: "Cho brand vừa tham gia hội chợ: gợi ý chăm sóc lại file lead và đặt chỗ cho kỳ sau.",
    content: [
      {
        delay_hours: 0,
        content: `Cảm ơn {ten} đã kết bạn ạ! {su_kien} vừa rồi {brand} thu được bao nhiêu khách để lại thông tin ạ?

Nếu danh sách đang nằm trong file Excel, bên em có thể giúp mình gửi lời cảm ơn + voucher qua Zalo cho cả danh sách, rồi đưa họ vào hành trình chăm sóc tự động: nhắc dùng voucher, nhắc mua lại, chúc mừng sinh nhật… Em gửi mình cách làm nhé?`,
      },
      {
        delay_hours: 72,
        content: `{ten} ơi, kỳ hội chợ tới {brand} có thể thu khách ngay tại booth bằng 1 mã QR: khách quét → chơi game trên Mini App → quan tâm OA của {brand}. Không cần nhập tay, không mất lead sau sự kiện. Mình có muốn em gửi bản demo để chuẩn bị sớm không ạ?`,
      },
    ],
  },
  {
    kind: "campaign",
    name: "Hội chợ – Nhắc trước sự kiện 7 ngày (1 bước)",
    description: "Gửi cho người đã kết bạn nhưng chưa chốt, khoảng 7 ngày trước sự kiện của brand.",
    content: [
      {
        delay_hours: 0,
        content: `{ten} ơi, còn khoảng 1 tuần nữa là {su_kien} rồi ạ. Bên em vẫn kịp dựng game QR thu khách Zalo cho booth {brand} nếu mình chốt trong tuần này. {ten} cần em gửi lại bản demo không ạ?`,
      },
    ],
  },
];

export function seedTemplates() {
  const insert = db.prepare(
    `INSERT INTO templates (kind, name, content, description) VALUES (?, ?, ?, ?)
     ON CONFLICT (name) DO UPDATE SET kind = excluded.kind, content = excluded.content, description = excluded.description`
  );
  for (const t of BUILT_IN) {
    insert.run(t.kind, t.name, typeof t.content === "string" ? t.content : JSON.stringify(t.content), t.description);
  }
}

export function listTemplates(kind) {
  const rows = kind
    ? db.prepare("SELECT * FROM templates WHERE kind = ? ORDER BY id").all(kind)
    : db.prepare("SELECT * FROM templates ORDER BY id").all();
  return rows.map((t) => ({ ...t, content: t.kind === "campaign" ? parseJSON(t.content, []) : t.content }));
}

export function saveTemplate({ kind, name, content, description }) {
  if (!["friend", "campaign"].includes(kind)) throw new Error("Loại mẫu không hợp lệ");
  if (!name?.trim()) throw new Error("Thiếu tên mẫu");
  db.prepare(
    `INSERT INTO templates (kind, name, content, description) VALUES (?, ?, ?, ?)
     ON CONFLICT (name) DO UPDATE SET kind = excluded.kind, content = excluded.content, description = excluded.description`
  ).run(kind, name.trim(), typeof content === "string" ? content : JSON.stringify(content), description || "");
}

export function deleteTemplate(id) {
  db.prepare("DELETE FROM templates WHERE id = ?").run(id);
}
