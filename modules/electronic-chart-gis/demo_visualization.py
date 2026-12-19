"""
electronic chart and geographic information system - visualization demonstration script
generate visualizations of berth-to-coastline position checks
"""

import math
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

# configure Chinese fonts
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def point_on_line(point, line_start, line_end, tolerance=0.001):
    """check whether a point lies on a line segment"""
    x, y = point
    x1, y1 = line_start
    x2, y2 = line_end

    if x1 == x2 and y1 == y2:
        return math.sqrt((x - x1) ** 2 + (y - y1) ** 2) <= tolerance

    line_length = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    t = ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / (line_length ** 2)

    if t < 0 or t > 1:
        return False

    projection_x = x1 + t * (x2 - x1)
    projection_y = y1 + t * (y2 - y1)
    distance = math.sqrt((x - projection_x) ** 2 + (y - projection_y) ** 2)

    return distance <= tolerance


def is_berth_on_coastline(berth_data, coastline_data, tolerance=0.001):
    """check whether a berth lies on the coastline"""
    berth_name, berth_x, berth_y = berth_data

    for i in range(len(coastline_data) - 1):
        line_start = (coastline_data[i][0], coastline_data[i][1])
        line_end = (coastline_data[i + 1][0], coastline_data[i + 1][1])

        if point_on_line((berth_x, berth_y), line_start, line_end, tolerance):
            return True, coastline_data[i][2]

    return False, None


def generate_demo_data():
    """generate demonstration data"""
    # Qingdao Port coastline data
    coastline_qingdao = [
        (120.3000, 36.0500, "Qingdao coastline"),
        (120.3050, 36.0520, "Qingdao coastline"),
        (120.3100, 36.0550, "Qingdao coastline"),
        (120.3150, 36.0580, "Qingdao coastline"),
        (120.3200, 36.0620, "Qingdao coastline"),
        (120.3250, 36.0650, "Qingdao coastline"),
        (120.3300, 36.0680, "Qingdao coastline"),
        (120.3350, 36.0720, "Qingdao coastline"),
        (120.3400, 36.0750, "Qingdao coastline")
    ]

    # Shanghai Port coastline data
    coastline_shanghai = [
        (121.4500, 31.4000, "Shanghai coastline"),
        (121.4550, 31.4050, "Shanghai coastline"),
        (121.4600, 31.4100, "Shanghai coastline"),
        (121.4650, 31.4150, "Shanghai coastline"),
        (121.4700, 31.4200, "Shanghai coastline"),
        (121.4750, 31.4250, "Shanghai coastline")
    ]

    # test berth data
    berths = [
        ("Qingdao Port 1 berth", 120.3100, 36.0550, True),  # on the coastline
        ("Qingdao Port 2 berth", 120.3200, 36.0620, True),  # on the coastline
        ("Qingdao Port 3 berth", 120.3500, 36.0800, False),  # not on the coastline
        ("Shanghai Port 1 berth", 121.4600, 31.4100, True),  # on the coastline
        ("Shanghai Port 2 berth", 121.4800, 31.4300, False),  # not on the coastline
    ]

    return coastline_qingdao, coastline_shanghai, berths


