"""Kiểm tra HTML công khai với SQLite tạm, không gọi production hoặc API ngoài."""
import importlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET


class PublicSEOTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.cwd = os.getcwd()
        cls.source_dir = Path(__file__).resolve().parent
        sys.path.insert(0, str(cls.source_dir))
        os.chdir(cls.temp.name)
        original_isdir = os.path.isdir
        # app chọn /data trên Railway; test luôn dùng dữ liệu tạm trong cwd.
        with patch.dict(os.environ, {'DATABASE_URL': '', 'SECRET_KEY': 'test-only'}), patch(
            'os.path.isdir', side_effect=lambda path: False if str(path) == '/data' else original_isdir(path)
        ):
            cls.module = importlib.import_module('app')
        cls.module.app.config.update(TESTING=True)
        cls.client = cls.module.app.test_client()

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.cwd)
        cls.temp.cleanup()

    def setUp(self):
        conn = self.module.get_db()
        try:
            conn.execute('DELETE FROM posts')
            for title, slug, status, post_type in [
                ('Chi phí Zalo Mini App', 'chi-phi-mini-app', 'published', 'blog'),
                ('Tích điểm cho bán lẻ', 'tich-diem', 'published', 'blog'),
                ('Case F&B', 'case-fnb', 'published', 'case_study'),
                ('Bản nháp riêng tư', 'ban-nhap', 'draft', 'blog'),
                ('Case nháp riêng tư', 'case-nhap', 'draft', 'case_study'),
            ]:
                conn.execute('''INSERT INTO posts
                    (title,slug,status,post_type,content,excerpt,seo_description,seo_title,
                     industry,word_count,views,created_at,published_at,updated_at,faq_data,kpi_data)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (title, slug, status, post_type, '<h2>Nội dung thực tế</h2><p>Flow tích điểm và chăm sóc.</p>',
                     '', '', title + ' chi tiết', 'F&B', 800, 0,
                     '2026-06-01 08:00:00', '2026-06-02 09:00:00', '2026-10-20 10:00:00',
                     json.dumps([{'q': 'Câu hỏi mẫu?', 'a': 'Trả lời mẫu.'}]),
                     json.dumps([{'value': 'Ví dụ', 'label': 'KPI thử nghiệm', 'dir': 'up', 'color': 'green'}])))
            conn.commit()
        finally:
            conn.close()

    def html(self, path):
        response = self.client.get(path)
        try:
            self.assertEqual(response.status_code, 200)
            return response.get_data(as_text=True)
        finally:
            response.close()

    def test_article_is_complete_without_javascript(self):
        html = self.html('/blog/chi-phi-mini-app')
        self.assertIn('<h1 class="post-title" id="post-title">Chi phí Zalo Mini App</h1>', html)
        self.assertIn('<h2>Nội dung thực tế</h2>', html)
        self.assertIn('Trả lời mẫu.', html)
        self.assertIn('href="https://www.zalominiapp.com/blog/chi-phi-mini-app"', html)
        self.assertIn('<meta name="description" content="Nội dung thực tế Flow tích điểm và chăm sóc.">', html)
        self.assertNotIn('fetch(`/api/posts', html)
        self.assertNotIn('style="display:none" id="post-body"', html)
        self.assertIn('href="/blog/tich-diem"', html)

    def test_article_metadata_is_unique(self):
        first = self.html('/blog/chi-phi-mini-app')
        second = self.html('/blog/tich-diem')
        self.assertNotEqual(re.search(r'<title>(.*?)</title>', first)[1], re.search(r'<title>(.*?)</title>', second)[1])
        self.assertNotIn('href="https://www.zalominiapp.com/blog"', second)

    def test_blog_guides_link_only_published_articles(self):
        conn = self.module.get_db()
        conn.execute("UPDATE posts SET slug=? WHERE slug=?", ('dich-vu-khoi-tao-zalo-oa-ban-giao', 'tich-diem'))
        conn.execute("UPDATE posts SET slug=? WHERE slug=?", ('review-proposal-mini-app-truoc-khi-ky', 'ban-nhap'))
        conn.commit()
        conn.close()
        html = self.html('/blog')
        guides = html.split('<div class="topic-guides">', 1)[1].split('<h2 style=', 1)[0]
        self.assertIn('href="/blog/dich-vu-khoi-tao-zalo-oa-ban-giao"', guides)
        self.assertNotIn('/blog/review-proposal-mini-app-truoc-khi-ky', guides)
        self.assertIn('href="/#form-lead"', html)

    def test_structured_data_has_real_dates_and_consistent_author(self):
        html = self.html('/blog/chi-phi-mini-app')
        schemas = [json.loads(item) for item in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]
        article = next(item for item in schemas if item['@type'] == 'Article')
        person = next(item for item in schemas if item['@type'] == 'Person')
        self.assertEqual(person['name'], 'Nguyễn Viết Cường')
        self.assertEqual(person['telephone'], '+84826990868')
        self.assertEqual(article['author']['@id'], person['@id'])
        self.assertTrue(article['datePublished'].startswith('2026-06-02'))
        self.assertTrue(article['dateModified'].startswith('2026-10-20'))
        self.assertEqual(article['mainEntityOfPage']['@id'], 'https://www.zalominiapp.com/blog/chi-phi-mini-app')
        self.assertNotIn('/uploads/avt.png', html)

    def test_home_and_listing_contain_crawlable_links(self):
        for path in ['/', '/blog']:
            html = self.html(path)
            self.assertIn('href="/blog/chi-phi-mini-app"', html)
            self.assertIn('href="/case-study/case-fnb"', html)
            self.assertNotIn('href="/blog/ban-nhap"', html)
            self.assertNotIn('fetch(\'/api/posts', html)

    def test_case_study_is_complete_without_javascript(self):
        html = self.html('/case-study/case-fnb')
        self.assertIn('<h1 class="cs-hero-title" id="cs-hero-title">Case F&amp;B</h1>', html)
        self.assertIn('Nội dung thực tế', html)
        self.assertIn('KPI thử nghiệm', html)
        self.assertIn('href="https://www.zalominiapp.com/case-study/case-fnb"', html)
        self.assertIn('href="/#form-lead"', html)

    def test_unpublished_and_missing_routes_return_real_404(self):
        for path in ['/blog/ban-nhap', '/case-study/case-nhap', '/blog/missing', '/case-study/missing']:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 404)
            self.assertIn('noindex', response.get_data(as_text=True))
            self.assertNotIn('Nội dung thực tế', response.get_data(as_text=True))

    def test_wrong_post_type_redirects_to_its_canonical_route(self):
        for source, target in [('/blog/case-fnb', '/case-study/case-fnb'), ('/case-study/tich-diem', '/blog/tich-diem')]:
            response = self.client.get(source)
            self.assertEqual(response.status_code, 301)
            self.assertEqual(response.headers['Location'], target)

    def test_template_aliases_and_audit_query_are_preserved(self):
        for source, target in [('/index.html', '/'), ('/blog.html', '/blog'), ('/blog-post.html', '/blog'), ('/casestudy.html', '/blog'), ('/audit.html?utm_source=test', '/audit?utm_source=test')]:
            response = self.client.get(source)
            self.assertEqual(response.status_code, 301)
            self.assertEqual(response.headers['Location'], target)
        for path in ['/seo-head.html', '/post-cards.html', '/not-found.html', '/seo.py']:
            self.assertEqual(self.client.get(path).status_code, 404)

    def test_sitemap_uses_only_published_canonical_urls(self):
        response = self.client.get('/sitemap.xml')
        root = ET.fromstring(response.data)
        entries = root.findall('{*}url')
        urls = [entry.find('{*}loc').text for entry in entries]
        self.assertIn('https://www.zalominiapp.com/case-study/case-fnb', urls)
        self.assertNotIn('https://www.zalominiapp.com/blog/case-fnb', urls)
        self.assertFalse(any('nhap' in url for url in urls))
        self.assertEqual(len(urls), len(set(urls)))
        self.assertTrue(all(entry.find('{*}lastmod') is None for entry in entries[:3]))
        self.assertEqual(entries[3].find('{*}lastmod').text, '2026-10-20')

    def test_robots_remains_restrictive_after_server_rendering(self):
        html = self.html('/robots.txt')
        self.assertIn('Disallow: /api/', html)
        self.assertIn('Disallow: /admin', html)

    def test_head_does_not_increment_views(self):
        self.client.head('/blog/tich-diem')
        self.client.get('/blog/tich-diem')
        conn = self.module.get_db()
        try:
            self.assertEqual(conn.execute('SELECT views FROM posts WHERE slug=?', ('tich-diem',)).fetchone()[0], 1)
        finally:
            conn.close()

    def test_titles_attributes_and_json_are_escaped(self):
        title = 'Ví dụ " & </script><script>alert(1)</script>'
        conn = self.module.get_db()
        try:
            conn.execute('UPDATE posts SET title=?,seo_title=? WHERE slug=?', (title, title, 'tich-diem'))
            conn.commit()
        finally:
            conn.close()
        html = self.html('/blog/tich-diem')
        self.assertNotIn('</script><script>alert(1)</script>', html)
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
            json.loads(block)

    def test_helpers_support_dates_plain_text_and_malformed_optional_json(self):
        from seo import content_html, post_context, iso_date
        self.assertEqual(iso_date('Sat, 04 Jul 2026 02:31:17 GMT'), '2026-07-04T02:31:17+00:00')
        self.assertEqual(iso_date('not-a-date'), '')
        self.assertIn('&lt;img', str(content_html('2 <img is text')))
        post, seo = post_context({'title': 'Mẫu', 'slug': 'mau', 'faq_data': 'broken', 'kpi_data': '{}', 'content': 'Nội dung', 'created_at': None})
        self.assertEqual(post['faqs'], [])
        self.assertEqual(post['kpis'], [])
        self.assertNotIn('datePublished', seo['article'])

    def test_empty_listing_and_audit_javascript_placeholders(self):
        conn = self.module.get_db()
        try:
            conn.execute('DELETE FROM posts')
            conn.commit()
        finally:
            conn.close()
        self.assertIn('Chưa có bài viết được xuất bản.', self.html('/blog'))
        # Route audit giữ send_from_directory; chdir về source chỉ cho kiểm tra tĩnh.
        os.chdir(self.source_dir)
        try:
            html = self.html('/audit')
            self.assertIn('{{name}}', html)
            self.assertIn('href="https://www.zalominiapp.com/audit"', html)
        finally:
            os.chdir(self.temp.name)

    def test_homepage_lead_form_uses_working_endpoint(self):
        html = self.html('/')
        self.assertNotIn("fetch('/api/contact'", html)
        self.assertIn("fetch('/api/leads'", html)
        response = self.client.post('/api/leads', json={
            'name': 'Khách thử nghiệm', 'phone': '0000000000', 'brand': 'Demo',
            'note': 'Tư vấn loyalty', 'landing_page': '/', 'utm_source': 'seo-test',
        })
        self.assertEqual(response.status_code, 201)
        conn = self.module.get_db()
        try:
            row = conn.execute('SELECT * FROM leads WHERE id=?', (response.json['id'],)).fetchone()
            self.assertIn('[Brand: Demo]', row['notes'])
            self.assertEqual(row['utm_source'], 'seo-test')
        finally:
            conn.close()


if __name__ == '__main__':
    unittest.main()
