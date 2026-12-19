import cv2
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from scipy.interpolate import splprep, splev
import heapq
import math
import urllib.request
import ssl
import time
import os
import json
from collections import deque

# ---------- Chinese font support ----------
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# ==========================================
# 1. parameter configuration
# ==========================================
START_LONLAT = (122.295, 29.848)   # Taohua Island
GOAL_LONLAT  = (122.387, 29.9795)  # Mount Putuo

MAP_ZOOM_LEVEL = 13
SAFETY_RADIUS_PX = 8               # safety inflation radius
CACHE_IMG_FILE = 'map_cache.png'
CACHE_META_FILE = 'map_meta.json'

# ==========================================
# 2. map download (with caching, same as V1)
# ==========================================
def deg2num(lat_deg, lon_deg, zoom):
    lat_rad = math.radians(lat_deg)
    n = 2.0 ** zoom
    xtile = int((lon_deg + 180.0) / 360.0 * n)
    ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return (xtile, ytile)

def num2deg(xtile, ytile, zoom):
    n = 2.0 ** zoom
    lon_deg = xtile / n * 360.0 - 180.0
    lat_rad = math.atan(math.sinh(math.pi * (1 - 2 * ytile / n)))
    lat_deg = math.degrees(lat_rad)
    return (lat_deg, lon_deg)

def fetch_map_with_cache(start_lonlat, goal_lonlat, zoom):
    global MAP_TOP_LEFT, MAP_BOTTOM_RIGHT
    if os.path.exists(CACHE_IMG_FILE) and os.path.exists(CACHE_META_FILE):
        with open(CACHE_META_FILE, 'r') as f:
            meta = json.load(f)
        MAP_TOP_LEFT = tuple(meta['top_left'])
        MAP_BOTTOM_RIGHT = tuple(meta['bottom_right'])
        img = cv2.imread(CACHE_IMG_FILE)
        if img is not None and np.std(img) > 10:
            print("use local map cache")
            return img

    print("download CartoDB unlabeled base map...")
    min_lon = min(start_lonlat[0], goal_lonlat[0]) - 0.08
    max_lon = max(start_lonlat[0], goal_lonlat[0]) + 0.08
    min_lat = min(start_lonlat[1], goal_lonlat[1]) - 0.08
    max_lat = max(start_lonlat[1], goal_lonlat[1]) + 0.08

    x_min, y_max = deg2num(min_lat, min_lon, zoom)
    x_max, y_min = deg2num(max_lat, max_lon, zoom)

    MAP_TOP_LEFT = num2deg(x_min, y_min, zoom)
    MAP_TOP_LEFT = (MAP_TOP_LEFT[1], MAP_TOP_LEFT[0])
    MAP_BOTTOM_RIGHT = num2deg(x_max + 1, y_max + 1, zoom)
    MAP_BOTTOM_RIGHT = (MAP_BOTTOM_RIGHT[1], MAP_BOTTOM_RIGHT[0])

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    base_url = "https://basemaps.cartocdn.com/rastertiles/voyager_nolabels/{z}/{x}/{y}.png"
    row_images = []
    for y in range(y_min, y_max + 1):
        col_images = []
        for x in range(x_min, x_max + 1):
            url = base_url.format(z=zoom, x=x, y=y)
            tile = None
            for attempt in range(3):
                try:
                    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                    resp = urllib.request.urlopen(req, context=ctx, timeout=15)
                    img_array = np.asarray(bytearray(resp.read()), dtype=np.uint8)
                    tile = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
                    if tile is not None:
                        break
                except:
                    time.sleep(1.5)
            if tile is None:
                tile = np.ones((256, 256, 3), dtype=np.uint8) * 170
            col_images.append(tile)
        row_images.append(np.concatenate(col_images, axis=1))
    full_img = np.concatenate(row_images, axis=0)
    cv2.imwrite(CACHE_IMG_FILE, full_img)
    with open(CACHE_META_FILE, 'w') as f:
        json.dump({'top_left': MAP_TOP_LEFT, 'bottom_right': MAP_BOTTOM_RIGHT}, f)
    return full_img

