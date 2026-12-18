"""Tóm tắt điểm nghẽn từ trạng thái thật, không gọi mô hình và không gửi tin."""
from collections import Counter


def build_brief(state):
    approvals = state.get('approvals', [])
    outreach = [a for a in approvals if a.get('kind') in ('message', 'comment', 'post')]
    counts = Counter(a.get('status') for a in outreach)
    ids = lambda status: [a['id'] for a in outreach if a.get('status') == status]
    actions = []
    if state.get('crm', {}).get('work_queue'):
        actions.extend(state['crm']['work_queue'])
    has_crm = 'crm' in state
    if counts['approved'] and not has_crm:
        actions.append({'action': 'send_approved', 'ids': ids('approved'),
                        'instruction': 'Kiểm tra giới hạn kênh và trạng thái mới nhất; chỉ gửi nguyên văn tin đã duyệt. Bị chặn thì bàn giao anh Cường, không thử lặp.'})
    if counts['failed'] and not has_crm:
        actions.append({'action': 'resolve_failed', 'ids': ids('failed'),
                        'instruction': 'Đọc nguyên nhân lỗi, gom báo cáo điểm nghẽn. Chờ anh đưa về duyệt lại; không gửi lại thẻ failed.'})
    if counts['pending'] and not has_crm:
        actions.append({'action': 'review_pending', 'ids': ids('pending'),
                        'instruction': 'Để anh Cường duyệt. Không tạo thêm thẻ trùng khách/nội dung đang chờ.'})
    actions.append({'action': 'check_website_leads',
                    'instruction': 'Đọc leads, loại dữ liệu thử và khách đã có thẻ. Ưu tiên người hỏi mua/đặt dịch vụ; soạn tin riêng, không gửi thẳng.'})
    actions.append({'action': 'research',
                    'instruction': 'Tìm khách theo tín hiệu nhu cầu có nguồn/ngày rõ. Không thấy OA không có nghĩa chưa có OA; mục chưa xác minh ghi chưa rõ, không cộng điểm hoặc bịa điểm yếu.'})
    return {'now': state.get('now'), 'outreach_counts': dict(counts),
            'next_actions': actions,
            'measure': 'Đo tin đã gửi thật, phản hồi do anh ghi nhận, hẹn gọi, đơn đã trả tiền; không lấy số khách tìm được thay doanh thu.'}
