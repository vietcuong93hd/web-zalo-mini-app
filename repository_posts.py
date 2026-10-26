"""Đồng bộ bài do tác vụ biên tập lưu trong Git, không ghi đè bài sửa trong CMS."""
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import re

from seo import plain_text, iso_date

FIELDS = ('title', 'content', 'excerpt', 'industry', 'tags', 'status', 'post_type',
          'focus_keyword', 'seo_title', 'seo_description', 'word_count', 'image_url', 'faq_data')


def fingerprint(data):
    values = {key: data[key] for key in FIELDS}
    return hashlib.sha256(json.dumps(values, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def validate_post(payload, root):
    if not isinstance(payload, dict):
        raise ValueError('Bản ghi phải là JSON object')
    slug = payload.get('slug', '')
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
        raise ValueError('Slug không hợp lệ')
    for key in ('title', 'content', 'focus_keyword', 'seo_title', 'seo_description', 'published_at'):
        if not isinstance(payload.get(key), str) or not payload[key].strip():
            raise ValueError('Thiếu trường ' + key)
    if payload.get('status') != 'published' or payload.get('post_type') != 'blog':
        raise ValueError('Chỉ nhập bài blog đã được duyệt xuất bản trong kho mã')
    if not payload.get('sources') or not all(isinstance(item, dict) and str(item.get('url', '')).startswith('https://') for item in payload['sources']):
        raise ValueError('Thiếu nguồn tham khảo HTTPS')
    image = payload.get('image_url', '')
    if not isinstance(image, str) or not image.startswith('/images/blog/') or '..' in image:
        raise ValueError('Ảnh bìa phải nằm trong images/blog')
    if not (root / image.lstrip('/')).is_file():
        raise ValueError('Chưa có file ảnh bìa')
    for src in re.findall(r'<img\b[^>]*\bsrc=[\"\']([^\"\']+)', payload['content'], re.I):
        if src.startswith('/images/blog/'):
            if '..' in src or not (root / src.lstrip('/')).is_file():
                raise ValueError('Thiếu ảnh trong nội dung')
    date = iso_date(payload['published_at'])
    if not date:
        raise ValueError('Ngày xuất bản không hợp lệ')
    when = datetime.fromisoformat(date)
    if when.tzinfo is None:
        raise ValueError('Ngày xuất bản phải có múi giờ')
    data = {key: payload.get(key) or '' for key in FIELDS}
    data['word_count'] = len(plain_text(data['content']).split())
    data['faq_data'] = json.dumps(payload.get('faq_data') or [], ensure_ascii=False)
    return slug, data, when


def sync_repository_posts(get_db, root, pg_mode=False, now=None):
    root = Path(root)
    directory = root / 'content' / 'posts'
    result = {'inserted': [], 'updated': [], 'skipped': [], 'scheduled': [], 'errors': []}
    if not directory.is_dir():
        return result
    now = now or datetime.now(timezone.utc)
    conn = get_db()
    try:
        id_type = 'SERIAL PRIMARY KEY' if pg_mode else 'INTEGER PRIMARY KEY AUTOINCREMENT'
        conn.execute('CREATE TABLE IF NOT EXISTS repository_post_imports ('
                     'id ' + id_type + ', slug TEXT UNIQUE NOT NULL, '
                     'source_hash TEXT NOT NULL, published_hash TEXT NOT NULL)')
        conn.commit()
        for path in sorted(directory.glob('*.json')):
            try:
                payload = json.loads(path.read_text(encoding='utf-8'))
                slug, data, when = validate_post(payload, root)
                if path.stem != slug:
                    raise ValueError('Tên file phải trùng slug')
                if when > now:
                    result['scheduled'].append(slug)
                    continue
                digest = fingerprint(data)
                existing = conn.execute('SELECT * FROM posts WHERE slug=?', (slug,)).fetchone()
                record = conn.execute('SELECT * FROM repository_post_imports WHERE slug=?', (slug,)).fetchone()
                if record and not existing:
                    raise ValueError('Bài từng nhập đã bị xóa trong CMS; không tự khôi phục')
                if existing:
                    # Bài từ CMS hoặc đã bị sửa tay không được tác vụ ghi đè.
                    if not record or record['source_hash'] == digest:
                        result['skipped'].append(slug)
                        continue
                    if fingerprint(dict(existing)) != record['published_hash']:
                        raise ValueError('Xung đột: bài đã được chỉnh sửa trong CMS')
                    assignments = ','.join(key + '=?' for key in FIELDS)
                    conn.execute('UPDATE posts SET ' + assignments + ', updated_at=? WHERE slug=?',
                                 [data[key] for key in FIELDS] + [now.isoformat(), slug])
                    conn.execute('UPDATE repository_post_imports SET source_hash=?,published_hash=? WHERE slug=?',
                                 (digest, digest, slug))
                    conn.commit()
                    result['updated'].append(slug)
                else:
                    columns = ','.join(('slug',) + FIELDS + ('published_at', 'created_at', 'updated_at'))
                    values = [slug] + [data[key] for key in FIELDS] + [when.isoformat()] * 3
                    conn.execute('INSERT INTO posts (' + columns + ') VALUES (' + ','.join('?' for _ in values) + ')', values)
                    conn.execute('INSERT INTO repository_post_imports (slug,source_hash,published_hash) VALUES (?,?,?)', (slug, digest, digest))
                    conn.commit()
                    result['inserted'].append(slug)
            except Exception as exc:
                conn.rollback()
                result['errors'].append({'file': path.name, 'error': str(exc)})
                logging.getLogger(__name__).warning('Không nhập được bài %s: %s', path.name, exc)
    finally:
        conn.close()
    return result
