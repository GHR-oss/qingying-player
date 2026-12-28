"""生成应用图标：assets/icon.png（512）与 assets/icon.ico（多尺寸 BMP 帧）。

纯标准库：SDF 解析抗锯齿渲染 + 盒式降采样 + ICO(BMP) 封装。
"""
import math
import struct
import zlib

C1 = (75, 139, 255)   # #4b8bff
C2 = (138, 92, 255)   # #8a5cff


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def sd_round_rect(px, py, cx, cy, hw, hh, r):
    qx = abs(px - cx) - (hw - r)
    qy = abs(py - cy) - (hh - r)
    return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r


def sd_segment(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    l2 = vx * vx + vy * vy
    t = 0.0 if l2 == 0 else clamp((wx * vx + wy * vy) / l2, 0.0, 1.0)
    return math.hypot(wx - vx * t, wy - vy * t)


def sd_ellipse(px, py, cx, cy, rx, ry):
    dx, dy = (px - cx) / rx, (py - cy) / ry
    return (math.hypot(dx, dy) - 1.0) * min(rx, ry)


def render(out_size, ss, bg=True):
    """渲染图标，返回 RGBA 字节（行优先）。bg=False 时仅音符、背景透明。"""
    n = out_size * ss
    buf = bytearray(n * n * 4)

    k = 0.88
    u = n / 24.0 * k
    ox = n / 2.0 - 12.6 * n / 24.0 * k
    oy = n / 2.0 - 11.15 * n / 24.0 * k

    def tx(v):
        return v * u + ox

    def ty(v):
        return v * u + oy

    hr = 3.0 * u
    h1 = (tx(7), ty(17))
    h2 = (tx(18), ty(15))
    s1 = (tx(10), ty(17), tx(10), ty(6))
    s2 = (tx(21), ty(15), tx(21), ty(4))
    bm = (tx(10), ty(6), tx(21), ty(4))
    sw = 0.85 * u

    pad = n * 0.055
    hw = hh = n / 2.0 - pad
    radius = n * 0.225

    for y in range(n):
        py = y + 0.5
        row = y * n * 4
        for x in range(n):
            px = x + 0.5
            dn = min(
                sd_ellipse(px, py, h1[0], h1[1], hr, hr * 0.86),
                sd_ellipse(px, py, h2[0], h2[1], hr, hr * 0.86),
                sd_segment(px, py, s1[0], s1[1], s1[2], s1[3]) - sw,
                sd_segment(px, py, s2[0], s2[1], s2[2], s2[3]) - sw,
                sd_segment(px, py, bm[0], bm[1], bm[2], bm[3]) - sw * 1.38,
            )
            fn = clamp(0.5 - dn, 0.0, 1.0) * 0.98

            if not bg:
                i = row + x * 4
                buf[i] = buf[i + 1] = buf[i + 2] = 255
                buf[i + 3] = int(fn * 255)
                continue

            d = sd_round_rect(px, py, n / 2.0, n / 2.0, hw, hh, radius)
            cov = clamp(0.5 - d, 0.0, 1.0)
            if cov <= 0.0:
                continue

            t = clamp((px + py) / (2.0 * n), 0.0, 1.0)
            r = C1[0] + (C2[0] - C1[0]) * t
            g = C1[1] + (C2[1] - C1[1]) * t
            b = C1[2] + (C2[2] - C1[2]) * t

            hx, hy = px - n * 0.26, py - n * 0.2
            hl = clamp(1.0 - math.hypot(hx, hy) / (n * 0.62), 0.0, 1.0) ** 2 * 0.16
            r += (255 - r) * hl
            g += (255 - g) * hl
            b += (255 - b) * hl

            if fn > 0:
                r += (255 - r) * fn
                g += (255 - g) * fn
                b += (255 - b) * fn

            i = row + x * 4
            buf[i] = int(clamp(r, 0, 255))
            buf[i + 1] = int(clamp(g, 0, 255))
            buf[i + 2] = int(clamp(b, 0, 255))
            buf[i + 3] = int(cov * 255)

    if ss == 1:
        return buf
    return box_down(buf, n, out_size, ss)


def box_down(buf, n, f, step):
    out = bytearray(f * f * 4)
    area = step * step
    for y in range(f):
        for x in range(f):
            r = g = b = a = 0
            for dy in range(step):
                base = ((y * step + dy) * n + x * step) * 4
                for dx in range(step):
                    i = base + dx * 4
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
                    a += buf[i + 3]
            o = (y * f + x) * 4
            out[o] = r // area
            out[o + 1] = g // area
            out[o + 2] = b // area
            out[o + 3] = a // area
    return out


def write_png(path, size, rgba):
    raw = bytearray()
    stride = size * 4
    for y in range(size):
        raw.append(0)
        raw += rgba[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def write_ico(path, images):
    """images: [(size, rgba)] → 32 位 BMP 帧的 ICO 文件。"""
    count = len(images)
    header = struct.pack("<HHH", 0, 1, count)
    entries = b""
    blobs = b""
    offset = 6 + 16 * count

    for size, rgba in images:
        dim = 0 if size >= 256 else size
        info = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, 0, 0, 0, 0, 0)
        rows = bytearray()
        stride = size * 4
        for y in range(size - 1, -1, -1):
            row = rgba[y * stride:(y + 1) * stride]
            for x in range(size):
                i = x * 4
                rows += bytes((row[i + 2], row[i + 1], row[i], row[i + 3]))
        mask_stride = ((size + 31) // 32) * 4
        img = info + bytes(rows) + b"\x00" * (mask_stride * size)
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(img), offset)
        blobs += img
        offset += len(img)

    with open(path, "wb") as fh:
        fh.write(header + entries + blobs)


def main():
    write_png("assets/icon.png", 512, render(512, 2))

    sizes = [(16, 4), (24, 4), (32, 3), (48, 3), (64, 3), (128, 2), (256, 2)]
    write_ico("assets/icon.ico", [(s, render(s, ss)) for s, ss in sizes])

    write_png("assets/note.png", 256, render(256, 2, bg=False))


if __name__ == "__main__":
    main()
