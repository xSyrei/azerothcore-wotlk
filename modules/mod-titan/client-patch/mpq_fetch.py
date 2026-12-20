"""Fetch single files out of the game client's MPQs on our CDN with HTTP range requests (a few MB instead of the
whole multi-GB archive): the original files our patch edits (build_northshire_yard.py's map tile).
usage: python3 mpq_fetch.py <file in the MPQ> <out path> [archive ...]   (archives searched in order, newest first)
e.g.   python3 mpq_fetch.py 'World\\Maps\\Azeroth\\Azeroth_32_48.adt' /tmp/a.adt patch-3.MPQ patch-2.MPQ patch.MPQ"""
import bz2, struct, sys, urllib.request, zlib
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from make_mpq import CRYPT, MASK, hash_string, HASH_FILE_KEY, HASH_TABLE_OFFSET, HASH_NAME_A, HASH_NAME_B

BASE = 'https://cdn.projectemberforge.com/client/Data/'


def get(url, start, length):
    req = urllib.request.Request(url, headers={'Range': f'bytes={start}-{start + length - 1}',
                                               'User-Agent': 'mpq-reader'})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    assert len(data) == length, (len(data), length)
    return data


def decrypt(data, key):
    out = bytearray(); seed = 0xEEEEEEEE
    for (v,) in struct.iter_unpack('<I', data[:len(data) // 4 * 4]):
        seed = (seed + CRYPT[0x400 + (key & 0xFF)]) & MASK
        p = v ^ ((key + seed) & MASK); out += struct.pack('<I', p)
        key = ((((~key) << 0x15) + 0x11111111) | (key >> 0x0B)) & MASK
        seed = (p + seed + (seed << 5) + 3) & MASK
    return bytes(out)


class RemoteMPQ:
    def __init__(s, name):
        s.url = BASE + name
        hdr = get(s.url, 0, 44)
        magic, hsize, _, ver, ss, ho, bo, hn, bn = struct.unpack_from('<4sIIHHIIII', hdr)
        assert magic == b'MPQ\x1a', magic
        s.sector = 512 << ss
        hi_block = 0
        if ver >= 1:
            hi_block, ho_hi, bo_hi = struct.unpack_from('<QHH', hdr, 32)
            ho |= ho_hi << 32; bo |= bo_hi << 32
        s.h = list(struct.iter_unpack('<IIHHI', decrypt(get(s.url, ho, hn * 16),
                                                         hash_string('(hash table)', HASH_FILE_KEY))))
        s.b = list(struct.iter_unpack('<IIII', decrypt(get(s.url, bo, bn * 16),
                                                        hash_string('(block table)', HASH_FILE_KEY))))
        s.hi = list(struct.unpack(f'<{bn}H', get(s.url, hi_block, bn * 2))) if hi_block else [0] * bn

    def find(s, name):
        a, b = hash_string(name, HASH_NAME_A), hash_string(name, HASH_NAME_B)
        n = len(s.h); i = hash_string(name, HASH_TABLE_OFFSET) & (n - 1)
        for _ in range(n):
            e = s.h[i]
            if e[4] == MASK:
                return None
            if e[0] == a and e[1] == b and e[4] < len(s.b):
                return e[4]
            i = (i + 1) & (n - 1)
        return None

    @staticmethod
    def unpack(sec):
        kind, body = sec[0], sec[1:]
        if kind == 0x02:
            return zlib.decompress(body)
        if kind == 0x10:
            return bz2.decompress(body)
        raise ValueError(f'compression {kind:#x}')

    def read(s, name):
        bi = s.find(name)
        if bi is None:
            return None
        off, csize, size, flags = s.b[bi]
        off |= s.hi[bi] << 32
        if flags & 0x10000:
            raise ValueError('encrypted file')
        raw = get(s.url, off, csize)
        if flags & 0x01000000:  # single unit
            return raw if csize == size else s.unpack(raw)
        if not flags & 0x200:
            return raw
        ns = (size + s.sector - 1) // s.sector
        offs = struct.unpack_from(f'<{ns + 1}I', raw); out = []
        for k in range(ns):
            sec = raw[offs[k]:offs[k + 1]]
            want = min(s.sector, size - k * s.sector)
            out.append(sec if len(sec) == want else s.unpack(sec))
        return b''.join(out)


if __name__ == '__main__':
    path, out = sys.argv[1], sys.argv[2]
    for arc in sys.argv[3:]:
        data = RemoteMPQ(arc).read(path)
        print(arc, 'found' if data is not None else 'no')
        if data is not None:
            open(out, 'wb').write(data)
            print('wrote', len(data), 'bytes')
            break