# ==========================================
# 3. combined rasterization: color correction + OTSU + connected components + safety inflation
# ==========================================
def process_map_fusion(img):
    """
    return:
        grid_map : 0 navigable(ocean), 1 obstacle(land+safety distance)
        ocean_mask : 0 land, 1 open water(without inflation)
        other intermediate visualization results
    """
    h, w = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    # 3.1 color prior: vegetation (green)force land, water body (blue/cyan)force ocean
    # green range (H 35-85, S>40, V>40)
    green_mask = cv2.inRange(hsv, (35, 40, 40), (85, 255, 255))
    # blue/cyan range (H 90-130, S>30, V>30) used to identify clear water
    blue_mask = cv2.inRange(hsv, (90, 30, 30), (130, 255, 255))

    # 3.2 OTSU binarization (grayscale)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    # at this point thresh: water=255, land=0 (and V1 same, later inversion)
    otsu_water = (thresh == 255)   # Boolean mask

    # 3.3 color correction OTSU result
    # strategy: if a pixel matches the green mask, force it to land (even if OTSU incorrectly classified as water)
    #        if a pixel matches the blue mask and OTSU classified as land, then trust OTSU (possibly shallow water)
    #        if OTSU classified as water but neither green nor blue, retain OTSU check (possibly a gray shoal)
    land_from_color = green_mask > 0
    water_from_color = blue_mask > 0

    # final ocean mask = OTSU classifies as water and not green vegetation
    refined_water = otsu_water & (~land_from_color)

    # if OTSU classifies as water, and the color prior also indicates water, increase confidence
    # if OTSU classifies as land, but the color prior indicates water, trust the color (improve connectivity of small waterways? retain this for now OTSU land, prevent water from encroaching on land)
    # combined ocean mask
    ocean_mask = refined_water.astype(np.uint8) * 255

    # 3.4 morphological denoising and reconnection across bridges
    # remove isolated noise with a small opening operation
    kernel_noise = np.ones((3, 3), np.uint8)
    ocean_cleaned = cv2.morphologyEx(ocean_mask, cv2.MORPH_OPEN, kernel_noise)

    # connect separated water areas using morphological closing (such as channels interrupted by bridges, close, then open, helps reconnect)
    ocean_closed = cv2.morphologyEx(ocean_cleaned, cv2.MORPH_CLOSE, np.ones((5,5), np.uint8))

    # 3.5 connected-component analysis, retain the largest ocean component (remove inland lakes, rivers)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(ocean_closed, connectivity=4)
    if num_labels <= 1:
        print("warning: no water detected.")
        grid_map = np.ones((h, w), dtype=np.uint8)
        return grid_map, img, (h, w), None, 0, ocean_mask

    areas = stats[1:, cv2.CC_STAT_AREA]
    largest_label = np.argmax(areas) + 1
    main_ocean = (labels == largest_label).astype(np.uint8)  # main ocean is 1, the rest 0

    # land = outside the main ocean
    land_mask_raw = (main_ocean == 0).astype(np.uint8)  # land=1, ocean=0

    # 3.6 reprocess narrow bridges: apply a moderate opening operation to the original land mask, remove narrow bridges, prevent the main ocean from being split
    # apply morphological opening directly to land_mask_raw, but to preserve coastline accuracy, the kernel must not be too large
    kernel_bridge = np.ones((5, 5), np.uint8)
    land_no_bridge = cv2.morphologyEx(land_mask_raw, cv2.MORPH_OPEN, kernel_bridge)
    # rebuild the ocean mask: non-land areas are ocean
    ocean_final = (land_no_bridge == 0).astype(np.uint8)
    # reapply connected-component filtering to the new ocean mask, ensure the main ocean remains the largest component
    num_labels2, labels2, stats2, _ = cv2.connectedComponentsWithStats(ocean_final, connectivity=4)
    if num_labels2 > 1:
        areas2 = stats2[1:, cv2.CC_STAT_AREA]
        largest_label2 = np.argmax(areas2) + 1
        main_ocean = (labels2 == largest_label2).astype(np.uint8)

    # unexpanded ocean mask (without safety inflation)
    pure_ocean_mask = main_ocean

    # 3.7 inflate by the safety distance: dilate land, form a collision barrier
    # land = outside the main ocean
    land_for_inflation = (main_ocean == 0).astype(np.uint8)
    kernel_safety = np.ones((SAFETY_RADIUS_PX, SAFETY_RADIUS_PX), np.uint8)
    land_inflated = cv2.dilate(land_for_inflation, kernel_safety, iterations=1)

    # navigable area = land before inflation
    grid_map = (land_inflated > 0).astype(np.uint8)

    return grid_map, img, (h, w), labels2, largest_label2, pure_ocean_mask

# ==========================================
# 4. coordinate mapping and snapping (reuse V1 logic)
# ==========================================
def lonlat_to_pixel(lon, lat, img_shape):
    h, w = img_shape
    min_lon, max_lat = MAP_TOP_LEFT
    max_lon, min_lat = MAP_BOTTOM_RIGHT
    x = int((lon - min_lon) / (max_lon - min_lon) * w)
    y = int((max_lat - lat) / (max_lat - min_lat) * h)
    return (max(0, min(x, w - 1)), max(0, min(y, h - 1)))

