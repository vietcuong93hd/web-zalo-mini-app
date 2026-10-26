"""Kiểm tra tác vụ nhập nội dung với dữ liệu và file hoàn toàn tạm."""
from datetime import datetime, timezone
import importlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from repository_posts import sync_repository_posts


class RepositoryPostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.cwd = os.getcwd()
        os.chdir(cls.temp.name)
        original_isdir = os.path.isdir
        with patch.dict(os.environ, {'DATABASE_URL': '', 'SECRET_KEY': 'test-only'}), patch(
            'os.path.isdir', side_effect=lambda path: False if str(path) == '/data' else original_isdir(path)
        ):
            cls.module = importlib.import_module('app')
        cls.old_db_path = cls.module._DB_PATH
        cls.module._DB_PATH = str(Path(cls.temp.name) / 'repository-tests.db')
        cls.module.init_db()

    @classmethod
    def tearDownClass(cls):
        cls.module._DB_PATH = cls.old_db_path
        os.chdir(cls.cwd)
        cls.temp.cleanup()

    def setUp(self):
        self.files = tempfile.TemporaryDirectory()
        self.addCleanup(self.files.cleanup)
        self.root = Path(self.files.name)
        (self.root / 'content/posts').mkdir(parents=True)
        (self.root / 'images/blog').mkdir(parents=True)
        (self.root / 'images/blog/test.webp').write_bytes(b'test fixture')
        self.now = datetime(2026, 10, 27, tzinfo=timezone.utc)
        self.payload = {
            'slug': 'bai-thu', 'title': 'Bài thử', 'content': '<h2>Hướng dẫn</h2><p>Nội dung.</p>',
            'status': 'published', 'post_type': 'blog', 'focus_keyword': 'từ khóa thử',
            'seo_title': 'Tiêu đề SEO', 'seo_description': 'Mô tả thử nghiệm',
            'image_url': '/images/blog/test.webp', 'published_at': '2026-10-26T08:00:00+07:00',
            'sources': [{'url': 'https://mini.zalo.me/'}],
        }
        conn = self.module.get_db()
        try:
            conn.execute('DELETE FROM posts')
            conn.execute('DROP TABLE IF EXISTS repository_post_imports')
            conn.commit()
        finally:
            conn.close()

    def write(self):
        (self.root / 'content/posts/bai-thu.json').write_text(json.dumps(self.payload, ensure_ascii=False))

    def sync(self):
        return sync_repository_posts(self.module.get_db, self.root, now=self.now)

    def row(self):
        conn = self.module.get_db()
        try:
            row = conn.execute('SELECT * FROM posts WHERE slug=?', ('bai-thu',)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def test_publish_once_and_rerun_is_idempotent(self):
        self.write()
        self.assertEqual(self.sync()['inserted'], ['bai-thu'])
        before = self.row()
        self.assertEqual(self.sync()['skipped'], ['bai-thu'])
        self.assertEqual(self.row(), before)

    def test_missing_images_block_publication(self):
        self.payload['content'] += '<img src="/images/blog/missing.webp" alt="Ảnh lỗi">'
        self.write()
        self.assertTrue(self.sync()['errors'])
        self.assertIsNone(self.row())

    def test_future_post_is_not_published_early(self):
        self.payload['published_at'] = '2026-10-30T08:00:00+07:00'
        self.write()
        self.assertEqual(self.sync()['scheduled'], ['bai-thu'])
        self.assertIsNone(self.row())

    def test_drafts_and_missing_timezone_are_rejected(self):
        for field, value in [('status', 'draft'), ('published_at', '2026-10-26T08:00:00')]:
            original = self.payload[field]
            self.payload[field] = value
            self.write()
            self.assertTrue(self.sync()['errors'])
            self.assertIsNone(self.row())
            self.payload[field] = original

    def test_existing_cms_post_is_not_taken_over(self):
        conn = self.module.get_db()
        try:
            conn.execute('INSERT INTO posts (title,slug,content,status) VALUES (?,?,?,?)',
                         ('Nội dung của chủ web', 'bai-thu', 'Bản sửa tay', 'draft'))
            conn.commit()
        finally:
            conn.close()
        self.write()
        self.assertEqual(self.sync()['skipped'], ['bai-thu'])
        self.assertEqual(self.row()['content'], 'Bản sửa tay')
        self.assertEqual(self.row()['status'], 'draft')

    def test_repository_revision_updates_untouched_import(self):
        self.write()
        self.sync()
        self.payload['content'] = '<h2>Nội dung bổ sung</h2>'
        self.write()
        self.assertEqual(self.sync()['updated'], ['bai-thu'])
        self.assertEqual(self.row()['content'], self.payload['content'])

    def test_cms_edit_blocks_conflicting_repository_revision(self):
        self.write()
        self.sync()
        conn = self.module.get_db()
        try:
            conn.execute('UPDATE posts SET content=? WHERE slug=?', ('Chủ web đã sửa', 'bai-thu'))
            conn.commit()
        finally:
            conn.close()
        self.payload['content'] = 'Nội dung mới trong kho'
        self.write()
        self.assertTrue(self.sync()['errors'])
        self.assertEqual(self.row()['content'], 'Chủ web đã sửa')

    def test_deleted_post_is_not_resurrected(self):
        self.write()
        self.sync()
        conn = self.module.get_db()
        try:
            conn.execute('DELETE FROM posts WHERE slug=?', ('bai-thu',))
            conn.commit()
        finally:
            conn.close()
        self.assertTrue(self.sync()['errors'])
        self.assertIsNone(self.row())

    def test_bad_json_does_not_block_a_valid_post(self):
        self.write()
        (self.root / 'content/posts/broken.json').write_text('{')
        result = self.sync()
        self.assertEqual(result['inserted'], ['bai-thu'])
        self.assertEqual(len(result['errors']), 1)


if __name__ == '__main__':
    unittest.main()
