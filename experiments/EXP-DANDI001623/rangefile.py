"""Minimal HTTP byte-range file-like object for h5py (remfile substitute).
Read-only, on-demand ranged GETs with a small LRU-ish block cache. No bulk copy."""
import requests, io
class RangeFile(io.RawIOBase):
    def __init__(self, url, block=2*1024*1024):
        self.url=url; self.block=block; self.pos=0; self.cache={}
        self.sess=requests.Session()
        r=self.sess.get(url, headers={"Range":"bytes=0-0"}, timeout=60)
        if r.status_code not in (200,206): raise RuntimeError(f"range not supported {r.status_code}")
        cr=r.headers.get("Content-Range")
        self.size=int(cr.split("/")[-1]) if cr else int(r.headers.get("Content-Length",0))
        self.nbytes_read=0; self.nreq=0
    def readable(self): return True
    def seekable(self): return True
    def seek(self, off, whence=0):
        if whence==0: self.pos=off
        elif whence==1: self.pos+=off
        elif whence==2: self.pos=self.size+off
        return self.pos
    def tell(self): return self.pos
    def _fetch(self, bi):
        if bi in self.cache: return self.cache[bi]
        start=bi*self.block; end=min(start+self.block, self.size)-1
        r=self.sess.get(self.url, headers={"Range":f"bytes={start}-{end}"}, timeout=120)
        data=r.content; self.cache[bi]=data
        self.nbytes_read+=len(data); self.nreq+=1
        if len(self.cache)>64:  # cap cache
            self.cache.pop(next(iter(self.cache)))
        return data
    def readinto(self, b):
        n=len(b); got=self.read(n)
        b[:len(got)]=got; return len(got)
    def read(self, n=-1):
        if n<0: n=self.size-self.pos
        end=min(self.pos+n, self.size)
        out=bytearray()
        p=self.pos
        while p<end:
            bi=p//self.block; off=p%self.block
            blk=self._fetch(bi)
            take=min(len(blk)-off, end-p)
            out+=blk[off:off+take]; p+=take
        self.pos=end
        return bytes(out)
