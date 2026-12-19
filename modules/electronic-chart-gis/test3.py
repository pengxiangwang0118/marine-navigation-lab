import os
import math
import requests
import json
from typing import List, Tuple, Optional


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
        line_start = (coastline_data[i][0], coastline_data[i][1])
        line_end = (coastline_data[i + 1][0], coastline_data[i + 1][1])

        if point_on_line((berth_x, berth_y), line_start, line_end, tolerance):
            return True, coastline_data[i][2] if len(coastline_data[i]) > 2 else "coastline"

    return False, None


def parse_berth_input(berth_input):
    """
    parse berth input data
    format: berth name,longitude,latitude
    """
    parts = berth_input.split(',')
    if len(parts) != 3:
        raise ValueError("invalid berth data format, should be: berth name,longitude,latitude")

    name = parts[0].strip()
    try:
        lon = float(parts[1].strip())
        lat = float(parts[2].strip())
    except ValueError:
        raise ValueError("invalid latitude or longitude format, must be numeric")

    return name, lon, lat


def parse_coastline_input(coastline_input):
    """
    parse coastline input data
    format: coastline name,longitude 1,latitude 1;longitude 2,latitude 2;...
    """
    parts = coastline_input.split(',', 1)  # separate the coastline name and coordinates
    if len(parts) < 2:
        raise ValueError("invalid coastline data format, should be: coastline name,longitude 1,latitude 1;longitude 2,latitude 2;...")

    coastline_name = parts[0].strip()
    coordinates_str = parts[1].strip()

    # split coordinate points
    coordinate_pairs = coordinates_str.split(';')
    coastline_points = []

    for pair in coordinate_pairs:
        coords = pair.split(',')
        if len(coords) != 2:
            raise ValueError(f"invalid coordinate point format: {pair}")

        try:
            lon = float(coords[0].strip())
            lat = float(coords[1].strip())
            coastline_points.append((lon, lat, coastline_name))
        except ValueError:
            raise ValueError(f"invalid coordinate value format: {pair}")

    if len(coastline_points) < 2:
        raise ValueError("a coastline requires at least 2 coordinate points")

    return coastline_points


def get_shipxy_berth_data(api_key, mmsi):
    """
    use vessel position from ShipXY as berth data
    """
    try:
        url = f"https://api.shipxy.com/apicall/v3/GetSingleShip?key={api_key}&mmsi={mmsi}"
        response = requests.get(url, timeout=10)

        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 0 and data.get('data'):
                ship_data = data['data']
                ship_name = ship_data.get('cname', ship_data.get('name', 'unknown ship'))
                lon = ship_data.get('lon', 0)
                lat = ship_data.get('lat', 0)
                return f"{ship_name} berth", float(lon), float(lat)

        print(f"ShipXY API returned an error: {data.get('message', 'unknown error')}")
        return None
    except Exception as e:
        print(f"ShipXY API request failed ({type(e).__name__}).")
        return None


def get_shipxy_coastline_data(api_key, area):
    """
    get coastline data from ShipXY (example function, actual use depends on ShipXY API adjust)
    """
    # note: ShipXY API the documentation has no direct coastline data API
    # this is only an example, actual use depends on the specific ShipXY API adjust
    try:
        # hypothetical API endpoint, adjust to the actual API
        url = f"https://api.shipxy.com/apicall/v3/GetCoastline?key={api_key}&area={area}"
        response = requests.get(url, timeout=10)

        if response.status_code == 200:
            data = response.json()
            # parse coastline data, adjust according to the actual API response structure
            coastline_points = []
            # assume here API returns GeoJSON format
            for feature in data.get('features', []):
                if feature['geometry']['type'] == 'LineString':
                    for coord in feature['geometry']['coordinates']:
                        coastline_points.append((coord[0], coord[1], area))
            return coastline_points

        return None
    except Exception as e:
        print(f"Failed to get coastline data ({type(e).__name__}).")
        return None


def main():
    """
    main function - check whether the berth lies on the coastline using the specified format
    """
    print("berth-to-coastline position checker")
    print("=" * 40)

    # select a data input method
    print("select a data input method:")
    print("1. enter berth and coastline data manually")
    print("2. using ShipXY API get data")

    choice = input("please select(1/2): ").strip()

    if choice == "2":
        # using ShipXY API get data
        api_key = os.environ['SHIPXY_API_KEY']  # your API key

        # get berth data
        mmsi = input("enter ship MMSI(9 digits): ").strip()
        berth_data = get_shipxy_berth_data(api_key, mmsi)

        if not berth_data:
            print("unable to obtain berth data from ShipXY, please enter data manually")
            return

        # get coastline data
        area = input("enter the coastline area: ").strip()
        coastline_data = get_shipxy_coastline_data(api_key, area)

        if not coastline_data:
            print("unable to obtain coastline data from ShipXY, please enter data manually")
            return

    else:
        # enter data manually
        print("\n enter berth data (format: berth name,longitude,latitude)")
        berth_input = input().strip()

        try:
            berth_data = parse_berth_input(berth_input)
        except ValueError as e:
            print(f"invalid input: {e}")
            return

        print("\n enter coastline data (format: coastline name,longitude 1,latitude 1;longitude 2,latitude 2;...)")
        coastline_input = input().strip()

        try:
            coastline_data = parse_coastline_input(coastline_input)
        except ValueError as e:
            print(f"invalid input: {e}")
            return

    # check whether a berth lies on the coastline
    tolerance = 0.001  # tolerance, adjust as needed
    is_on_coastline, coastline_name = is_berth_on_coastline(berth_data, coastline_data, tolerance)

    # output results in the specified format
    berth_name = berth_data[0]
    if is_on_coastline:
        print(f"{berth_name} at {coastline_name} on")
    else:
        print(f"{berth_name} not on the coastline")


# test case
def test_cases():
    """
    test case, verify program behavior
    """
    print("run test cases...")
    print("=" * 40)

    # test case 1: berth is on the coastline
    berth_data1 = ("Qingdao Port 1 berth", 120.3158, 36.0671)
    coastline_data1 = [
        (120.3000, 36.0500, "Qingdao coastline"),
        (120.3100, 36.0600, "Qingdao coastline"),
        (120.3200, 36.0700, "Qingdao coastline")
    ]

    is_on_coastline1, coastline_name1 = is_berth_on_coastline(berth_data1, coastline_data1)
    if is_on_coastline1:
        print(f"{berth_data1[0]} at {coastline_name1} on")
    else:
        print(f"{berth_data1[0]} not on the coastline")

    # test case 2: berth is not on the coastline
    berth_data2 = ("Qingdao Port 2 berth", 120.3500, 36.1000)
    coastline_data2 = [
        (120.3000, 36.0500, "Qingdao coastline"),
        (120.3100, 36.0600, "Qingdao coastline"),
        (120.3200, 36.0700, "Qingdao coastline")
    ]

    is_on_coastline2, coastline_name2 = is_berth_on_coastline(berth_data2, coastline_data2)
    if is_on_coastline2:
        print(f"{berth_data2[0]} at {coastline_name2} on")
    else:
        print(f"{berth_data2[0]} not on the coastline")


if __name__ == "__main__":
    # run test cases
    # test_cases()

    # run the main program
    main()
