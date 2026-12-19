import cv2
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from scipy.interpolate import splprep, splev
import heapq
import math
import urllib.request
import ssl
import time  # added: for network retry delays

# ==========================================
# 1. parameter configuration (fully automatic version, only latitude and longitude are required)
# ==========================================
# mission start and destination
START_LONLAT = (122.295, 29.848)  # Taohua Island
GOAL_LONLAT = (122.387, 29.9795)  # Mount Putuo

# safety inflation radius (pixels), reduce moderately to avoid blocking ports
SAFETY_RADIUS_PX = 8
MAP_ZOOM_LEVEL = 13  # automatic zoom level for online maps, 13 suitable for distances of roughly a dozen kilometers


# ==========================================
# 2. automated online map acquisition and rasterization
# ==========================================
def deg2num(lat_deg, lon_deg, zoom):
    """convert latitude and longitude to tile row and column"""
    lat_rad = math.radians(lat_deg)
    n = 2.0 ** zoom
    xtile = int((lon_deg + 180.0) / 360.0 * n)
    ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return (xtile, ytile)


def num2deg(xtile, ytile, zoom):
    """convert tile row and column to upper-left latitude and longitude"""
    n = 2.0 ** zoom
    lon_deg = xtile / n * 360.0 - 180.0
    lat_rad = math.atan(math.sinh(math.pi * (1 - 2 * ytile / n)))
    lat_deg = math.degrees(lat_rad)
    return (lat_deg, lon_deg)


def fetch_online_map(start_lonlat, goal_lonlat, zoom):
    """automatically calculate the boundary and from CartoDB download and assemble unlabeled map tiles"""
    # add 0.05 degrees of extra margin, keep the start and destination away from the image edges
    min_lon = min(start_lonlat[0], goal_lonlat[0]) - 0.05
    max_lon = max(start_lonlat[0], goal_lonlat[0]) + 0.05
    min_lat = min(start_lonlat[1], goal_lonlat[1]) - 0.05
    max_lat = max(start_lonlat[1], goal_lonlat[1]) + 0.05

    x_min, y_max = deg2num(min_lat, min_lon, zoom)
    x_max, y_min = deg2num(max_lat, max_lon, zoom)

    # record and expose the exact map latitude and longitude bounds, for subsequent coordinate mapping! (replaces manual measurement)
    global MAP_TOP_LEFT, MAP_BOTTOM_RIGHT
    MAP_TOP_LEFT = num2deg(x_min, y_min, zoom)  # return(lat, lon)
    MAP_TOP_LEFT = (MAP_TOP_LEFT[1], MAP_TOP_LEFT[0])  # convert consistently to (lon, lat)
    MAP_BOTTOM_RIGHT = num2deg(x_max + 1, y_max + 1, zoom)
    MAP_BOTTOM_RIGHT = (MAP_BOTTOM_RIGHT[1], MAP_BOTTOM_RIGHT[0])

    # ignore SSL certificate verification for some local network environments
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    row_images = []
    # use CartoDB Voyager unlabeled base map service (without API KEY, without place-name labels)
    base_url = "https://basemaps.cartocdn.com/rastertiles/voyager_nolabels/{z}/{x}/{y}.png"

    for y in range(y_min, y_max + 1):
        col_images = []
        for x in range(x_min, x_max + 1):
            url = base_url.format(z=zoom, x=x, y=y)

            # --- modified section: add network retries with timeouts ---
            max_retries = 3
            tile = None
            for attempt in range(max_retries):
                try:
                    req = urllib.request.Request(url,
                                                 headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
                    # add timeout prevent indefinite waits, causes IncompleteRead
                    resp = urllib.request.urlopen(req, context=ctx, timeout=10)
                    img_array = np.asarray(bytearray(resp.read()), dtype=np.uint8)
                    tile = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
                    if tile is not None:
                        break  # download succeeded, exit the retry loop
                except Exception as e:
                    print(f"  > tiles ({x},{y}) download error: {e}, retrying {attempt + 1}/{max_retries}...")
                    time.sleep(1.5)  # wait briefly before retrying

            if tile is None:
                print(f"warning: tiles ({x},{y}) all load attempts failed, use a light gray placeholder to avoid false boundaries")
                # use a light gray placeholder similar to the water color, avoid strong edges being mistaken for land
                tile = np.ones((256, 256, 3), dtype=np.uint8) * 170

            col_images.append(tile)
            # --- end of changes ---

        row_images.append(np.concatenate(col_images, axis=1))

    return np.concatenate(row_images, axis=0)


def process_map_to_grid(start_lonlat, goal_lonlat):
    img = fetch_online_map(start_lonlat, goal_lonlat, MAP_ZOOM_LEVEL)
    h, w = img.shape[:2]

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # use Canny extract the outlines of islands and land from the online map
    edges = cv2.Canny(gray, 30, 100)

    # connect broken edges using morphological closing
    close_kernel = np.ones((5, 5), np.uint8)
    closed_edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, close_kernel, iterations=2)

    # dilate to form a solid collision barrier (the start and destination are both in the water outside the barrier, A* pathfinding remains within the water, avoid obstacles)
    dilate_kernel = np.ones((SAFETY_RADIUS_PX, SAFETY_RADIUS_PX), np.uint8)
    dilated_grid = cv2.dilate(closed_edges, dilate_kernel, iterations=1)

    # 0 is navigable(ocean), 1 is an obstacle(land and buffer zones)
    grid_map = (dilated_grid > 0).astype(np.uint8)
    return grid_map, img, (h, w)


