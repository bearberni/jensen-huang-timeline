#!/usr/bin/env python3
"""Verify GitHub Pages serves the artifact tested in this run."""
import argparse
import hashlib
import json
from pathlib import Path
from time import sleep
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

EDITIONS = ('index.html', 'tldr.html')
MAX_RESPONSE = 8 * 1024 * 1024

def fetch(url):
    request = Request(url, headers={'Cache-Control': 'no-cache'})
    with urlopen(request, timeout=12) as response:
        body = response.read(MAX_RESPONSE + 1)
    if len(body) > MAX_RESPONSE:
        raise ValueError('Pages response exceeds size limit')
    return body

def verify(base_url, expected, read=fetch):
    url = urlsplit(base_url)
    if url.scheme != 'https' or not url.netloc or url.query or url.fragment:
        raise ValueError('Expected HTTPS Pages base URL')
    base = base_url.rstrip('/') + '/'
    for name in EDITIONS:
        if name not in expected:
            raise ValueError(f'Missing expected digest: {name}')
    # Cache-bust against the expected release, not a random request value.
    revision = hashlib.sha256(json.dumps(expected, sort_keys=True).encode()).hexdigest()
    def content(name):
        return read(f'{base}{name}?release={revision}')
    if json.loads(content('release-manifest.json')) != expected:
        raise ValueError('Live release manifest differs from the tested artifact')
    for name in EDITIONS:
        if hashlib.sha256(content(name)).hexdigest() != expected[name]:
            raise ValueError(f'Live {name} differs from the tested artifact')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('pages_url')
    args = parser.parse_args()
    expected = json.loads(args.manifest.read_text())
    for delay in (0, 5, 10, 15, 20):
        if delay:
            sleep(delay)
        try:
            verify(args.pages_url, expected)
        except (OSError, ValueError) as exc:
            print(f'Pages verification pending: {exc}', flush=True)
        else:
            print('Verified live index.html and tldr.html against the tested release.')
            return
    raise SystemExit('Deployment returned but the tested release could not be verified live.')

if __name__ == '__main__':
    main()
