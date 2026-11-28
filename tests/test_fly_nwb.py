"""Network-free tests for the fly NWB streaming loader (EXP-FLY06)."""
import io

import numpy as np

from projectv.living.fly_nwb import HTTPRangeFile


class _MockRangeFile(HTTPRangeFile):
    """HTTPRangeFile backed by an in-memory buffer (no network) to test seek/read/caching."""
    def __init__(self, data: bytes, block=64):
        self._data = data
        self.url = "mock"; self.block = block; self.pos = 0; self.cache = {}; self.nreq = 0
        self.size = len(data)

    def _fetch(self, bi):
        if bi in self.cache:
            return self.cache[bi]
        a = bi * self.block; b = min(a + self.block, self.size)
        self.nreq += 1
        self.cache[bi] = self._data[a:b]
        return self.cache[bi]


def test_range_file_read_seek_matches_buffer():
    data = bytes(range(256)) * 10            # 2560 bytes
    f = _MockRangeFile(data, block=64)
    assert f.read(10) == data[:10]
    f.seek(100); assert f.read(50) == data[100:150]
    f.seek(-20, 2); assert f.read() == data[-20:]      # seek from end
    f.seek(0); assert f.read() == data                  # full read


def test_range_file_block_caching_limits_requests():
    data = bytes(range(256)) * 100
    f = _MockRangeFile(data, block=128)
    f.seek(0); f.read(128); n1 = f.nreq
    f.seek(0); f.read(128)                               # same block -> cached
    assert f.nreq == n1                                  # no new request


def test_range_file_is_seekable_readable():
    f = _MockRangeFile(b"abc", block=2)
    assert f.seekable() and f.readable()
    assert f.read() == b"abc"
