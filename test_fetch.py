"""Offline regression checks for the FKIE release fallback."""
import hashlib
import io
import json
import lzma
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import fetch


class TagTests(unittest.TestCase):
    def test_missing_release_uses_pinned_tag(self):
        name = 'CVE-2024.json.xz'
        records = [{'id': 'CVE-2024-0001'}, {'id': 'CVE-2024-0002'}]
        expected = json.dumps(dict(timestamp='2026-12-02T01:00:15+00:00', cve_count=2,
                                   feed_name='CVE-2024', source='fkie-cad/nvd-json-data-feeds',
                                   cve_items=records), indent=2).encode()
        archive = io.BytesIO()
        with tarfile.open(fileobj=archive, mode='w:gz') as tar:
            for record in reversed(records):
                obj = tarfile.TarInfo('tag/CVE-2024/CVE-2024-00xx/' + record['id'] + '.json')
                payload = json.dumps(record, indent=2).encode()
                obj.size = len(payload)
                tar.addfile(obj, io.BytesIO(payload))
        archive.seek(0)
        missing = HTTPError('release', 404, 'missing', {}, None)
        with (tempfile.TemporaryDirectory() as tmp,
              patch.object(fetch, 'RAW', Path(tmp)),
              patch.object(fetch, 'UP', Path(tmp)),
              patch.object(fetch, 'FILES', {name: ('release', 'original digest')}),
              patch.object(fetch, 'FEEDS', {name: (2, hashlib.sha256(expected).hexdigest())}),
              patch.object(fetch.subprocess, 'check_output', return_value=fetch.COMMIT),
              patch.object(fetch, 'urlopen', side_effect=[missing, archive]) as request):
            fetch.fetch()
            self.assertEqual(request.call_args.args[0], fetch.TAG_URL)
            path = Path(tmp) / name
            self.assertEqual(lzma.decompress(path.read_bytes()), expected)
            fetch.fetch()
            self.assertEqual(request.call_count, 2)
            path.write_bytes(lzma.compress(expected + b' '))
            self.assertFalse(fetch.valid_input(path))
