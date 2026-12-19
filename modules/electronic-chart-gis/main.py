import math


def point_on_line(point, line_start, line_end, tolerance=0.001):
    """
    check whether a point lies on a line segment (account for tolerance)
    """
    x, y = point
    x1, y1 = line_start
    x2, y2 = line_end

    # calculate point-to-segment distance
    if x1 == x2 and y1 == y2:  # the segment is a point
        return math.sqrt((x - x1) ** 2 + (y - y1) ** 2) <= tolerance

    # segment length
    line_length = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

    # calculate projection ratio
    t = ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / (line_length ** 2)

    if t < 0 or t > 1:
        return False  # projection lies outside the segment

    # calculate projected point coordinates
    projection_x = x1 + t * (x2 - x1)
    projection_y = y1 + t * (y2 - y1)

    # calculate actual distance
    distance = math.sqrt((x - projection_x) ** 2 + (y - projection_y) ** 2)

    return distance <= tolerance


def is_berth_on_coastline(berth_data, coastline_data, tolerance=0.001):
    """
    check whether a berth lies on the coastline
    """
    berth_name, berth_x, berth_y = berth_data

    # iterate over all coastline segments
    for i in range(len(coastline_data) - 1):
        line_start = coastline_data[i]
        line_end = coastline_data[i + 1]

        if point_on_line((berth_x, berth_y), line_start, line_end, tolerance):
            return True, coastline_data[0][2] if len(coastline_data[0]) > 2 else "coastline"

    return False, None


def read_berth_data():
    """
    read berth data
    format: berth name,longitude,latitude
    """
    print("enter berth data (format: berth name,longitude,latitude):")
    while True:
        try:
            data = input().strip()
            if data:
                parts = data.split(',')
                if len(parts) == 3:
                    name = parts[0].strip()
                    x = float(parts[1])
                    y = float(parts[2])
                    return name, x, y
            print("invalid input format, please try again (format: berth name,longitude,latitude):")
        except ValueError:
            print("invalid coordinate format, please try again:")


def read_coastline_data():
    """
    read coastline data
    format: longitude,latitude[,coastline name]
    """
    print("enter coastline data (one point per line, format: longitude,latitude[,coastline name], enter a blank line to finish):")
    coastline = []
    coastline_name = None

    while True:
        try:
            line = input().strip()
            if not line:
                break

            parts = line.split(',')
            if len(parts) >= 2:
                x = float(parts[0])
                y = float(parts[1])
                # if a coastline name is provided, use the first point name
                if len(parts) >= 3 and coastline_name is None:
                    coastline_name = parts[2].strip()
                coastline.append((x, y))
        except ValueError:
            print("invalid coordinate format, please re-enter this point:")

    return coastline, coastline_name


def load_sample_data():
    """
    load sample data (for testing)
    """
    # sample berth data
    berth_data = ("Qingdao Port 1 berth", 120.3158, 36.0671)

    # sample coastline data (Qingdao coastline segment)
    coastline_data = [
        (120.3000, 36.0500, "Qingdao coastline"),
        (120.3100, 36.0600, "Qingdao coastline"),
        (120.3200, 36.0700, "Qingdao coastline"),
        (120.3300, 36.0750, "Qingdao coastline"),
        (120.3400, 36.0800, "Qingdao coastline")
    ]

    return berth_data, coastline_data


def main():
    """
    main function
    """
    print("berth-to-coastline position checker")
    print("=" * 40)

    # select a data input method
    print("select a data input method:")
    print("1. enter data manually")
    print("2. use sample data")

    choice = input("please select(1/2): ").strip()

    if choice == "2":
        # use sample data
        berth_data, coastline_data = load_sample_data()
        coastline_name = coastline_data[0][2]
        # remove coastline name, retain coordinates only
        coastline_coords = [(x, y) for x, y, _ in coastline_data]
    else:
        # enter data manually
        berth_data = read_berth_data()
        coastline_coords, coastline_name = read_coastline_data()

    if len(coastline_coords) < 2:
        print("coastline data requires at least 2 points")
        return

    # set tolerance (adjust as needed)
    tolerance = 0.001  # approximately 100 meter precision

    # check whether a berth lies on the coastline
    is_on_coastline, found_coastline_name = is_berth_on_coastline(
        berth_data, coastline_coords, tolerance
    )

    # output results
    berth_name = berth_data[0]
    if is_on_coastline:
        coast_name = found_coastline_name or coastline_name or "coastline"
        print(f"{berth_name} at {coast_name} on")
    else:
        print(f"{berth_name} not on the coastline")


if __name__ == "__main__":
    main()