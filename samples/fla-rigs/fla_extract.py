"""Extract an Adobe Animate .fla (XFL in a zip). Animate's zips often have a broken central directory, so this walks
the LOCAL file headers instead. Handles stored and deflated entries, and the data-descriptor flag.
Usage: python3 fla_extract.py <file.fla> <out_dir>"""
import sys, os, struct, zlib
src, out = sys.argv[1], sys.argv[2]
data = open(src, 'rb').read(); i = 0; n = 0
while True:
    i = data.find(b'PK\x03\x04', i)
    if i < 0: break
    ver, flag, meth, mt, md, crc, csz, usz, nl, xl = struct.unpack('<HHHHHIIIHH', data[i + 4:i + 30])
    name = data[i + 30:i + 30 + nl].decode('utf-8', 'replace'); p = i + 30 + nl + xl
    if flag & 8 and csz == 0:                     # sizes live in a data descriptor after the data
        j = data.find(b'PK\x07\x08', p); csz = struct.unpack('<I', data[j + 8:j + 12])[0] if j > 0 else 0
    raw = data[p:p + csz]
    try: body = raw if meth == 0 else zlib.decompress(raw, -15)
    except Exception as e: print('skip', name, e); i = p; continue
    if not name.endswith('/'):
        fp = os.path.join(out, name); os.makedirs(os.path.dirname(fp), exist_ok=True); open(fp, 'wb').write(body); n += 1
    i = p + csz
print('extracted', n, 'files to', out)
