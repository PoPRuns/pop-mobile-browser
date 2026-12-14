#!/usr/bin/env python3
"""Refresh the published Java runtime fingerprint and invalidate its service-worker cache."""
import hashlib
import re
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    jar = root / 'vendor/freej2me-web/web/freej2me-web.jar'
    doc = root / 'docs/EMULATOR_SOURCE.md'
    worker = root / 'sw-jar.js'
    digest = hashlib.sha256(jar.read_bytes()).hexdigest()
    doc_bytes = doc.read_bytes()
    worker_bytes = worker.read_bytes()
    row = rb'(?m)^(\| `vendor/freej2me-web/web/freej2me-web\.jar` \| `)[0-9a-f]{64}(` \|)'
    cache = rb"(?m)^(const RUNTIME_CACHE = ['\"]pop-mobile-emulator-runtime-[^'\"\r\n]+-v)([0-9]+)(['\"];)[ \t]*\r?$"
    if len(re.findall(row, doc_bytes)) != 1 or len(re.findall(cache, worker_bytes)) != 1:
        raise SystemExit('Expected exactly one runtime fingerprint row and cache declaration; no metadata changed.')
    # Match the declaration only, preserving the existing line endings.
    cache = cache.replace(rb'[ \t]*\r?$', rb'(?=[ \t]*\r?$)')
    new_doc = re.sub(row, lambda m: m[1] + digest.encode('ascii') + m[2], doc_bytes)
    old_version = int(re.search(cache, worker_bytes)[2])
    new_worker = re.sub(cache, lambda m: m[1] + str(old_version + 1).encode('ascii') + m[3], worker_bytes)
    doc.write_bytes(new_doc)
    worker.write_bytes(new_worker)
    print('Emulator SHA-256:', digest)
    print(f'Runtime cache: v{old_version} -> v{old_version + 1}')


if __name__ == '__main__':
    main()
