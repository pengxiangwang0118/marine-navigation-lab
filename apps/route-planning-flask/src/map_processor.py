"""
Map acquisition and rasterization.

Features:
  - Download and cache CartoDB map tiles.
  - Generate a navigable grid using OTSU thresholding and morphological processing.
  - Convert between geographic and pixel coordinates.
  - Snap points to the main ocean using breadth-first search.
"""

import os
import json
import math
import ssl
import time

import cv2
import numpy as np
from collections import deque

# ──────────────────────── tile coordinate utilities ────────────────────────

def deg2num(lat, lon, z):
    n = 2.0 ** z
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def num2deg(x, y, z):
    n = 2.0 ** z
    return (math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n)))),
            x / n * 360 - 180)


# ──────────────────────── map download ────────────────────────

def fetch_map(start, goal, zoom, cache_img='map_cache.png', cache_meta='map_meta.json'):
    """
    Get a map image from the local cache or download it from CartoDB.

    Args:
        start: (lon, lat) start coordinates
        goal:  (lon, lat) destination coordinates
        zoom:  tile zoom level
        cache_img:  cached image path
        cache_meta: cached metadata path

    Returns:
        img: BGR map image
        map_tl: (lon, lat) upper-left map corner
        map_br: (lon, lat) lower-right map corner
    """
    if os.path.exists(cache_img) and os.path.exists(cache_meta):
        meta = json.load(open(cache_meta))
        map_tl = tuple(meta['top_left'])
        map_br = tuple(meta['bottom_right'])
        img = cv2.imread(cache_img)
        if img is not None and np.std(img) > 10:
            print("[map] using local cache")
            return img, map_tl, map_br

    print("[map] download CartoDB base map...")
    d = 0.08
    x0, y1 = deg2num(min(start[1], goal[1]) - d, min(start[0], goal[0]) - d, zoom)
    x1, y0 = deg2num(max(start[1], goal[1]) + d, max(start[0], goal[0]) + d, zoom)

    map_tl = (num2deg(x0, y0, zoom)[1], num2deg(x0, y0, zoom)[0])
    map_br = (num2deg(x1 + 1, y1 + 1, zoom)[1], num2deg(x1 + 1, y1 + 1, zoom)[0])

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    base = "https://basemaps.cartocdn.com/rastertiles/voyager_nolabels/{z}/{x}/{y}.png"
    gray_tile = np.full((256, 256, 3), 170, dtype=np.uint8)

    rows = []
    for y in range(y0, y1 + 1):
        cols = []
        for x in range(x0, x1 + 1):
            tile = None
            for _ in range(3):
                try:
                    req = urllib.request.Request(base.format(z=zoom, x=x, y=y),
                                                headers={'User-Agent': 'Mozilla/5.0'})
                    resp = urllib.request.urlopen(req, context=ctx, timeout=15)
                    tile = cv2.imdecode(np.frombuffer(resp.read(), np.uint8), cv2.IMREAD_COLOR)
                    if tile is not None:
                        break
                except Exception:
                    time.sleep(1.5)
            cols.append(tile if tile is not None else gray_tile)
        rows.append(np.concatenate(cols, axis=1))

    img = np.concatenate(rows, axis=0)
    cv2.imwrite(cache_img, img)
    json.dump({'top_left': map_tl, 'bottom_right': map_br}, open(cache_meta, 'w'))
    return img, map_tl, map_br


# ──────────────────────── rasterization ────────────────────────

def process_map(img, safety_px=3):
    """
    convert the color map to a navigable grid.

    workflow: OTSU binarization → remove bridges by morphological opening → remove false lakes using connected components → safety inflation

    Args:
        img: BGR map image
        safety_px: safety inflation radius (pixels)

    Returns:
        grid: obstacle grid (0=navigable, 1=obstacle)
        ocean: main ocean mask (0/1)
    """
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # OTSU automatic binarization
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    land_mask = cv2.bitwise_not(thresh)

    # fall back to the median threshold when there is too much land
    land_ratio = np.sum(land_mask == 255) / land_mask.size
    if land_ratio > 0.90:
        median_val = np.median(gray)
        _, land_mask = cv2.threshold(gray, median_val, 255, cv2.THRESH_BINARY)

    # remove bridges by morphological opening
    land_clean = cv2.morphologyEx(land_mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

    # connected components: retain the largest water body
    water = (land_clean == 0).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(water, connectivity=4)
    if n <= 1:
        return np.ones_like(land_clean, dtype=np.uint8), np.zeros_like(land_clean)

    largest_label = np.argmax(stats[1:, cv2.CC_STAT_AREA]) + 1
    ocean = (labels == largest_label).astype(np.uint8)

    # final land mask + safety inflation
    land_final = ((land_clean == 255) | (ocean == 0)).astype(np.uint8)
    grid = cv2.dilate(land_final, np.ones((safety_px, safety_px), np.uint8))

    return grid, ocean


# ──────────────────────── coordinate mapping ────────────────────────

def lonlat_to_px(lon, lat, shape, map_tl, map_br):
    h, w = shape
    x = int((lon - map_tl[0]) / (map_br[0] - map_tl[0]) * w)
    y = int((map_tl[1] - lat) / (map_tl[1] - map_br[1]) * h)
    return max(0, min(x, w - 1)), max(0, min(y, h - 1))


def snap_to_ocean(grid, px, ocean):
    """BFS snap: if the target point is outside the main ocean, search for the nearest ocean pixel"""
    if grid[px[1], px[0]] == 0 and ocean[px[1], px[0]] == 1:
        return px
    h, w = grid.shape
    q, vis = deque([px]), {px}
    while q:
        cx, cy = q.popleft()
        if grid[cy, cx] == 0 and ocean[cy, cx] == 1:
            return (cx, cy)
        for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            nxy = (cx + dx, cy + dy)
            if 0 <= nxy[0] < w and 0 <= nxy[1] < h and nxy not in vis:
                vis.add(nxy)
                q.append(nxy)
    return px