def find_nearest_water_in_ocean(grid, start_px, ocean_mask):
    """BFS snap to navigable water in the original ocean mask"""
    h, w = grid.shape
    sx, sy = start_px
    if grid[sy, sx] == 0 and ocean_mask[sy, sx] == 1:
        return start_px
    q = deque([(sx, sy)])
    visited = set([(sx, sy)])
    dirs = [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]
    while q:
        cx, cy = q.popleft()
        if grid[cy, cx] == 0 and ocean_mask[cy, cx] == 1:
            return (cx, cy)
        for dx, dy in dirs:
            nx, ny = cx+dx, cy+dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in visited:
                visited.add((nx, ny))
                q.append((nx, ny))
    return start_px

# ==========================================
# 5. A* pathfinding
# ==========================================
def heuristic(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

def a_star(grid, start, goal):
    h, w = grid.shape
    open_set = [(0, start)]
    came_from = {}
    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}
    dirs = [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]

    while open_set:
        _, current = heapq.heappop(open_set)
        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            return path[::-1]

        for dx, dy in dirs:
            nx, ny = current[0]+dx, current[1]+dy
            if 0 <= nx < w and 0 <= ny < h and grid[ny, nx] == 0:
                move_cost = 1.414 if dx*dy != 0 else 1.0
                tentative_g = g_score[current] + move_cost
                neighbor = (nx, ny)
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))
    return None

# ==========================================
# 6. main program and visualization
# ==========================================
def main():
    print("1. map acquisition and combined processing...")
    img = fetch_map_with_cache(START_LONLAT, GOAL_LONLAT, MAP_ZOOM_LEVEL)
    grid_map, original_img, img_shape, labels, ocean_label, pure_ocean = process_map_fusion(img)

    start_px = lonlat_to_pixel(START_LONLAT[0], START_LONLAT[1], img_shape)
    goal_px  = lonlat_to_pixel(GOAL_LONLAT[0], GOAL_LONLAT[1], img_shape)
    print(f"2. start pixel: {start_px}, destination pixel: {goal_px}")

    # snap to the main ocean
    start_px = find_nearest_water_in_ocean(grid_map, start_px, pure_ocean)
    goal_px  = find_nearest_water_in_ocean(grid_map, goal_px, pure_ocean)

    print("3. A* pathfinding...")
    t0 = time.time()
    path_px = a_star(grid_map, start_px, goal_px)
    print(f"   elapsed time {time.time()-t0:.2f}s")

    if not path_px:
        print("❌ no path found, check whether the start and destination are in navigable water.")
        plt.imshow(1 - grid_map, cmap='gray')
        plt.plot(start_px[0], start_px[1], 'go', markersize=10)
        plt.plot(goal_px[0], goal_px[1], 'ro', markersize=10)
        plt.title("path planning failed")
        plt.axis('off')
        plt.show()
        return

    print(f"4. number of path points {len(path_px)}, B spline smoothing...")
    x = [p[0] for p in path_px]
    y = [p[1] for p in path_px]
    tck, u = splprep([x, y], s=len(path_px)*2.0)
    u_new = np.linspace(u.min(), u.max(), max(300, len(path_px)))
    x_smooth, y_smooth = splev(u_new, tck)

    # --- visualization 1: occupancy grid (white water, black land + path)---
    plt.figure("Figure 1 - combined occupancy grid", figsize=(8,8))
    # display final grid (white=navigable, black=obstacle)
    plt.imshow(1 - grid_map, cmap='gray')
    plt.plot(start_px[0], start_px[1], 'go', markersize=10, label='start')
    plt.plot(goal_px[0], goal_px[1], 'ro', markersize=10, label='destination')
    plt.title("combined occupancy grid (white=water, black=land+safety distance)")
    plt.legend()
    plt.axis('off')

    # --- visualization 2: original image + path animation ---
    fig2, ax2 = plt.subplots(num="Figure 2 - animated navigation", figsize=(10,8))
    img_rgb = cv2.cvtColor(original_img, cv2.COLOR_BGR2RGB)
    ax2.imshow(img_rgb)
    ax2.plot(start_px[0], start_px[1], 'go', markersize=10, label='start')
    ax2.plot(goal_px[0], goal_px[1], 'ro', markersize=10, label='destination')
    ax2.plot(x, y, 'y--', alpha=0.5, label='A* discrete path')
    ax2.plot(x_smooth, y_smooth, 'r-', linewidth=2, label='smoothed trajectory')

    ship, = ax2.plot([], [], 'r^', markersize=12, markeredgecolor='black', label='ship')

    def init():
        ship.set_data([], [])
        return ship,

    def animate(i):
        ship.set_data([x_smooth[i]], [y_smooth[i]])
        return ship,

    ani = animation.FuncAnimation(fig2, animate, init_func=init,
                                  frames=len(x_smooth), interval=30, blit=True)
    ax2.set_title("Taohua Island → Mount Putuo combined route planning and navigation")
    ax2.legend(loc='upper right')
    ax2.axis('off')
    plt.tight_layout()
    plt.show()

if __name__ == '__main__':
    main()