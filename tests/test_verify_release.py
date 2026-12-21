import hashlib
import json
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from verify_release import verify


class VerifyReleaseTests(unittest.TestCase):
    def setUp(self):
        self.pages = {'index.html': b'full edition', 'tldr.html': b'short edition'}
        self.expected = {k: hashlib.sha256(v).hexdigest() for k, v in self.pages.items()}
        self.pages['release-manifest.json'] = json.dumps(self.expected).encode()
        self.reads = []

    def read(self, url):
        parsed = urlsplit(url)
        self.assertTrue(parsed.path.startswith('/repo/'))
        self.assertTrue(parsed.query.startswith('release='))
        self.reads.append(parsed.path)
        return self.pages[parsed.path.rsplit('/', 1)[-1]]

    def test_checks_manifest_and_both_editions(self):
        verify('https://user.github.io/repo/', self.expected, self.read)
        self.assertEqual(self.reads, ['/repo/release-manifest.json', '/repo/index.html', '/repo/tldr.html'])

    def test_previous_deployment_cannot_look_successful(self):
        self.pages['release-manifest.json'] = b'{}'
        with self.assertRaisesRegex(ValueError, 'manifest differs'):
            verify('https://user.github.io/repo', self.expected, self.read)

    def test_distinguishes_fresh_manifest_from_stale_page(self):
        self.pages['tldr.html'] = b'previous release'
        with self.assertRaisesRegex(ValueError, 'tldr.html differs'):
            verify('https://user.github.io/repo', self.expected, self.read)
