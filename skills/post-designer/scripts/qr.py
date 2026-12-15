#!/usr/bin/env python3
"""A small QR code maker. Standard library only.
python3 qr.py "https://example.com" > code.svg
Handles up to 213 characters (versions 1 to 10, medium error correction)."""
import sys

# version: (error words per block, [data words in each block])
BLOCKS = {1: (10, [16]), 2: (16, [28]), 3: (26, [44]), 4: (18, [32] * 2), 5: (24, [43] * 2), 6: (16, [27] * 4),
          7: (18, [31] * 4), 8: (22, [38] * 2 + [39] * 2), 9: (22, [36] * 3 + [37] * 2), 10: (26, [43] * 4 + [44])}
ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}
EXP, LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    EXP[_i], LOG[_x] = _x, _i
    _x = _x << 1 ^ (0x11d if _x & 128 else 0)
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


def ecc(data, n):
    gen = [1]
    for i in range(n):
        nxt = gen + [0]
        for j, g in enumerate(gen):
            if g:
                nxt[j + 1] ^= EXP[LOG[g] + i]
        gen = nxt
    rem = list(data) + [0] * n
    for i in range(len(data)):
        f = rem[i]
        if f:
            for j, g in enumerate(gen):
                if g:
                    rem[i + j] ^= EXP[LOG[g] + LOG[f]]
    return rem[-n:]


MASKS = [lambda r, c: (r + c) % 2 == 0, lambda r, c: r % 2 == 0, lambda r, c: c % 3 == 0, lambda r, c: (r + c) % 3 == 0,
         lambda r, c: (r // 2 + c // 3) % 2 == 0, lambda r, c: r * c % 2 + r * c % 3 == 0,
         lambda r, c: (r * c % 2 + r * c % 3) % 2 == 0, lambda r, c: ((r + c) % 2 + r * c % 3) % 2 == 0]


def bch(v, gen, bits):
    d = v << bits
    while d.bit_length() > bits:
        d ^= gen << d.bit_length() - gen.bit_length()
    return v << bits | d


def penalty(m):
    n, p = len(m), 0
    for lines in (m, list(zip(*m))):
        for row in lines:
            run = 1
            for i in range(1, n + 1):
                if i < n and row[i] == row[i - 1]:
                    run += 1
                else:
                    p += run - 2 if run >= 5 else 0
                    run = 1
            s = "".join("1" if x else "0" for x in row)
            p += 40 * (s.count("10111010000") + s.count("00001011101"))
    for r in range(n - 1):
        for c in range(n - 1):
            p += 3 if m[r][c] == m[r + 1][c] == m[r][c + 1] == m[r + 1][c + 1] else 0
    dark = sum(map(sum, m)) * 100 / n / n
    return p + int(abs(dark - 50) / 5) * 10


def matrix(text):
    raw = text.encode("utf-8")
    for v, (en, bl) in BLOCKS.items():
        cb = 8 if v < 10 else 16
        if 4 + cb + 8 * len(raw) <= 8 * sum(bl):
            break
    else:
        raise ValueError("too long for a QR code here. Use a shorter link.")
    cap = 8 * sum(bl)
    bits = "0100" + format(len(raw), f"0{cb}b") + "".join(format(b, "08b") for b in raw)
    bits += "0" * min(4, cap - len(bits))
    bits += "0" * (-len(bits) % 8)
    words = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    words += [0xEC if i % 2 == 0 else 0x11 for i in range(sum(bl) - len(words))]
    blocks, k = [], 0
    for b in bl:
        blocks.append(words[k:k + b])
        k += b
    errs = [ecc(b, en) for b in blocks]
    out = [b[i] for i in range(max(bl)) for b in blocks if i < len(b)] + [e[i] for i in range(en) for e in errs]
    stream = "".join(format(w, "08b") for w in out)

    n = 17 + 4 * v
    m, used = [[0] * n for _ in range(n)], [[0] * n for _ in range(n)]

    def put(r, c, x):
        if 0 <= r < n and 0 <= c < n:
            m[r][c], used[r][c] = int(x), 1
    for R, C in ((0, 0), (0, n - 7), (n - 7, 0)):
        for r in range(-1, 8):
            for c in range(-1, 8):
                d = max(abs(r - 3), abs(c - 3))
                put(R + r, C + c, d in (0, 1, 3))
    a = ALIGN[v]
    for r in a:
        for c in a:
            if not used[r][c]:
                for y in range(-2, 3):
                    for x in range(-2, 3):
                        put(r + y, c + x, max(abs(y), abs(x)) != 1)
    for i in range(8, n - 8):
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    if v >= 7:
        vi = bch(v, 0x1f25, 12)
        for i in range(18):
            b = vi >> i & 1
            put(i // 3, n - 11 + i % 3, b)
            put(n - 11 + i % 3, i // 3, b)

    def fmt(mask):
        f = bch(0b00 << 3 | mask, 0x537, 10) ^ 0x5412
        for i in range(15):
            b = f >> i & 1
            put(*((i, 8) if i < 6 else (i + 1, 8) if i < 8 else (n - 15 + i, 8)), b)
            put(*((8, n - 1 - i) if i < 8 else (8, 15 - i) if i < 9 else (8, 14 - i)), b)
        put(n - 8, 8, 1)
    fmt(0)
    cells, up, c = [], True, n - 1
    while c > 0:
        if c == 6:
            c -= 1
        for r in (range(n - 1, -1, -1) if up else range(n)):
            for x in (c, c - 1):
                if not used[r][x]:
                    cells.append((r, x))
        up, c = not up, c - 2
    best = None
    for k, fn in enumerate(MASKS):
        fmt(k)
        for i, (r, c) in enumerate(cells):
            b = stream[i] == "1" if i < len(stream) else False
            m[r][c] = int(b ^ fn(r, c))
        p = penalty(m)
        if best is None or p < best[0]:
            best = (p, [row[:] for row in m])
    return best[1]


def svg(text, dark="#111111", light="#ffffff", quiet=4):
    m = matrix(text)
    n = len(m) + 2 * quiet
    path = "".join(f"M{c + quiet} {r + quiet}h1v1h-1z" for r, row in enumerate(m) for c, x in enumerate(row) if x)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" shape-rendering="crispEdges">'
            f'<rect width="{n}" height="{n}" fill="{light}"/><path d="{path}" fill="{dark}"/></svg>')


if __name__ == "__main__":
    print(svg(sys.argv[1]))
