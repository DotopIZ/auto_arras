"""Tool for optimizing clusters of walls into big walls."""

from ..config import MAX_WALL_SIZE, WTC_TRNSP_PX_ID, WC_TRNSP_PX_ID, WALLS_COLOR_COUNT, WALLS_TYPE_COUNT
from PIL import Image, ImageChops
import numpy as np


import heapq

def pick_corner(skip_mask, x, y, s):
    corners = ((x, y), (x+s-1, y), (x, y+s-1), (x+s-1, y+s-1))
    for cx, cy in corners:
        if skip_mask[cy, cx] == 0:
            return cx, cy
    return None


def get_squares(img, trnsp=False, color=None, skip_mask=None):
    if trnsp:
        img = img.point(lambda i: 1 if i == 20 else 0)
    W, H = img.size
    if skip_mask is None:
        skip_mask = np.zeros((H, W), dtype=np.uint8)

    # DP: max side per (x, y) — как раньше
    sq = np.zeros((H + 1, W + 1), dtype=np.uint16)
    pix = img.load()
    for y in range(H - 1, -1, -1):
        for x in range(W - 1, -1, -1):
            if pix[x, y]:
                sq[y, x] = min(sq[y+1, x], sq[y, x+1],
                               sq[y+1, x+1], MAX_WALL_SIZE - 1) + 1

    # Один кандидат на позицию — максимальный размер
    heap = []
    for y in range(H):
        for x in range(W):
            s = int(sq[y, x])
            if s > 0:
                heap.append((-s * s, s, x, y))   # ключ = -new (изначально max)
    heapq.heapify(heap)

    result, wall_count, first = [], 0, True
    while heap:
        neg_new, s, x, y = heapq.heappop(heap)
        recorded = -neg_new
        actual = int((skip_mask[y:y+s, x:x+s] == 0).sum())

        if actual == 0:
            continue                                  # бесполезен, выкидываем
        if actual < recorded:
            heapq.heappush(heap, (-actual, s, x, y))  # ключ устарел, обновляем
            continue

        corner = pick_corner(skip_mask, x, y, s)
        if corner is None:
            continue                                  # все 4 угла грязные — выкидываем, размер не уменьшаем
        sx, sy = corner
        ex = 2 * x + s - 1 - sx
        ey = 2 * y + s - 1 - sy
        skip_mask[y:y+s, x:x+s] = 1
        wall_count += 1
        if color is None:
            result.append(f"wall {sx} {sy} {ex} {ey}")
        elif first:
            first = False
            result.append(f"color_wall {sx} {sy} {ex} {ey} {color}")
        else:
            result.append(f"color_wall {sx} {sy} {ex} {ey}")

    return result, skip_mask, wall_count


def color_squares(img: Image.Image, backgr: bool = False):
    ret = []
    wall_count = 0
    img_width, img_height = img.size
    colors = [[i, 0, Image.new("1", img.size, color=0)] for i in range(WALLS_COLOR_COUNT)]
    for index, pixel in enumerate(img.getdata()):
        if pixel == WC_TRNSP_PX_ID:
            continue
        x = index % img_width
        y = index // img_width
        colors[pixel][1] += 1
        colors[pixel][2].putpixel((x, y), 255)
    colors.sort(key=lambda i: (i[1], i[0]))

    skip_mask = np.zeros((img_height, img_width), dtype=np.uint8)
    color_img = Image.new('1', img.size)
    for color in colors:
        if backgr:
            color_img = ImageChops.logical_or(color[2], color_img)
            sqcode, skip_mask, wall_countr = get_squares(color_img, color=color[0], skip_mask=skip_mask)
        else:
            sqcode, skip_mask, wall_countr = get_squares(color[2], color=color[0], skip_mask=skip_mask)
        wall_count += wall_countr
        ret.extend(sqcode)
    return ret, wall_count


def to_walls(img: Image.Image):
    result = []
    img_width, img_height = img.size
    img_loaded = img.load()
    wall_count = 0
    for y in range(img_height):
        for x in range(img_width):
            pixel = img_loaded[x, y]
            if pixel == 100:
                continue
            wall_count += 1
            result.append(f"wall {x} {y}")
    
    return result, wall_count


def read_schematic(img: Image.Image):
    result = []
    img_width, img_height = img.size
    img_loaded = img.load()
    colors = [Image.new("1", img.size, color=0) for i in range(WALLS_TYPE_COUNT)]
    wall_count = 0
    for index, pixel in enumerate(img.getdata()):
        if pixel == WTC_TRNSP_PX_ID:
            continue
        x = index % img_width
        y = index // img_width
        colors[pixel].putpixel((x, y), 255)
    for i, wtype in enumerate(colors):
        img = wtype.load()
        for y in range(img_height):
            for x in range(img_width):
                pixel = img[x, y]
                if pixel == 0:
                    continue
                if wall_count == 0:
                    result.append(f"type_wall {x} {y} {i}")
                else:
                    result.append(f"type_wall {x} {y}")
                wall_count += 1
    
    return result