# ==========================================
# 3. coordinate mapping utilities
# ==========================================
def lonlat_to_pixel(lon, lat, img_shape):
    h, w = img_shape
    min_lon, max_lat = MAP_TOP_LEFT
    max_lon, min_lat = MAP_BOTTOM_RIGHT

    # linear interpolation
    x = int((lon - min_lon) / (max_lon - min_lon) * w)
    y = int((max_lat - lat) / (max_lat - min_lat) * h)

    # boundary limits
    x = max(0, min(x, w - 1))
    y = max(0, min(y, h - 1))
    return (x, y)  # (column index, row index)


# ==========================================
# 4. A* path planning
# ==========================================
def heuristic(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def a_star(grid, start, goal):
    h, w = grid.shape
    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}

    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}

    # 8 movement directions
    directions = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]

    while open_set:
        current = heapq.heappop(open_set)[1]

        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            return path[::-1]  # invert, start to destination

        for dx, dy in directions:
            neighbor = (current[0] + dx, current[1] + dy)
            nx, ny = neighbor

            # check boundaries and obstacles
            if 0 <= nx < w and 0 <= ny < h and grid[ny, nx] == 0:
                # diagonal movement cost is 1.414, straight movement cost is 1
                cost = 1.414 if dx != 0 and dy != 0 else 1.0
                tentative_g = g_score[current] + cost

                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))

    return None  # unreachable


# ==========================================
# 5. main workflow and animation
# ==========================================
def main():
    print("1. automatically downloading the online map and extracting land edges(ensure network connectivity)...")
    grid_map, original_img, img_shape = process_map_to_grid(START_LONLAT, GOAL_LONLAT)

    print("2. mapping coordinates...")
    start_px = lonlat_to_pixel(START_LONLAT[0], START_LONLAT[1], img_shape)
    goal_px = lonlat_to_pixel(GOAL_LONLAT[0], GOAL_LONLAT[1], img_shape)

    print(f"start pixel: {start_px}, destination pixel: {goal_px}")

    # check whether the start or destination is inside an obstacle
    if grid_map[start_px[1], start_px[0]] == 1 or grid_map[goal_px[1], goal_px[0]] == 1:
        print("warning: the start or destination lies in detected land/inside an obstacle area! clearing an exit channel...")
        # clear a larger area around the start and destination to allow a route to open water
        cv2.circle(grid_map, start_px, SAFETY_RADIUS_PX + 5, 0, -1)
        cv2.circle(grid_map, goal_px, SAFETY_RADIUS_PX + 5, 0, -1)

    print("3. start A* path search (because the grid resolution is high, this may take a few seconds)...")
    path_px = a_star(grid_map, start_px, goal_px)

    if not path_px:
        print("pathfinding failed: no valid path found.")
        return

    print(f"4. pathfinding succeeded, discrete points found {len(path_px)} items. smoothing trajectory...")
    x = [p[0] for p in path_px]
    y = [p[1] for p in path_px]

    # use B smooth using a spline curve (s is the smoothing coefficient, adjust based on the number of points)
    tck, u = splprep([x, y], s=len(path_px) * 2.0)
    u_new = np.linspace(u.min(), u.max(), max(300, len(path_px)))
    x_smooth, y_smooth = splev(u_new, tck)

    print("5. generating visualizations...")
    fig, ax = plt.subplots(figsize=(10, 8))

    # draw the base background (show the extracted obstacle grid instead of the original image, for a more rigorous presentation)
    # cmap='Blues' display water in blue, obstacles in dark colors
    ax.imshow(grid_map, cmap='Blues', alpha=0.6)

    # plot the start and destination
    ax.plot(start_px[0], start_px[1], 'go', markersize=10, label='Start (Taohua)')
    ax.plot(goal_px[0], goal_px[1], 'ro', markersize=10, label='Goal (Putuo)')

    # plot the original A* path (dashed line)and the smoothed path (solid line)
    ax.plot(x, y, 'y--', alpha=0.5, label='A* Discrete Path')
    ax.plot(x_smooth, y_smooth, 'r-', linewidth=2, label='Smoothed Ship Trajectory')

    # initialize the animated ship marker
    ship_dot, = ax.plot([], [], 'b^', markersize=12, label='Ship Position')

    def init():
        ship_dot.set_data([], [])
        return ship_dot,

    def animate(i):
        # update ship position
        ship_dot.set_data([x_smooth[i]], [y_smooth[i]])
        return ship_dot,

    # set title and legend
    ax.set_title("Ship Path Planning with Edge Obstacle Avoidance")
    ax.legend(loc='upper right')
    ax.axis('off')  # hide axis ticks

    # create animation
    ani = animation.FuncAnimation(
        fig, animate, init_func=init,
        frames=len(x_smooth), interval=30, blit=True
    )

    # optional: save as gif
    # print("saving animation to ship_trajectory.gif...")
    # ani.save('ship_trajectory.gif', writer='pillow', fps=30)

    plt.tight_layout()
    plt.show()


if __name__ == '__main__':
    main()