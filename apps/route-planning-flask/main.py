"""
Intelligent marine path planning — final version.
Combines V1 (OTSU and connected-component rasterization) with V3
(two-panel visualization and animation playback).
Map source: CartoDB Voyager unlabeled base map.
Algorithm: A* with B-spline trajectory smoothing.
"""

import os, re, json, math, time, ssl, sys
import cv2
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from scipy.interpolate import splprep, splev
from collections import deque
import heapq
import urllib.request

if getattr(sys, 'frozen', False):
    os.chdir(os.path.dirname(sys.executable))

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# ──────────────────────── parameters ────────────────────────
START_LONLAT = (122.295, 29.848)    # Taohua Island
GOAL_LONLAT  = (122.387, 29.9795)   # Mount Putuo

ZOOM         = 13
SAFETY_PX    = 3                    # safety inflation radius (pixels)
CACHE_IMG    = 'map_cache.png'
CACHE_META   = 'map_meta.json'

# ──────────────────────── ship parameters (Mariner) ────────────────────────
SHIP_L       = 160.0                # ship length (m)
SHIP_B       = 21.0                 # ship beam (m)
SHIP_K       = 0.5                  # turning index
SHIP_T       = 1.0                  # response index
SHIP_A       = 0.4                  # nonlinear coefficient
SHIP_U0      = 10.0 * 0.5144        # initial speed (m/s, 10 knots)
MAX_RUDDER   = np.radians(35)       # maximum rudder angle (rad)
RUDDER_RATE  = np.radians(2.5)      # rudder rate (rad/s)

# PID control parameters
PID_KP       = 1.0
PID_KI       = 0.01
PID_KD       = 5.0

# wind and current disturbance parameters
V_WIND       = 5.0                  # wind speed (m/s)
PSI_WIND     = np.pi / 4            # wind direction (rad, northeast wind)
V_CURRENT    = 0.5                  # current speed (m/s, approximately 1 knots)
PSI_CURRENT  = 0.0                  # current direction (rad, due north)

# simulation parameters
SIM_DT       = 0.1                  # simulation time step (s)
WP_SWITCH_M  = 200.0                # waypoint switching radius (m)
WP_INTERVAL  = 500.0                # waypoint spacing (m)


# ──────────────────────── helper functions ────────────────────────
def normalize_angle(a):
    """normalize angle to [-pi, pi]"""
    return (a + np.pi) % (2 * np.pi) - np.pi

def get_m_per_px(lat, zoom):
    """calculate meters per pixel at the given latitude and zoom level"""
    return 156543.03 * np.cos(np.radians(lat)) / (2 ** zoom)

M_PER_PX = get_m_per_px(29.9, ZOOM)  # approximately 19 m/px at zoom=13, lat=29.9°N

def px_to_m(px):
    return px * M_PER_PX

def m_to_px(m):
    return m / M_PER_PX


# ──────────────────────── map download ────────────────────────
def deg2num(lat, lon, z):
    n = 2.0 ** z
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)

def num2deg(x, y, z):
    n = 2.0 ** z
    return (math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n)))),
            x / n * 360 - 180)

def fetch_map(start, goal, zoom):
    global MAP_TL, MAP_BR
    if os.path.exists(CACHE_IMG) and os.path.exists(CACHE_META):
        meta = json.load(open(CACHE_META))
        MAP_TL, MAP_BR = tuple(meta['top_left']), tuple(meta['bottom_right'])
        img = cv2.imread(CACHE_IMG)
        if img is not None and np.std(img) > 10:
            print("[map] using local cache")
            return img

    print("[map] download CartoDB base map...")
    d = 0.08
    x0, y1 = deg2num(min(start[1], goal[1]) - d, min(start[0], goal[0]) - d, zoom)
    x1, y0 = deg2num(max(start[1], goal[1]) + d, max(start[0], goal[0]) + d, zoom)

    MAP_TL = (num2deg(x0, y0, zoom)[1], num2deg(x0, y0, zoom)[0])
    MAP_BR = (num2deg(x1 + 1, y1 + 1, zoom)[1], num2deg(x1 + 1, y1 + 1, zoom)[0])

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
    cv2.imwrite(CACHE_IMG, img)
    json.dump({'top_left': MAP_TL, 'bottom_right': MAP_BR}, open(CACHE_META, 'w'))
    return img


