"""decode Adobe Animate lossless bitmap .dat (03 05 header, chunked zlib, premultiplied ARGB) -> PNG"""
import sys, struct, zlib, numpy as np
from PIL import Image
def decode(path):
    d = open(path, 'rb').read()
    if d[:2] != b'\x03\x05':
        from io import BytesIO
        return Image.open(BytesIO(d)).convert('RGBA')        # jpeg/png stored as is
    rowb, w, h = struct.unpack('<HHH', d[2:8]); alpha = d[24]
    p = 26; buf = bytearray()
    while p + 2 <= len(d):
        n = struct.unpack('<H', d[p:p + 2])[0]; p += 2
        if n == 0: break
        buf += d[p:p + n]; p += n
    raw = zlib.decompress(bytes(buf))
    a = np.frombuffer(raw[:rowb * h], np.uint8).reshape(h, rowb)[:, :w * 4].reshape(h, w, 4).astype(np.float32)
    A, R, G, B = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    if not alpha: A = np.full_like(A, 255)
    k = np.where(A > 0, 255.0 / np.maximum(A, 1), 0)
    rgb = np.stack([R * k, G * k, B * k], -1) if alpha else np.stack([R, G, B], -1)
    return Image.fromarray(np.dstack([rgb.clip(0, 255), A]).astype(np.uint8), 'RGBA')
if __name__ == '__main__':
    for f in sys.argv[1:]:
        im = decode(f); im.save(f[:-4] + '.png'); print(f.split('/')[-1], im.size)
