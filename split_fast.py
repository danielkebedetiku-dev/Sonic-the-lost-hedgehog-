import os
from PIL import Image

im = Image.open("Metal Sonic.png").convert("RGB").resize((375, 312), Image.NEAREST)
im_q = im.quantize(colors=16, method=Image.FASTOCTREE)
bg_idx = im_q.getpixel((0, 0))

mask = im_q.point(lambda p: 0 if p == bg_idx else 255, mode="1")
w, h = mask.size
raw = mask.tobytes()
stride = (w + 7) // 8

def is_fg(x, y):
    return (raw[y * stride + (x >> 3)] >> (7 - (x & 7))) & 1

visited = bytearray(w * h)
sprites = []

for y in range(h):
    for x in range(w):
        if is_fg(x, y) and not visited[y * w + x]:
            min_x = max_x = x
            min_y = max_y = y
            stack = [(x, y)]
            visited[y * w + x] = 1
            while stack:
                cx, cy = stack.pop()
                if cx < min_x: min_x = cx
                elif cx > max_x: max_x = cx
                if cy < min_y: min_y = cy
                elif cy > max_y: max_y = cy
                for nx in range(max(0, cx-1), min(w, cx+2)):
                    for ny in range(max(0, cy-1), min(h, cy+2)):
                        idx = ny * w + nx
                        if not visited[idx] and is_fg(nx, ny):
                            visited[idx] = 1
                            stack.append((nx, ny))
            bw, bh = max_x - min_x + 1, max_y - min_y + 1
            if 6 <= bw <= 120 and 6 <= bh <= 120:
                sprites.append((min_x, min_y, max_x + 1, max_y + 1))

sprites.sort(key=lambda b: (b[1] // 16, b[0]))

def to_md_4bpp(img_p, pad_w, pad_h, bg):
    canvas = Image.new("P", (pad_w, pad_h), bg)
    ox = max(0, (pad_w - img_p.width) // 2)
    oy = max(0, pad_h - img_p.height)
    canvas.paste(img_p, (ox, oy))
    p = canvas.load()
    out = bytearray()
    for ty in range(0, pad_h, 8):
        for tx in range(0, pad_w, 8):
            for r in range(8):
                for c in range(0, 8, 2):
                    c1, c2 = p[tx+c, ty+r], p[tx+c+1, ty+r]
                    c1 = 0 if c1 == bg else (bg if c1 == 0 else c1)
                    c2 = 0 if c2 == bg else (bg if c2 == 0 else c2)
                    out.append(((c1 & 0xF) << 4) | (c2 & 0xF))
    return out

tiles = bytearray()
title_poses = []

for box in sprites:
    crop = im_q.crop(box)
    if (box[3] - box[1]) > 25 and box[1] > 200:
        title_poses.append(crop)
        continue
    tiles.extend(to_md_4bpp(crop.resize((32, 32), Image.NEAREST), 32, 32, bg_idx))

target = "art/uncompressed/Sonic's art.bin"
orig_len = os.path.getsize(target)
tiles = (tiles + b"\x00" * orig_len)[:orig_len]
open(target, "wb").write(tiles)

if title_poses:
    ts_img = title_poses[-1].resize((64, 64), Image.NEAREST)
    ts_img.save("metal_titlescreen.png")
    ts_target = "art/uncompressed/Sonic and Miles animated background.bin"
    if os.path.exists(ts_target):
        ts_len = os.path.getsize(ts_target)
        ts_tiles = to_md_4bpp(ts_img, 64, 64, bg_idx)
        ts_tiles = (ts_tiles * ((ts_len // len(ts_tiles)) + 1))[:ts_len]
        open(ts_target, "wb").write(ts_tiles)

print("All grafik, titelskärm och Metal Sonic-tiles klara!")
