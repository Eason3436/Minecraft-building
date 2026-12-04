"""純 Python 的 NBT 讀寫（little-endian／big-endian，未壓縮或 gzip）。

用途：沒有 amulet_nbt 預編譯套件的環境（新版 Python、沒有編譯器的機器）也能讀寫
.mcstructure。介面刻意對齊 structure_builder.py 用到的 amulet_nbt 子集：

    import mini_nbt as n
    root = n.NamedTag(n.CompoundTag({'size': n.ListTag([n.IntTag(3)], 3)}))
    data = root.to_nbt(compressed=False, little_endian=True)
    root = n.load(path_or_bytes, compressed=False, little_endian=True)   # -> NamedTag
    root.compound['size']

數值 tag 是 int／float 的子類、StringTag 是 str 的子類、CompoundTag 是 dict 的子類、
ListTag 是 list 的子類（帶 element_tag_id），所以可以直接當一般 Python 值用。
"""
import gzip
import struct

TAG_END, TAG_BYTE, TAG_SHORT, TAG_INT, TAG_LONG, TAG_FLOAT, TAG_DOUBLE = 0, 1, 2, 3, 4, 5, 6
TAG_BYTE_ARRAY, TAG_STRING, TAG_LIST, TAG_COMPOUND, TAG_INT_ARRAY, TAG_LONG_ARRAY = 7, 8, 9, 10, 11, 12


class ByteTag(int):
    tag_id = TAG_BYTE


class ShortTag(int):
    tag_id = TAG_SHORT


class IntTag(int):
    tag_id = TAG_INT


class LongTag(int):
    tag_id = TAG_LONG


class FloatTag(float):
    tag_id = TAG_FLOAT


class DoubleTag(float):
    tag_id = TAG_DOUBLE


class StringTag(str):
    tag_id = TAG_STRING


class ByteArrayTag(list):
    tag_id = TAG_BYTE_ARRAY


class IntArrayTag(list):
    tag_id = TAG_INT_ARRAY


class LongArrayTag(list):
    tag_id = TAG_LONG_ARRAY


class CompoundTag(dict):
    tag_id = TAG_COMPOUND


class ListTag(list):
    """ListTag(values, element_tag_id)。空清單要給元素型別（Compound = 10）。"""
    tag_id = TAG_LIST

    def __init__(self, values=(), element_tag_id=None):
        super().__init__(values)
        if element_tag_id is None:
            element_tag_id = self[0].tag_id if self else TAG_END
        self.element_tag_id = element_tag_id


class NamedTag:
    def __init__(self, tag=None, name=''):
        self.tag = tag if tag is not None else CompoundTag()
        self.name = name

    @property
    def compound(self):
        return self.tag

    def to_nbt(self, *, compressed=False, little_endian=True):
        out = bytearray()
        w = _Writer(out, '<' if little_endian else '>')
        out.append(self.tag.tag_id)
        w.string(self.name)
        w.payload(self.tag)
        return gzip.compress(bytes(out)) if compressed else bytes(out)

    def save_to(self, path, *, compressed=False, little_endian=True):
        with open(path, 'wb') as f:
            f.write(self.to_nbt(compressed=compressed, little_endian=little_endian))


_FMT = {TAG_BYTE: 'b', TAG_SHORT: 'h', TAG_INT: 'i', TAG_LONG: 'q', TAG_FLOAT: 'f', TAG_DOUBLE: 'd'}
_CLS = {TAG_BYTE: ByteTag, TAG_SHORT: ShortTag, TAG_INT: IntTag, TAG_LONG: LongTag,
        TAG_FLOAT: FloatTag, TAG_DOUBLE: DoubleTag}
_ARR = {TAG_BYTE_ARRAY: ('b', ByteArrayTag), TAG_INT_ARRAY: ('i', IntArrayTag), TAG_LONG_ARRAY: ('q', LongArrayTag)}


class _Writer:
    def __init__(self, out, e):
        self.out, self.e = out, e

    def string(self, s):
        b = str(s).encode('utf-8')
        self.out += struct.pack(self.e + 'H', len(b)) + b

    def payload(self, tag):
        t = tag.tag_id
        if t in _FMT:
            v = int(tag) if t <= TAG_LONG else float(tag)
            if t == TAG_BYTE and v > 127:
                v -= 256
            self.out += struct.pack(self.e + _FMT[t], v)
        elif t == TAG_STRING:
            self.string(tag)
        elif t in _ARR:
            self.out += struct.pack(self.e + 'i', len(tag))
            self.out += struct.pack(f'{self.e}{len(tag)}{_ARR[t][0]}', *tag)
        elif t == TAG_LIST:
            et = tag.element_tag_id
            self.out += struct.pack('b', et) + struct.pack(self.e + 'i', len(tag))
            if et in _FMT and et <= TAG_LONG:       # 大量整數（block_indices）一次打包
                self.out += struct.pack(f'{self.e}{len(tag)}{_FMT[et]}', *[int(v) for v in tag])
            else:
                for v in tag:
                    if v.tag_id != et:
                        raise ValueError('ListTag 內元素型別不一致')
                    self.payload(v)
        elif t == TAG_COMPOUND:
            for k, v in tag.items():
                self.out.append(v.tag_id)
                self.string(k)
                self.payload(v)
            self.out.append(TAG_END)
        else:
            raise ValueError(f'未知的 tag id {t}')


class _Reader:
    def __init__(self, data, e):
        self.d, self.e, self.p = data, e, 0

    def unpack(self, fmt):
        size = struct.calcsize(self.e + fmt)
        v = struct.unpack_from(self.e + fmt, self.d, self.p)
        self.p += size
        return v

    def string(self):
        (n,) = self.unpack('H')
        s = self.d[self.p:self.p + n].decode('utf-8', 'replace')
        self.p += n
        return s

    def payload(self, t):
        if t in _FMT:
            return _CLS[t](self.unpack(_FMT[t])[0])
        if t == TAG_STRING:
            return StringTag(self.string())
        if t in _ARR:
            (n,) = self.unpack('i')
            return _ARR[t][1](self.unpack(f'{n}{_ARR[t][0]}'))
        if t == TAG_LIST:
            et = self.d[self.p]
            self.p += 1
            (n,) = self.unpack('i')
            if et in _FMT and et <= TAG_LONG:
                cls = _CLS[et]
                return ListTag([cls(v) for v in self.unpack(f'{n}{_FMT[et]}')], et)
            return ListTag([self.payload(et) for _ in range(n)], et)
        if t == TAG_COMPOUND:
            out = CompoundTag()
            while True:
                tt = self.d[self.p]
                self.p += 1
                if tt == TAG_END:
                    return out
                name = self.string()
                out[name] = self.payload(tt)
        raise ValueError(f'未知的 tag id {t}')


def load(source, *, compressed=False, little_endian=True):
    """讀檔案路徑或 bytes，回傳 NamedTag。.mcstructure 是未壓縮 little-endian。"""
    data = source if isinstance(source, (bytes, bytearray)) else open(source, 'rb').read()
    if compressed or data[:2] == b'\x1f\x8b':
        data = gzip.decompress(data)
    r = _Reader(data, '<' if little_endian else '>')
    t = data[0]
    r.p = 1
    name = r.string()
    return NamedTag(r.payload(t), name)
