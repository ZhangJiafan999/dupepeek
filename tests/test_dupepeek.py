import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from dupepeek import main, scan


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_content_not_name_or_size(self):
        self.put('a.txt', b'hello')
        self.put('nested/b.txt', b'hello')
        self.put('c.txt', b'world')
        report = scan(self.root)
        self.assertEqual(report['groups'][0]['files'], ['a.txt', os.path.join('nested', 'b.txt')])
        self.assertEqual(report['duplicate_bytes'], 5)
        self.assertFalse(report['errors'])
        self.assertEqual((self.root / 'a.txt').read_bytes(), b'hello')

    def test_empty_and_minimum_size(self):
        self.put('a', b'')
        self.put('b', b'')
        self.assertFalse(scan(self.root)['groups'])
        self.assertEqual(len(scan(self.root, 0)['groups']), 1)
        self.put('c', b'abc')
        self.put('d', b'abc')
        self.assertFalse(scan(self.root, 4)['groups'])

    def test_links_not_double_counted(self):
        source = self.put('a', b'data')
        try:
            os.link(source, self.root / 'hardlink')
            (self.root / 'symlink').symlink_to(source)
            (self.root / 'loop').symlink_to(self.root, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('filesystem does not support links')
        self.assertFalse(scan(self.root)['groups'])

    def test_json_unicode_and_exit_code(self):
        self.put('中文.txt', b'abc')
        self.put('copy.txt', b'abc')
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertEqual(main([str(self.root), '--json']), 0, stream.getvalue())
        self.assertIn('中文.txt', json.loads(stream.getvalue())['groups'][0]['files'])

    def test_invalid_directory(self):
        with self.assertRaises(ValueError):
            scan(self.root / 'missing')

    def test_negative_size(self):
        with self.assertRaises(ValueError):
            scan(self.root, -1)


if __name__ == '__main__':
    unittest.main()