def plot_coastline_detection():
    """draw coastline detection diagram"""
    coastline_qingdao, coastline_shanghai, berths = generate_demo_data()

    fig, axes = plt.subplots(1, 2, figsize=(16, 7))

    # plot Qingdao Port
    ax1 = axes[0]
    coastline_x = [p[0] for p in coastline_qingdao]
    coastline_y = [p[1] for p in coastline_qingdao]

    ax1.plot(coastline_x, coastline_y, 'b-', linewidth=3, label='coastline', zorder=2)
    ax1.scatter(coastline_x, coastline_y, c='blue', s=50, zorder=3)

    # plot berth
    for berth in berths[:3]:
        color = 'green' if berth[3] else 'red'
        marker = 'o' if berth[3] else 'x'
        ax1.scatter(berth[1], berth[2], c=color, s=200, marker=marker,
                   edgecolors='black', linewidth=2, zorder=4)
        ax1.annotate(berth[0], (berth[1], berth[2]),
                    xytext=(10, 10), textcoords='offset points',
                    fontsize=9, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7))

    ax1.set_xlabel('longitude (°)', fontsize=12)
    ax1.set_ylabel('latitude (°)', fontsize=12)
    ax1.set_title('Qingdao Port berth-to-coastline position check', fontsize=14, fontweight='bold')
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)
    ax1.set_aspect('equal')

    # plot Shanghai Port
    ax2 = axes[1]
    coastline_x = [p[0] for p in coastline_shanghai]
    coastline_y = [p[1] for p in coastline_shanghai]

    ax2.plot(coastline_x, coastline_y, 'b-', linewidth=3, label='coastline', zorder=2)
    ax2.scatter(coastline_x, coastline_y, c='blue', s=50, zorder=3)

    # plot berth
    for berth in berths[3:]:
        color = 'green' if berth[3] else 'red'
        marker = 'o' if berth[3] else 'x'
        ax2.scatter(berth[1], berth[2], c=color, s=200, marker=marker,
                   edgecolors='black', linewidth=2, zorder=4)
        ax2.annotate(berth[0], (berth[1], berth[2]),
                    xytext=(10, 10), textcoords='offset points',
                    fontsize=9, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7))

    ax2.set_xlabel('longitude (°)', fontsize=12)
    ax2.set_ylabel('latitude (°)', fontsize=12)
    ax2.set_title('Shanghai Port berth-to-coastline position check', fontsize=14, fontweight='bold')
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3)
    ax2.set_aspect('equal')

    plt.tight_layout()
    plt.savefig('docs/images/berth_coastline_detection.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("generated: docs/images/berth_coastline_detection.png")


def plot_algorithm_flowchart():
    """draw algorithm flowchart"""
    fig, ax = plt.subplots(1, 1, figsize=(12, 8))

    # define flowchart nodes
    nodes = [
        (0.5, 0.9, 'start', 'ellipse'),
        (0.5, 0.75, 'get berth coordinates\n(longitude, latitude)', 'box'),
        (0.5, 0.6, 'get coastline data\n(built-in + OpenStreetMap)', 'box'),
        (0.5, 0.45, 'iterate over coastline segments', 'box'),
        (0.5, 0.3, 'calculate point-to-segment distance', 'box'),
        (0.5, 0.15, 'distance ≤ tolerance?', 'diamond'),
        (0.2, 0.0, 'on the coastline', 'box'),
        (0.8, 0.0, 'continue iterating', 'box'),
        (0.5, -0.15, 'end', 'ellipse'),
    ]

    # draw nodes
    for x, y, text, shape in nodes:
        if shape == 'ellipse':
            ellipse = patches.Ellipse((x, y), 0.2, 0.08, facecolor='lightblue', edgecolor='black', linewidth=2)
            ax.add_patch(ellipse)
        elif shape == 'box':
            rect = patches.FancyBboxPatch((x - 0.15, y - 0.04), 0.3, 0.08,
                                         boxstyle='round,pad=0.01',
                                         facecolor='lightyellow', edgecolor='black', linewidth=2)
            ax.add_patch(rect)
        elif shape == 'diamond':
            diamond = patches.RegularPolygon((x, y), 4, radius=0.06,
                                            facecolor='lightgreen', edgecolor='black', linewidth=2)
            ax.add_patch(diamond)

        ax.text(x, y, text, ha='center', va='center', fontsize=9, fontweight='bold')

    # draw arrows
    arrows = [
        (0.5, 0.86, 0.5, 0.79),  # start -> get berth
        (0.5, 0.71, 0.5, 0.64),  # get berth -> get coastline
        (0.5, 0.56, 0.5, 0.49),  # get coastline -> iterate over
        (0.5, 0.41, 0.5, 0.34),  # iterate over -> calculate distance
        (0.5, 0.26, 0.5, 0.19),  # calculate distance -> check
        (0.35, 0.15, 0.25, 0.04),  # check -> on the coastline
        (0.65, 0.15, 0.75, 0.04),  # check -> continue iterating
        (0.8, -0.04, 0.55, -0.11),  # continue iterating -> end
        (0.2, -0.04, 0.45, -0.11),  # on the coastline -> end
    ]

    for x1, y1, x2, y2 in arrows:
        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle='->', color='black', lw=2))

    # add decision labels
    ax.text(0.25, 0.08, 'yes', fontsize=10, color='green', fontweight='bold')
    ax.text(0.65, 0.08, 'no', fontsize=10, color='red', fontweight='bold')

    ax.set_xlim(0, 1)
    ax.set_ylim(-0.25, 1)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title('berth-to-coastline position check flowchart', fontsize=16, fontweight='bold', pad=20)

    plt.tight_layout()
    plt.savefig('docs/images/algorithm_flowchart.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("generated: docs/images/algorithm_flowchart.png")


def plot_tolerance_demo():
    """draw tolerance detection diagram"""
    fig, axes = plt.subplots(1, 3, figsize=(18, 6))

    tolerances = [0.0005, 0.001, 0.002]
    tolerance_labels = ['small tolerance (50m)', 'standard tolerance (100m)', 'large tolerance (200m)']

    coastline = [
        (120.3000, 36.0500),
        (120.3050, 36.0520),
        (120.3100, 36.0550),
        (120.3150, 36.0580),
        (120.3200, 36.0620),
    ]

    # test point
    test_points = [
        (120.3100, 36.0550, "on the coastline"),
        (120.3100, 36.0560, "near the coastline"),
        (120.3100, 36.0580, "far from the coastline"),
    ]

    for idx, (tolerance, label) in enumerate(zip(tolerances, tolerance_labels)):
        ax = axes[idx]

        # plot coastline
        coastline_x = [p[0] for p in coastline]
        coastline_y = [p[1] for p in coastline]
        ax.plot(coastline_x, coastline_y, 'b-', linewidth=3, label='coastline')

        # draw tolerance range
        for i in range(len(coastline) - 1):
            x1, y1 = coastline[i]
            x2, y2 = coastline[i + 1]

            # calculate the line segment normal
            dx = x2 - x1
            dy = y2 - y1
            length = math.sqrt(dx**2 + dy**2)

            if length > 0:
                nx = -dy / length
                ny = dx / length

                # draw tolerance region
                polygon_x = [x1 + nx*tolerance, x2 + nx*tolerance,
                            x2 - nx*tolerance, x1 - nx*tolerance, x1 + nx*tolerance]
                polygon_y = [y1 + ny*tolerance, y2 + ny*tolerance,
                            y2 - ny*tolerance, y1 - ny*tolerance, y1 + ny*tolerance]
                ax.fill(polygon_x, polygon_y, alpha=0.2, color='blue')

        # plot test points
        for point in test_points:
            x, y, desc = point
            is_on = is_berth_on_coastline(("test", x, y),
                                         [(p[0], p[1], "coastline") for p in coastline],
                                         tolerance)
            color = 'green' if is_on else 'red'
            ax.scatter(x, y, c=color, s=150, edgecolors='black', linewidth=2, zorder=5)
            ax.annotate(f'{desc}\n({x}, {y})', (x, y),
                       xytext=(15, 15), textcoords='offset points',
                       fontsize=8, fontweight='bold',
                       bbox=dict(boxstyle='round,pad=0.3', facecolor='lightyellow', alpha=0.8))

        ax.set_xlabel('longitude (°)', fontsize=10)
        ax.set_ylabel('latitude (°)', fontsize=10)
        ax.set_title(f'{label}\n(tolerance={tolerance})', fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3)
        ax.set_aspect('equal')

        # add legend
        from matplotlib.lines import Line2D
        legend_elements = [
            Line2D([0], [0], color='blue', linewidth=3, label='coastline'),
            Line2D([0], [0], marker='o', color='w', markerfacecolor='green',
                  markersize=10, label='on the coastline'),
            Line2D([0], [0], marker='o', color='w', markerfacecolor='red',
                  markersize=10, label='not on the coastline'),
        ]
        ax.legend(handles=legend_elements, loc='upper left', fontsize=8)

    plt.tight_layout()
    plt.savefig('docs/images/tolerance_demo.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("generated: docs/images/tolerance_demo.png")


def plot_dual_source_comparison():
    """draw a comparison of the two data sources"""
    fig, ax = plt.subplots(1, 1, figsize=(12, 8))

    # built-in data - Qingdao Port coastline
    coastline_builtin = [
        (120.3000, 36.0500),
        (120.3050, 36.0520),
        (120.3100, 36.0550),
        (120.3150, 36.0580),
        (120.3200, 36.0620),
        (120.3250, 36.0650),
        (120.3300, 36.0680),
        (120.3350, 36.0720),
        (120.3400, 36.0750)
    ]

    # simulation OpenStreetMap data (slight deviation)
    coastline_osm = [
        (120.3002, 36.0502),
        (120.3052, 36.0522),
        (120.3102, 36.0552),
        (120.3152, 36.0582),
        (120.3202, 36.0622),
        (120.3252, 36.0652),
        (120.3302, 36.0682),
        (120.3352, 36.0722),
        (120.3402, 36.0752)
    ]

    # plot built-in data
    builtin_x = [p[0] for p in coastline_builtin]
    builtin_y = [p[1] for p in coastline_builtin]
    ax.plot(builtin_x, builtin_y, 'b-', linewidth=3, label='built-in data', marker='o', markersize=8)

    # draw OpenStreetMap data
    osm_x = [p[0] for p in coastline_osm]
    osm_y = [p[1] for p in coastline_osm]
    ax.plot(osm_x, osm_y, 'r--', linewidth=3, label='OpenStreetMap data', marker='s', markersize=8)

    # plot test berths
    test_berths = [
        (120.3100, 36.0550, "Qingdao Port 1 berth"),
        (120.3200, 36.0620, "Qingdao Port 2 berth"),
        (120.3300, 36.0680, "Qingdao Port 3 berth"),
    ]

    for x, y, name in test_berths:
        # check whether the point lies on both coastlines
        on_builtin = is_berth_on_coastline(("test", x, y),
                                          [(p[0], p[1], "builtin") for p in coastline_builtin])
        on_osm = is_berth_on_coastline(("test", x, y),
                                      [(p[0], p[1], "osm") for p in coastline_osm])

        if on_builtin or on_osm:
            color = 'green'
            status = 'on the coastline'
        else:
            color = 'red'
            status = 'not on the coastline'

        ax.scatter(x, y, c=color, s=200, edgecolors='black', linewidth=2, zorder=5)
        ax.annotate(f'{name}\n{status}', (x, y),
                   xytext=(15, 15), textcoords='offset points',
                   fontsize=10, fontweight='bold',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='lightyellow', alpha=0.9))

    ax.set_xlabel('longitude (°)', fontsize=12)
    ax.set_ylabel('latitude (°)', fontsize=12)
    ax.set_title('dual-source verification diagram\n(built-in data + OpenStreetMap)', fontsize=14, fontweight='bold')
    ax.legend(fontsize=12, loc='upper left')
    ax.grid(True, alpha=0.3)
    ax.set_aspect('equal')

    # add explanatory text
    explanation = """
    dual-source verification:
    1. built-in data: coastline data for major Chinese ports
    2. OpenStreetMap: through Overpass API get real coastline data
    3. verification logic: consider the point on the coastline if either source says it is
    """
    ax.text(0.02, 0.98, explanation, transform=ax.transAxes, fontsize=9,
            verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    plt.tight_layout()
    plt.savefig('docs/images/dual_source_comparison.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("generated: docs/images/dual_source_comparison.png")


if __name__ == "__main__":
    import os
    os.makedirs('docs/images', exist_ok=True)

    print("generate electronic chart and GIS demonstration figures...")
    print("=" * 50)

    plot_coastline_detection()
    plot_algorithm_flowchart()
    plot_tolerance_demo()
    plot_dual_source_comparison()

    print("=" * 50)
    print("all figures generated!")