# ──────────────────────── rasterization ────────────────────────
def process_map(img):
    """
    OTSU binarization → remove bridges by morphological opening → remove false lakes using connected components → safety inflation with a small radius
    return: grid_map (0=navigable, 1=obstacle), main_ocean (main ocean mask)
    """
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # OTSU automatic binarization (water is dark, land is bright)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    land_mask = cv2.bitwise_not(thresh)  # land=255, water=0

    # fall back to the median threshold when there is too much land
    land_ratio = np.sum(land_mask == 255) / land_mask.size
    if land_ratio > 0.90:
        median_val = np.median(gray)
        _, land_mask = cv2.threshold(gray, median_val, 255, cv2.THRESH_BINARY)

    # remove bridges by morphological opening (3×3)
    land_clean = cv2.morphologyEx(land_mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

    # connected components: retain the largest body of water as the main ocean
    water = (land_clean == 0).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(water, connectivity=4)
    if n <= 1:
        return np.ones_like(land_clean, dtype=np.uint8), np.zeros_like(land_clean)

    largest_label = np.argmax(stats[1:, cv2.CC_STAT_AREA]) + 1
    main_ocean = (labels == largest_label).astype(np.uint8)

    # final land mask = original land or areas outside the main ocean
    land_final = ((land_clean == 255) | (main_ocean == 0)).astype(np.uint8)

    # safety inflation with a small radius
    land_inflated = cv2.dilate(land_final, np.ones((SAFETY_PX, SAFETY_PX), np.uint8))
    return land_inflated, main_ocean


# ──────────────────────── coordinate utilities ────────────────────────
def lonlat_to_px(lon, lat, shape):
    h, w = shape
    x = int((lon - MAP_TL[0]) / (MAP_BR[0] - MAP_TL[0]) * w)
    y = int((MAP_TL[1] - lat) / (MAP_TL[1] - MAP_BR[1]) * h)
    return max(0, min(x, w - 1)), max(0, min(y, h - 1))

def snap_to_ocean(grid, px, ocean):
    """BFS snap: if px outside the main ocean, search for the nearest ocean pixel"""
    if grid[px[1], px[0]] == 0 and ocean[px[1], px[0]] == 1:
        return px
    h, w = grid.shape
    q, vis = deque([px]), {px}
    while q:
        cx, cy = q.popleft()
        if grid[cy, cx] == 0 and ocean[cy, cx] == 1:
            return (cx, cy)
        for dx, dy in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
            nxy = (cx + dx, cy + dy)
            if 0 <= nxy[0] < w and 0 <= nxy[1] < h and nxy not in vis:
                vis.add(nxy)
                q.append(nxy)
    return px


# ──────────────────────── A* pathfinding ────────────────────────
def a_star(grid, start, goal):
    h, w = grid.shape
    open_set = [(0, start)]
    came_from, g = {}, {start: 0}
    dirs = [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]

    while open_set:
        _, cur = heapq.heappop(open_set)
        if cur == goal:
            path = []
            while cur in came_from:
                path.append(cur)
                cur = came_from[cur]
            path.append(start)
            return path[::-1]

        for dx, dy in dirs:
            nx, ny = cur[0] + dx, cur[1] + dy
            if 0 <= nx < w and 0 <= ny < h and grid[ny, nx] == 0:
                ng = g[cur] + (1.414 if dx and dy else 1.0)
                nb = (nx, ny)
                if ng < g.get(nb, float('inf')):
                    g[nb] = ng
                    came_from[nb] = cur
                    heapq.heappush(open_set, (ng + math.hypot(nx - goal[0], ny - goal[1]), nb))
    return None


# ──────────────────────── smoothing ────────────────────────
def smooth_path(path, n_pts=300):
    x, y = zip(*path)
    tck, _ = splprep([x, y], s=len(path) * 2.0)
    u = np.linspace(0, 1, max(n_pts, len(path)))
    return splev(u, tck)


# ──────────────────────── waypoint extraction ────────────────────────
def extract_waypoints(path, interval_m=WP_INTERVAL):
    """from A* extract equally spaced waypoints from the path (pixel coordinates)"""
    xs, ys = smooth_path(path, n_pts=max(500, len(path) * 3))
    # calculate cumulative arc length
    dxs = np.diff(xs)
    dys = np.diff(ys)
    seg_len = np.sqrt(dxs**2 + dys**2)
    cum_len = np.concatenate([[0], np.cumsum(seg_len)])
    total_len = cum_len[-1]
    # sample at equal intervals
    interval_px = m_to_px(interval_m)
    n_wp = max(2, int(total_len / interval_px) + 1)
    sample_dist = np.linspace(0, total_len, n_wp)
    wp_x = np.interp(sample_dist, cum_len, xs)
    wp_y = np.interp(sample_dist, cum_len, ys)
    waypoints = list(zip(wp_x, wp_y))
    print(f"[waypoint] extract {len(waypoints)} waypoints, spacing≈{interval_m}m")
    return waypoints


# ──────────────────────── KT model simulation ────────────────────────
def kt_simulate(waypoints, grid, start, goal):
    """
    KT model + PID heading control + wind and current disturbances
    simulate the ship following waypoints in sequence
    """
    from scipy.integrate import odeint

    # convert waypoints to metric coordinates (using the start as the origin)
    wp_m = [(px_to_m(wp[0] - start[0]), px_to_m(wp[1] - start[1])) for wp in waypoints]
    # set the start to (0,0)
    wp_m[0] = (0.0, 0.0)

    # initial state: [v, r, psi, x, y, u]
    psi0 = np.arctan2(wp_m[1][1] - wp_m[0][1], wp_m[1][0] - wp_m[0][0])
    state = [0.0, 0.0, psi0, 0.0, 0.0, SHIP_U0]

    # logging containers
    log_t, log_x, log_y, log_psi, log_u, log_delta, log_v = [], [], [], [], [], [], []
    log_psi_desired = []

    wp_idx = 1  # current target waypoint
    t = 0.0
    integral = 0.0
    prev_error = 0.0
    delta = 0.0  # current rudder angle

    max_steps = int(50000 / SIM_DT)  # prevent an infinite loop
    step = 0

    while wp_idx < len(wp_m) and step < max_steps:
        v, r, psi, x, y, u = state

        # desired heading
        dx_wp = wp_m[wp_idx][0] - x
        dy_wp = wp_m[wp_idx][1] - y
        psi_desired = np.arctan2(dy_wp, dx_wp)

        # PID heading control
        error = normalize_angle(psi_desired - psi)
        integral += error * SIM_DT
        # limit the integral to prevent windup
        integral = np.clip(integral, -np.pi, np.pi)
        derivative = (error - prev_error) / SIM_DT
        delta_cmd = PID_KP * error + PID_KI * integral + PID_KD * derivative
        delta_cmd = np.clip(delta_cmd, -MAX_RUDDER, MAX_RUDDER)
        prev_error = error

        # KT equations of motion (including wind and current disturbances)
        def kt_eq(state, t_local, delta_cmd):
            v, r, psi, x, y, u = state

            # rudder angle limits
            delta_use = np.clip(delta_cmd, -MAX_RUDDER, MAX_RUDDER)

            # KT equation
            drdt = (SHIP_K * delta_use - (1 + SHIP_A * abs(r)) * r) / SHIP_T

            # speed loss
            dudt = -0.02 * u * abs(r) - 0.005 * u * delta_use**2

            # sway velocity
            dvdt = 0.15 * r * u - 0.25 * v

            # wind and current disturbance forces
            # wind force (simplified lateral force)
            Fy_wind = 0.5 * 1.225 * 0.8 * (SHIP_B * 5.0) * V_WIND**2 * np.sin(PSI_WIND - psi)
            # current effect (velocity superposition)
            u_eff = u + V_CURRENT * np.cos(PSI_CURRENT - psi)
            v_eff = v + V_CURRENT * np.sin(PSI_CURRENT - psi)

            # adjust sway velocity for wind force
            dvdt += Fy_wind / (SHIP_L * SHIP_B * 8.0 * 1.025)  # simplified mass

            # position change (including current)
            dpsidt = r
            dxdt = u_eff * np.cos(psi) - v_eff * np.sin(psi)
            dydt = u_eff * np.sin(psi) + v_eff * np.cos(psi)

            return [dvdt, drdt, dpsidt, dxdt, dydt, dudt]

        # integrate one step
        new_state = odeint(kt_eq, state, [0, SIM_DT], args=(delta_cmd,))[-1]
        state = new_state
        v, r, psi, x, y, u = state
        t += SIM_DT
        step += 1

        # record
        log_t.append(t)
        log_x.append(x)
        log_y.append(y)
        log_psi.append(np.degrees(psi))
        log_psi_desired.append(np.degrees(psi_desired))
        log_u.append(u)
        log_delta.append(np.degrees(delta_cmd))
        log_v.append(v)

        # waypoint switching
        dist_to_wp = np.sqrt((x - wp_m[wp_idx][0])**2 + (y - wp_m[wp_idx][1])**2)
        if dist_to_wp < WP_SWITCH_M:
            wp_idx += 1

        # safety check: simulation timeout
        if t > 10000:
            print(f"[KT simulation] warning: simulation timeout ({t:.0f}s), terminate early")
            break

    # convert back to pixel coordinates (using the start as the origin)
    log_x_px = [m_to_px(xm) + start[0] for xm in log_x]
    log_y_px = [m_to_px(ym) + start[1] for ym in log_y]

    result = {
        't': np.array(log_t),
        'x_px': np.array(log_x_px),
        'y_px': np.array(log_y_px),
        'x_m': np.array(log_x),
        'y_m': np.array(log_y),
        'psi': np.array(log_psi),
        'psi_desired': np.array(log_psi_desired),
        'u': np.array(log_u),
        'delta': np.array(log_delta),
        'v': np.array(log_v),
        'waypoints': waypoints,
        'wp_m': wp_m,
        'n_wp_reached': wp_idx,
        'total_wp': len(waypoints),
    }

    # calculate tracking error
    final_x, final_y = log_x[-1], log_y[-1]
    goal_m = (px_to_m(goal[0] - start[0]), px_to_m(goal[1] - start[1]))
    end_error = np.sqrt((final_x - goal_m[0])**2 + (final_y - goal_m[1])**2)

    print(f"[KT simulation] completed {step} steps, elapsed time {t:.1f}s")
    print(f"[KT simulation] waypoints reached {wp_idx}/{len(waypoints)}")
    print(f"[KT simulation] destination offset {end_error:.1f}m")
    print(f"[KT simulation] rudder angle range [{min(log_delta):.1f}°, {max(log_delta):.1f}°]")

    return result


# ──────────────────────── visualization ────────────────────────
def next_filename(prefix, ext):
    mx = 0
    for f in os.listdir('.'):
        m = re.match(rf'{re.escape(prefix)}(\d+)\.{re.escape(ext)}$', f)
        if m:
            mx = max(mx, int(m.group(1)))
    return f'{prefix}{mx + 1}.{ext}'


def visualize(grid, img, start, goal, path_x, path_y, xs, ys):
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # ── 1) save static result figure ──
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 8))
    fig.suptitle("Taohua Island→Mount Putuo intelligent navigation path planning",
                 fontsize=15, fontweight='bold', y=0.98)

    ax1.imshow(1 - grid, cmap='gray')
    ax1.plot(*start, 'go', ms=10, label='start')
    ax1.plot(*goal,  'ro', ms=10, label='destination')
    ax1.set_title("occupancy grid (white=water, black=land+safety distance)", fontsize=11)
    ax1.legend(loc='upper right', fontsize=9)
    ax1.axis('off')

    ax2.imshow(img_rgb)
    ax2.plot(*start, 'go', ms=10, label='start')
    ax2.plot(*goal,  'ro', ms=10, label='destination')
    ax2.plot(path_x, path_y, 'y--', alpha=0.5, lw=1, label='A* path')
    ax2.plot(xs, ys, 'r-', lw=2, label='smoothed trajectory')
    ax2.plot(xs[-1], ys[-1], 'r^', ms=12, mec='black')
    ax2.set_title("A* pathfinding + B-spline trajectory smoothing", fontsize=11)
    ax2.legend(loc='upper right', fontsize=9)
    ax2.axis('off')

    static_name = next_filename('result', 'png')
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(static_name, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"[save] static figure → {static_name}")

    # ── 2) save animated GIF ──
    fig2, ax = plt.subplots(figsize=(10, 8))
    ax.imshow(img_rgb)
    ax.plot(*start, 'go', ms=10, label='start')
    ax.plot(*goal,  'ro', ms=10, label='destination')
    ax.plot(xs, ys, 'r-', lw=2, alpha=0.3, label='smoothed trajectory')
    ship, = ax.plot([], [], 'r^', ms=12, mec='black')
    trail, = ax.plot([], [], 'r-', lw=2)
    ax.legend(loc='upper right', fontsize=9)
    ax.set_title("Taohua Island→Mount Putuo navigation animation", fontsize=13, fontweight='bold')
    ax.axis('off')

    step = max(1, len(xs) // 80)
    frames = list(range(0, len(xs), step))
    if frames[-1] != len(xs) - 1:
        frames.append(len(xs) - 1)

    def animate(i):
        ship.set_data([xs[i]], [ys[i]])
        trail.set_data(xs[:i+1], ys[:i+1])
        return ship, trail

    ani = animation.FuncAnimation(fig2, animate, frames=frames,
                                  interval=50, blit=True, repeat=False)

    gif_name = next_filename('animation', 'gif')
    plt.tight_layout()
    ani.save(gif_name, writer='pillow', fps=20)
    plt.close(fig2)
    print(f"[save] animation → {gif_name}")
    print(f"\n[completed] open {static_name} and {gif_name} to view results")


def visualize_enhanced(grid, img, start, goal, path, sim_result):
    """enhanced visualization: A* path + KT simulated trajectory + control parameters"""
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    res = sim_result

    # ── figure 1: 4 combined subplot figure ──
    fig, axes = plt.subplots(2, 2, figsize=(18, 14))
    fig.suptitle("A* path planning + KT ship motion simulation", fontsize=15, fontweight='bold', y=0.98)

    # upper left: occupancy grid + A* path
    ax1 = axes[0, 0]
    ax1.imshow(1 - grid, cmap='gray')
    path_x, path_y = zip(*path)
    ax1.plot(path_x, path_y, 'y--', alpha=0.7, lw=1.5, label='A* path')
    ax1.plot(*start, 'go', ms=10, label='start')
    ax1.plot(*goal, 'ro', ms=10, label='destination')
    ax1.set_title("occupancy grid + A* path", fontsize=11)
    ax1.legend(loc='upper right', fontsize=9)
    ax1.axis('off')

    # upper right: satellite base map + KT trajectory
    ax2 = axes[0, 1]
    ax2.imshow(img_rgb)
    ax2.plot(path_x, path_y, 'y--', alpha=0.5, lw=1, label='A* path')
    ax2.plot(res['x_px'], res['y_px'], 'b-', lw=2, label='KT simulated trajectory')
    # waypoint
    wp_x, wp_y = zip(*res['waypoints'])
    ax2.plot(wp_x, wp_y, 'g^', ms=8, label='waypoint')
    # heading arrows (every N steps draw one)
    arrow_step = max(1, len(res['x_px']) // 30)
    for i in range(0, len(res['x_px']), arrow_step):
        psi_rad = np.radians(res['psi'][i])
        dx = 15 * np.cos(psi_rad)
        dy = 15 * np.sin(psi_rad)
        ax2.annotate('', xy=(res['x_px'][i] + dx, res['y_px'][i] + dy),
                     xytext=(res['x_px'][i], res['y_px'][i]),
                     arrowprops=dict(arrowstyle='->', color='cyan', lw=1.5))
    ax2.plot(*start, 'go', ms=10, label='start')
    ax2.plot(*goal, 'ro', ms=10, label='destination')
    ax2.plot(res['x_px'][-1], res['y_px'][-1], 'b^', ms=12, mec='black', label='simulation endpoint')
    ax2.set_title("satellite base map + KT simulated trajectory + heading", fontsize=11)
    ax2.legend(loc='upper right', fontsize=9)
    ax2.axis('off')

    # lower left: rudder angle time series
    ax3 = axes[1, 0]
    ax3.plot(res['t'], res['delta'], 'b-', lw=1.5)
    ax3.axhline(y=np.degrees(MAX_RUDDER), color='r', linestyle='--', alpha=0.5, label='rudder angle limits')
    ax3.axhline(y=-np.degrees(MAX_RUDDER), color='r', linestyle='--', alpha=0.5)
    ax3.set_xlabel('time (s)')
    ax3.set_ylabel('rudder angle (°)')
    ax3.set_title('rudder angle command δ(t)', fontsize=11)
    ax3.grid(True, alpha=0.3)
    ax3.legend(fontsize=9)

    # lower right: heading tracking
    ax4 = axes[1, 1]
    ax4.plot(res['t'], res['psi'], 'r-', lw=1.5, label='actual heading ψ')
    ax4.plot(res['t'], res['psi_desired'], 'b--', lw=1, alpha=0.7, label='desired heading ψ_desired')
    ax4.set_xlabel('time (s)')
    ax4.set_ylabel('heading (°)')
    ax4.set_title('heading tracking', fontsize=11)
    ax4.grid(True, alpha=0.3)
    ax4.legend(fontsize=9)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fname1 = next_filename('result_ship', 'png')
    fig.savefig(fname1, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"[save] ship motion overview → {fname1}")

    # ── figure 2: motion parameter details ──
    fig2, (ax_a, ax_b, ax_c) = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    fig2.suptitle("ship motion parameter details", fontsize=14, fontweight='bold')

    # heading error
    heading_error = res['psi'] - res['psi_desired']
    heading_error = np.array([normalize_angle(np.radians(e)) for e in heading_error])
    heading_error = np.degrees(heading_error)
    ax_a.plot(res['t'], heading_error, 'r-', lw=1)
    ax_a.axhline(y=0, color='k', linestyle='-', alpha=0.3)
    ax_a.set_ylabel('heading error (°)')
    ax_a.set_title('heading tracking error')
    ax_a.grid(True, alpha=0.3)

    # speed
    ax_b.plot(res['t'], res['u'] / 0.5144, 'g-', lw=1.5)
    ax_b.set_ylabel('speed (knots)')
    ax_b.set_title('speed variation')
    ax_b.grid(True, alpha=0.3)

    # sideslip angle
    drift_angle = np.degrees(np.arctan2(res['v'], res['u']))
    ax_c.plot(res['t'], drift_angle, 'm-', lw=1)
    ax_c.set_xlabel('time (s)')
    ax_c.set_ylabel('sideslip angle (°)')
    ax_c.set_title('sideslip angle variation')
    ax_c.grid(True, alpha=0.3)

    plt.tight_layout()
    fname2 = next_filename('result_motion_detail', 'png')
    fig2.savefig(fname2, dpi=150, bbox_inches='tight')
    plt.close(fig2)
    print(f"[save] motion parameter details → {fname2}")


# ──────────────────────── main workflow ────────────────────────
def main():
    print("=" * 40)
    print("  intelligent marine path planning system")
    print("  Taohua Island → Mount Putuo")
    print("=" * 40)

    print("\n[1/5] map acquisition...")
    img = fetch_map(START_LONLAT, GOAL_LONLAT, ZOOM)

    print("[2/5] rasterization (OTSU + connected components + safety inflation)...")
    grid, ocean = process_map(img)

    print("[3/5] coordinate mapping and snapping...")
    start = snap_to_ocean(grid, lonlat_to_px(*START_LONLAT, grid.shape), ocean)
    goal  = snap_to_ocean(grid, lonlat_to_px(*GOAL_LONLAT,  grid.shape), ocean)

    print("[4/5] A* pathfinding...")
    t0 = time.time()
    path = a_star(grid, start, goal)
    if path is None:
        print("[error] no feasible path found")
        input("\n press Enter to exit...")
        return
    print(f"       elapsed time {time.time() - t0:.2f}s, path points {len(path)}")

    print("[5/5] B-spline smoothing and visualization...")
    xs, ys = smooth_path(path)
    path_x, path_y = zip(*path)
    visualize(grid, img, start, goal, path_x, path_y, xs, ys)

    print("\n" + "=" * 40)
    print("  KT ship motion simulation")
    print("=" * 40)

    print("\n[6/6] waypoint extraction...")
    waypoints = extract_waypoints(path, interval_m=WP_INTERVAL)

    print("[7/7] KT model simulation (PID heading control + wind and current disturbances)...")
    print(f"       wind speed={V_WIND}m/s(northeast), current speed={V_CURRENT}m/s(due north)")
    sim_result = kt_simulate(waypoints, grid, start, goal)

    print("\n[8/8] enhanced visualization...")
    visualize_enhanced(grid, img, start, goal, path, sim_result)

    # print simulation summary
    print("\n" + "=" * 40)
    print("  simulation summary")
    print("=" * 40)
    path_len_m = sum(np.sqrt((px_to_m(path[i+1][0]-path[i][0]))**2 +
                              (px_to_m(path[i+1][1]-path[i][1]))**2)
                     for i in range(len(path)-1))
    print(f"[ship parameters] ship length={SHIP_L}m, K={SHIP_K}, T={SHIP_T}, speed={SHIP_U0/0.5144:.0f} knots")
    print(f"[simulation results] A* path length={path_len_m/1000:.1f}km, simulation time={sim_result['t'][-1]:.0f}s")
    print(f"[wind and current disturbances] wind speed={V_WIND}m/s({np.degrees(PSI_WIND):.0f}°), current speed={V_CURRENT}m/s({np.degrees(PSI_CURRENT):.0f}°)")
    print(f"[tracking performance] waypoints reached {sim_result['n_wp_reached']}/{sim_result['total_wp']}")
    end_err = np.sqrt((sim_result['x_m'][-1] - px_to_m(goal[0]-start[0]))**2 +
                      (sim_result['y_m'][-1] - px_to_m(goal[1]-start[1]))**2)
    print(f"[destination error] {end_err:.1f}m")
    print(f"[rudder angle range] [{min(sim_result['delta']):.1f}°, {max(sim_result['delta']):.1f}°]")


if __name__ == '__main__':
    main()
