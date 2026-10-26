"""Dữ liệu SEO dùng chung cho các trang công khai, không phụ thuộc JavaScript."""
import json
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import quote, urlsplit

from markupsafe import Markup, escape

SITE_URL = 'https://www.zalominiapp.com'
AUTHOR_IMAGE = SITE_URL + '/images/img_1.webp'


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.hidden = max(0, self.hidden - 1)
        self.parts.append(' ')

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def plain_text(value):
    parser = _Text()
    parser.feed(str(value or ''))
    return ' '.join(''.join(parser.parts).split())


def description(value, limit=165):
    text = plain_text(value)
    if len(text) <= limit:
        return text
    return text[:limit - 1].rsplit(' ', 1)[0] + '…'


def iso_date(value):
    if not value:
        return ''
    if isinstance(value, datetime):
        return value.isoformat()
    text = str(value).strip()
    try:
        return datetime.fromisoformat(text.replace('Z', '+00:00')).isoformat()
    except ValueError:
        try:
            return parsedate_to_datetime(text).isoformat()
        except (ValueError, TypeError, OverflowError):
            return ''


def display_date(value):
    iso = iso_date(value)
    return datetime.fromisoformat(iso).strftime('%d/%m/%Y') if iso else ''


def image_url(value):
    """Chỉ dùng URL ảnh HTTP(S) hoặc đường dẫn nội bộ."""
    value = str(value or '').strip()
    if value.startswith('/') and not value.startswith('//'):
        return SITE_URL + value
    parsed = urlsplit(value)
    if parsed.scheme in ('http', 'https') and parsed.netloc:
        return value
    return AUTHOR_IMAGE


def post_path(post):
    prefix = '/case-study/' if post.get('post_type') == 'case_study' else '/blog/'
    return prefix + quote(str(post['slug']), safe='')


def person_schema():
    return {
        '@context': 'https://schema.org', '@type': 'Person',
        '@id': SITE_URL + '/#person', 'name': 'Nguyễn Viết Cường',
        'url': SITE_URL + '/', 'image': AUTHOR_IMAGE,
        'jobTitle': 'Giám đốc Kinh doanh CNV CDP Hà Nội',
        'telephone': '+84826990868', 'email': 'cuongnv@cnv.vn',
        'knowsAbout': ['Zalo OA', 'Zalo Mini App', 'Loyalty', 'CDP', 'Marketing Automation'],
    }


def page_context(title, desc, path, article=None):
    return {
        'title': title, 'description': desc, 'url': SITE_URL + path,
        'image': image_url(article.get('image_url')) if article else AUTHOR_IMAGE,
        'type': 'article' if article else 'website', 'person': person_schema(),
    }


def content_html(raw, markdown=False):
    raw = str(raw or '')
    # Rich text đã được biên tập trong CMS: giữ mô hình tin cậy hiện có của trình đọc.
    # Không đưa raw qua Jinja lần thứ hai; tiêu đề/metadata và văn bản thuần luôn escape.
    if re.search(r'<[a-z][\s\S]*>', raw, re.I):
        return Markup(raw)
    paragraphs = []
    for block in re.split(r'\n{2,}|-{4,}', raw.replace('\r\n', '\n')):
        if not block.strip():
            continue
        text = str(escape(block.strip()))
        if markdown:
            heading = re.fullmatch(r'(#{2,3}) (.+)', text)
            if heading:
                level = len(heading[1])
                paragraphs.append(f'<h{level}>{heading[2]}</h{level}>')
                continue
            text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
        paragraphs.append('<p>' + text.replace('\n', '<br>') + '</p>')
    return Markup('\n'.join(paragraphs))


def post_context(row):
    post = dict(row)
    post['public_path'] = post_path(post)
    post['summary'] = description(post.get('seo_description') or post.get('excerpt') or post.get('content'))
    post['published_display'] = display_date(post.get('published_at') or post.get('created_at'))
    post['read_minutes'] = max(1, round((post.get('word_count') or 500) / 200))
    post['safe_image'] = image_url(post.get('image_url')) if post.get('image_url') else ''
    post['body_html'] = content_html(post.get('content'), post.get('post_type') == 'case_study')
    post['faqs'] = []
    try:
        items = json.loads(post.get('faq_data') or '[]')
        if isinstance(items, list):
            post['faqs'] = [
                {'q': plain_text(item['q']), 'a': plain_text(item['a'])}
                for item in items if isinstance(item, dict) and item.get('q') and item.get('a')
            ]
    except (ValueError, TypeError):
        pass
    post['kpis'] = []
    try:
        items = json.loads(post.get('kpi_data') or '[]')
        if isinstance(items, list):
            post['kpis'] = [item for item in items if isinstance(item, dict)]
    except (ValueError, TypeError):
        pass
    title = (post.get('seo_title') or post['title']) + ' — ZaloMiniApp.com'
    seo = page_context(title, post['summary'], post['public_path'], article=post)
    seo['article'] = {
        '@context': 'https://schema.org', '@type': 'Article',
        'headline': post['title'], 'description': post['summary'],
        'author': {key: value for key, value in person_schema().items() if key != '@context'},
        'mainEntityOfPage': {'@type': 'WebPage', '@id': seo['url']},
        'image': seo['image'],
    }
    for field, source in [('datePublished', post.get('published_at') or post.get('created_at')),
                          ('dateModified', post.get('updated_at') or post.get('published_at') or post.get('created_at'))]:
        date = iso_date(source)
        if date:
            seo['article'][field] = date
    return post, seo
