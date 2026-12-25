"""Run: python3 verify.py. Stdlib integrity, determinism and output-path check."""
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parent


def validate(data):
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    assert len(data) < 1024 * 1024
    pos, tags, compressed = 8, [], bytearray()
    while pos < len(data):
        size = struct.unpack_from('>I', data, pos)[0]
        tag = data[pos+4:pos+8]
        body = data[pos+8:pos+8+size]
        crc = struct.unpack_from('>I', data, pos+8+size)[0]
        assert zlib.crc32(tag + body) & 0xffffffff == crc
        tags.append(tag)
        if tag == b'IHDR':
            assert struct.unpack('>IIBBBBB', body) == (1024, 1024, 8, 6, 0, 0, 0)
        if tag == b'IDAT':
            compressed.extend(body)
        pos += size + 12
    assert pos == len(data) and tags == [b'IHDR', b'IDAT', b'IEND']
    rows = zlib.decompress(compressed)
    assert len(rows) == (1024 * 4 + 1) * 1024
    assert all(rows[y * 4097] == 0 for y in range(1024))
    assert all(rows[y * 4097 + 4:y * 4097 + 4097:4] == b'\xff' * 1024
               for y in range(1024))


if __name__ == '__main__':
    first = (ROOT / 'out/entry.png').read_bytes()
    validate(first)
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, MAKEFUN_OUTPUT_DIR=tmp)
        subprocess.run([sys.executable, '-P', '-s', str(ROOT / 'main.py')],
                       cwd='/', env=env, check=True, timeout=20)
        assert first == (Path(tmp) / 'entry.png').read_bytes()
    broken = bytearray(first)
    broken[45] ^= 1
    try:
        validate(broken)
    except AssertionError:
        pass
    else:
        raise AssertionError('corrupt PNG accepted')
    assert (ROOT / '.makefun/owner.json').read_bytes() == (
        b'{"wallet": "87bZzCYxv3u2WZuWACP8RCbwvBX1hq1Ja7aRiHqW6Hpt"}\n')
    assert (ROOT / '.gitignore').read_bytes() == b'out/\n'
    print('PASS 1024x1024 RGBA; CRCs; decoded rows; corrupt-image rejection; '
          'byte-identical isolated render; exact metadata')
    print('bytes:', len(first))
    print('sha256:', hashlib.sha256(first).hexdigest())
