import math
import requests
import json
from typing import List, Tuple, Optional


class ShipXYDataFetcher:
    """
    ShipXY data client
    note: requires ShipXY API key and corresponding access permissions
    """

    def __init__(self, api_key: str, base_url: str = "https://api.shipxy.com/v3/console/myapp"):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    def get_berth_info(self, berth_name: str) -> Optional[Tuple[str, float, float]]:
        """
        get berth information from ShipXY
        return: (berth name, longitude, latitude)
        """
        try:
            # ShipXY berth query API (example URL, consult ShipXY API documentation)
            url = f"{self.base_url}/api/berth/search"
            params = {
                "name": berth_name,
                "apikey": self.api_key
            }

            response = requests.get(url, params=params, headers=self.headers, timeout=10)
            response.raise_for_status()

            data = response.json()

            if data.get("success") and data.get("data"):
                berth_data = data["data"][0]  # use the first match
                return (
                    berth_data.get("name", berth_name),
                    float(berth_data["longitude"]),
                    float(berth_data["latitude"])
                )

        except Exception as e:
            print(f"Failed to get berth information ({type(e).__name__}).")

        return None

    def get_coastline_data(self, area: str, bbox: Optional[Tuple[float, float, float, float]] = None) -> List[
        Tuple[float, float, str]]:
        """
        get coastline data from ShipXY
        bbox: (min_lon, min_lat, max_lon, max_lat)
        return: [(longitude, latitude, coastline name), ...]
        """
        coastline_data = []

        try:
            # ShipXY coastline data API (example URL)
            url = f"{self.base_url}/api/coastline"
            params = {
                "area": area,
                "apikey": self.api_key
            }

            if bbox:
                params["bbox"] = f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}"

            response = requests.get(url, params=params, headers=self.headers, timeout=10)
            response.raise_for_status()

            data = response.json()

            if data.get("success") and data.get("features"):
                for feature in data["features"]:
                    if feature["geometry"]["type"] == "LineString":
                        coordinates = feature["geometry"]["coordinates"]
                        coastline_name = feature["properties"].get("name", area)

                        for coord in coordinates:
                            coastline_data.append((
                                float(coord[0]),  # longitude
                                float(coord[1]),  # latitude
                                coastline_name
                            ))

        except Exception as e:
            print(f"Failed to get coastline data ({type(e).__name__}).")

        return coastline_data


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
            return True, coastline_data[i][2]

    return False, None


def manual_input_mode():
    """
    manual input mode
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


def shipxy_api_mode():
    """
    ShipXY API mode
    """
    # configure the ShipXY API key
    api_key = input("enter ShipXY API key: ").strip()
    if not api_key:
        print("not provided API key, using example key (a valid key is required for actual use API key)")
        api_key = "your_shipxy_api_key_here"  # example key

    fetcher = ShipXYDataFetcher(api_key)

    # get berth information
    berth_name = input("enter the berth name to query: ").strip()
    berth_data = fetcher.get_berth_info(berth_name)

    if not berth_data:
        print(f"berth not found '{berth_name}' information")
        return None, None

    print(f"berth found: {berth_data[0]} ({berth_data[1]}, {berth_data[2]})")

    # get coastline data
    area = input("enter area name (for example: Qingdao, Shanghai): ").strip()

    # specify a bounding box to limit the data range
    use_bbox = input("use a bounding box to limit the area? (y/n): ").strip().lower()
    bbox = None
    if use_bbox == 'y':
        try:
            min_lon = float(input("minimum longitude: "))
            min_lat = float(input("minimum latitude: "))
            max_lon = float(input("maximum longitude: "))
            max_lat = float(input("maximum latitude: "))
            bbox = (min_lon, min_lat, max_lon, max_lat)
        except ValueError:
            print("invalid bounding box format, coastline data for the entire region will be retrieved")

    coastline_data = fetcher.get_coastline_data(area, bbox)

    if not coastline_data:
        print(f"area not found '{area}' coastline data")
        return None, None

    print(f"retrieved {len(coastline_data)} coastline points")

    return berth_data, coastline_data


def main():
    """
    main function
    """
    print("berth-to-coastline position checker - ShipXY data version")
    print("=" * 50)

    # select a data input method
    print("select a data input method:")
    print("1. enter data manually")
    print("2. using ShipXY API get real data")

    choice = input("please select(1/2): ").strip()

    if choice == "2":
        # using ShipXY API
        berth_data, coastline_data = shipxy_api_mode()
        if not berth_data or not coastline_data:
            print("data retrieval failed, exiting program")
            return
    else:
        # enter data manually
        berth_data = manual_input_mode()
        if not berth_data:
            return

        # enter coastline data manually
        print("enter coastline data (one point per line, format: longitude,latitude[,coastline name], enter a blank line to finish):")
        coastline_data = []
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
                    coastline_data.append((x, y, coastline_name or "coastline"))
            except ValueError:
                print("invalid coordinate format, please re-enter this point:")

    if len(coastline_data) < 2:
        print("coastline data requires at least 2 points")
        return

    # set tolerance (adjust as needed)
    # 0.001 degrees is approximately 100 meters, adjust according to the required precision
    tolerance = 0.001

    # check whether a berth lies on the coastline
    is_on_coastline, found_coastline_name = is_berth_on_coastline(
        berth_data, coastline_data, tolerance
    )

    # output results
    berth_name = berth_data[0]
    if is_on_coastline:
        coast_name = found_coastline_name or coastline_data[0][2] if coastline_data else "coastline"
        print(f"{berth_name} at {coast_name} on")
    else:
        print(f"{berth_name} not on the coastline")


if __name__ == "__main__":
    main()
