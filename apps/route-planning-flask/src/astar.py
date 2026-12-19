"""
A* pathfinding and trajectory smoothing module

function:
  - eight directions A* shortest path search
  - B-spline trajectory smoothing
"""

import math
import heapq

import numpy as np
from scipy.interpolate import splprep, splev


def a_star(grid, start, goal):
    """
    A* shortest path algorithm (eight-direction movement, Euclidean heuristic)

    Args:
        grid: obstacle grid (0=navigable, 1=obstacle)
        start: (x, y) start pixel coordinates
        goal:  (x, y) destination pixel coordinates

    Returns:
        path: [(x,y), ...] path point list, or None (unreachable)
    """
    h, w = grid.shape
    open_set = [(0, start)]
    came_from, g = {}, {start: 0}
    dirs = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]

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


def smooth_path(path, n_pts=300):
    """
    B-spline trajectory smoothing

    Args:
        path: [(x,y), ...] discrete path points
        n_pts: number of smoothed sample points

    Returns:
        xs, ys: smoothed coordinate arrays
    """
    x, y = zip(*path)
    tck, _ = splprep([x, y], s=len(path) * 2.0)
    u = np.linspace(0, 1, max(n_pts, len(path)))
    return splev(u, tck)
