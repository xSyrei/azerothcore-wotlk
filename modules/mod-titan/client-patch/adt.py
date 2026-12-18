"""Read and write 3.3.5 ADT map tiles: top-level chunks, and each MCNK's header and sub-chunks (in file order).
A tile read and packed again comes out byte for byte the same (build_seething_grotto.py)."""
import struct

HDR_OFS = {'MCVT': 0x14, 'MCNR': 0x18, 'MCLY': 0x1C, 'MCRF': 0x20, 'MCAL': 0x24, 'MCSH': 0x2C, 'MCSE': 0x58,
           'MCLQ': 0x60, 'MCCV': 0x74, 'MCLV': 0x78}
SIZE_OFS = {'MCAL': 0x28, 'MCSH': 0x30, 'MCLQ': 0x64}


def _tag(d, i):
    return d[i:i + 4][::-1].decode('latin1')


class Chunk:
    """An MCNK: header (128 bytes, bytearray) and sub-chunks [(tag, bytes)] in file order."""

    def __init__(self, data):
        self.header = bytearray(data[:128])
        self.subs = []
        i = 128
        while i + 8 <= len(data):
            tag, size = _tag(data, i), struct.unpack_from('<I', data, i + 4)[0]
            real = 448 if tag == 'MCNR' and size == 435 else size      # MCNR's size leaves out its 13-byte pad
            self.subs.append([tag, bytes(data[i + 8:i + 8 + real])])
            i += 8 + real
        self.tail = bytes(data[i:])

    def get(self, tag):
        for t, b in self.subs:
            if t == tag:
                return b
        return None

    def set(self, tag, data, after=None):
        for s in self.subs:
            if s[0] == tag:
                s[1] = bytes(data)
                return
        index = len(self.subs)
        if after:
            index = [s[0] for s in self.subs].index(after) + 1
        self.subs.insert(index, [tag, bytes(data)])

    def u32(self, ofs, value=None):
        if value is None:
            return struct.unpack_from('<I', self.header, ofs)[0]
        struct.pack_into('<I', self.header, ofs, value)

    def pack(self):
        out = bytearray(self.header)
        for tag, data in self.subs:
            pos = 8 + len(out)                                          # from the MCNK tag
            size = 435 if tag == 'MCNR' and len(data) == 448 else len(data)
            if tag in HDR_OFS:
                self.u32(HDR_OFS[tag], pos)
                out[HDR_OFS[tag]:HDR_OFS[tag] + 4] = struct.pack('<I', pos)
            if tag in SIZE_OFS:
                full = len(data) if tag == 'MCSH' else len(data) + 8     # MCAL's and MCLQ's sizes count the header
                out[SIZE_OFS[tag]:SIZE_OFS[tag] + 4] = struct.pack('<I', full)
            out += tag[::-1].encode('latin1') + struct.pack('<I', size) + data
        return bytes(out + self.tail)


class ADT:
    ORDER = ['MVER', 'MHDR', 'MCIN', 'MTEX', 'MMDX', 'MMID', 'MWMO', 'MWID', 'MDDF', 'MODF', 'MH2O']
    MHDR_FIELD = {'MCIN': 1, 'MTEX': 2, 'MMDX': 3, 'MMID': 4, 'MWMO': 5, 'MWID': 6, 'MDDF': 7, 'MODF': 8, 'MFBO': 9,
                  'MH2O': 10, 'MTXF': 11}

    def __init__(self, data):
        self.top, self.chunks, self.order = {}, [], []
        i = 0
        while i + 8 <= len(data):
            tag, size = _tag(data, i), struct.unpack_from('<I', data, i + 4)[0]
            body = data[i + 8:i + 8 + size]
            if tag == 'MCNK':
                self.chunks.append(Chunk(body))
                if 'MCNK' not in self.order:
                    self.order.append('MCNK')
            else:
                self.top[tag] = bytearray(body)
                self.order.append(tag)
            i += 8 + size

    def pack(self):
        out = bytearray()
        mhdr = bytearray(self.top['MHDR'])
        mhdr_data = None
        mcin = bytearray(4096)
        pos = {}
        for tag in self.order:
            if tag == 'MCNK':
                for k, c in enumerate(self.chunks):
                    body = c.pack()
                    struct.pack_into('<II', mcin, 16 * k, len(out), len(body) + 8)
                    out += b'KNCM' + struct.pack('<I', len(body)) + body
                continue
            body = self.top[tag]
            if tag == 'MHDR':
                mhdr_data = len(out) + 8
            pos[tag] = len(out)
            out += tag[::-1].encode('latin1') + struct.pack('<I', len(body)) + body
        for tag, field in self.MHDR_FIELD.items():
            if tag in pos:
                struct.pack_into('<I', mhdr, 4 * field, pos[tag] - mhdr_data)
        out[mhdr_data:mhdr_data + 64] = mhdr
        o = pos['MCIN'] + 8
        out[o:o + 4096] = mcin
        return bytes(out)

    # string tables
    def names(self, tag):
        return [s.decode('latin1') for s in bytes(self.top[tag]).split(b'\0')[:-1]]

    def index_of(self, names_tag, ids_tag, name):
        """The index of name in the MMDX/MMID (or MTEX) table, appending it if missing."""
        if ids_tag is None:                                           # MTEX: index = position in the list
            names = self.names(names_tag)
            for k, n in enumerate(names):
                if n.lower() == name.lower():
                    return k
            self.top[names_tag] += name.encode('latin1') + b'\0'
            return len(names)
        blob = bytes(self.top[names_tag])
        ids = list(struct.unpack(f'<{len(self.top[ids_tag]) // 4}I', self.top[ids_tag]))
        for k, o in enumerate(ids):
            if blob[o:blob.index(b'\0', o)].decode('latin1').lower() == name.lower():
                return k
        ids.append(len(blob))
        self.top[names_tag] += name.encode('latin1') + b'\0'
        self.top[ids_tag] = bytearray(struct.pack(f'<{len(ids)}I', *ids))
        return len(ids) - 1
