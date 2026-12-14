"""extract an Adobe Animate .fla (zip whose central directory is off) by walking the local file headers"""
import sys, os, struct, zlib, collections
src, out = sys.argv[1], sys.argv[2]
d = open(src, 'rb').read(); i = 0; n = 0; cnt = collections.Counter()
while True:
    i = d.find(b'PK\x03\x04', i)
    if i < 0: break
    ver, flag, meth, mt, md, crc, csz, usz, nl, el = struct.unpack('<HHHHHIIIHH', d[i + 4:i + 30])
    name = d[i + 30:i + 30 + nl].decode('utf8', 'replace'); p = i + 30 + nl + el
    if flag & 8 and csz == 0:      # sizes in a data descriptor after the data: find it
        j = d.find(b'PK\x07\x08', p)
        csz = struct.unpack('<I', d[j + 8:j + 12])[0]
    data = d[p:p + csz]
    if meth == 8: data = zlib.decompress(data, -15)
    safe = os.path.normpath(name).lstrip('/')
    if not safe.startswith('..') and not name.endswith('/'):
        fp = os.path.join(out, safe); os.makedirs(os.path.dirname(fp) or out, exist_ok=True)
        open(fp, 'wb').write(data); n += 1; cnt[safe.split('/')[0]] += 1
    i = p + csz
print(src.split('/')[-1], n, dict(cnt))
