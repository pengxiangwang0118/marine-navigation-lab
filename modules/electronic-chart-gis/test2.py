import os
import math
import requests
import json
from typing import List, Tuple, Optional


class ShipXYAPIClient:
    """
    ShipXY API client
    get berth coordinates using the single-vessel location API
    """

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.shipxy.com/apicall/v3"

    def build_request_url(self, endpoint: str, params: dict) -> str:
        """
        step 1: construct HTTP request URL
        convert API send the key as a required parameter
        """
        # add API key to the parameters
        params['key'] = self.api_key

        # build query string
        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])

        # construct complete URL
        full_url = f"{self.base_url}/{endpoint}?{query_string}"

        print(f"Requesting ShipXY endpoint: {endpoint}")
        return full_url

    def send_request_and_receive_data(self, url: str) -> Optional[dict]:
        """
        step 2: send request and receive data
        """
        try:
            print("send API request...")
            response = requests.get(url, timeout=30)
            response.raise_for_status()

            # ShipXY API return JSON formatted data
            data = response.json()
            print("successfully received JSON formatted data")
            return data

        except requests.exceptions.RequestException as e:
            print(f"ShipXY request failed ({type(e).__name__}).")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON parsing failed: {e}")
            return None

    def parse_and_process_berth_data(self, data: dict) -> Optional[Tuple[str, float, float]]:
        """
        step 3: parse vessel position data
        return: (ship/berth name, longitude, latitude)
        """
        if not data:
            return None

        try:
            # according to ShipXY API parse the response according to the documentation
            # adjust the documented example response format to match the actual response

            # check API response status
            if data.get('status') != 0:
                print(f"API returned an error status: {data.get('status')}, message: {data.get('message')}")
                return None

            # parse vessel data
            ship_data = data.get('data', {})

            if ship_data:
                # extract vessel information
                ship_name = ship_data.get('name', 'unknown ship')
                lon = ship_data.get('lon', 0)  # longitude
                lat = ship_data.get('lat', 0)  # latitude

                # if a Chinese name is available, prefer
                chinese_name = ship_data.get('cname')
                if chinese_name:
                    ship_name = chinese_name

                print(f"vessel found: {ship_name}, position: ({lon}, {lat})")
                return (ship_name, float(lon), float(lat))
            else:
                print("no vessel data found")
                return None

        except Exception as e:
            print(f"failed to parse or process data: {e}")
            print(f"raw data: {json.dumps(data, indent=2, ensure_ascii=False)}")
            return None

    def get_ship_position(self, mmsi: str) -> Optional[Tuple[str, float, float]]:
        """
        get vessel position using the single-vessel location API
        MMSI: unique vessel identifier (9 digits)
        """
        # step 1: construct URL
        endpoint = "GetSingleShip"
        params = {
            "mmsi": mmsi
        }
        url = self.build_request_url(endpoint, params)

        # step 2: send request and receive data
        data = self.send_request_and_receive_data(url)

        # step 3: parse and process data
        return self.parse_and_process_berth_data(data)


class CoastlineDataProvider:
    """
    coastline data provider
    because ShipXY has no direct coastline API, use other data sources
    """

    def get_coastline_from_openstreetmap(self, bbox: Tuple[float, float, float, float]) -> List[
        Tuple[float, float, str]]:
        """
        from OpenStreetMap get coastline data
        bbox: (min_lon, min_lat, max_lon, max_lat)
        """
        try:
            # use Overpass API query coastline data
            overpass_url = "http://overpass-api.de/api/interpreter"

            # Overpass QL query
            query = f"""
            [out:json][timeout:25];
            (
              way["natural"="coastline"]({bbox[1]},{bbox[0]},{bbox[3]},{bbox[2]});
            );
            out body;
            >;
            out skel qt;
            """

            response = requests.post(overpass_url, data={'data': query}, timeout=30)
            response.raise_for_status()

            data = response.json()
            coastline_points = []

            # parse OpenStreetMap data
            for element in data.get('elements', []):
                if element['type'] == 'way' and 'nodes' in element:
                    # get way coordinates of all nodes
                    node_coords = {}
                    for node_id in element['nodes']:
                        for node in data['elements']:
                            if node['type'] == 'node' and node['id'] == node_id:
                                node_coords[node_id] = (node['lon'], node['lat'])

                    # build the coastline in node order
                    for node_id in element['nodes']:
                        if node_id in node_coords:
                            coastline_points.append((
                                float(node_coords[node_id][0]),
                                float(node_coords[node_id][1]),
                                "coastline"
                            ))

            print(f"from OpenStreetMap retrieved {len(coastline_points)} coastline points")
            return coastline_points

        except Exception as e:
            print(f"from OpenStreetMap failed to get coastline data: {e}")
            return self.get_sample_coastline_data()

    def get_sample_coastline_data(self) -> List[Tuple[float, float, str]]:
        """get sample coastline data (use when other data sources are unavailable)"""
        print("use sample coastline data")
        return [
            (120.3000, 36.0500, "coastline"),
            (120.3100, 36.0600, "coastline"),
            (120.3200, 36.0700, "coastline"),
            (120.3300, 36.0750, "coastline"),
            (120.3400, 36.0800, "coastline"),
        ]

    def get_coastline_data(self, center_lon: float, center_lat: float, radius_km: float = 10) -> List[
        Tuple[float, float, str]]:
        """
        get coastline data around the specified location
        radius_km: search radius (kilometers)
        """
        # calculate bounding box
        # simplified calculation: 1 degree of latitude is approximately 111 kilometers, 1 degree of longitude is approximately 111*cos(lat) kilometers
        lat_degree = radius_km / 111.0
        lon_degree = radius_km / (111.0 * math.cos(math.radians(center_lat)))

        bbox = (
            center_lon - lon_degree,  # min_lon
            center_lat - lat_degree,  # min_lat
            center_lon + lon_degree,  # max_lon
            center_lat + lat_degree  # max_lat
        )

        print(f"search area: {bbox}")
        return self.get_coastline_from_openstreetmap(bbox)


def point_on_line(point, line_start, line_end, tolerance=0.001):
    """
    check whether a point lies on a line segment
    """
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
    """
    check whether a berth lies on the coastline
    """
    berth_name, berth_x, berth_y = berth_data

    for i in range(len(coastline_data) - 1):
        line_start = (coastline_data[i][0], coastline_data[i][1])
        line_end = (coastline_data[i + 1][0], coastline_data[i + 1][1])

        if point_on_line((berth_x, berth_y), line_start, line_end, tolerance):
            return True, coastline_data[i][2]

    return False, None


def main():
    """
    main program
    """
    print("berth-to-coastline position checker - ShipXY API integrated version")
    print("=" * 50)

    # use your API key
    API_KEY = os.environ['SHIPXY_API_KEY']
    ship_client = ShipXYAPIClient(API_KEY)
    coastline_provider = CoastlineDataProvider()

    # get berth information
    print("\n step 1: get berth information")
    print("select an input method:")
    print("1. use MMSI query vessel position")
    print("2. enter coordinates manually")

    choice = input("please select(1/2): ").strip()

    if choice == "1":
        # use MMSI query
        mmsi = input("enter ship MMSI(9 digits): ").strip()
        berth_data = ship_client.get_ship_position(mmsi)

        if not berth_data:
            print("unable to use API get vessel information, please check MMSI is this correct")
            return
    else:
        # manual input
        try:
            berth_name = input("enter berth name: ").strip()
            lon = float(input("enter longitude: "))
            lat = float(input("enter latitude: "))
            berth_data = (berth_name, lon, lat)
        except ValueError:
            print("invalid coordinate format, exiting program")
            return

    print(f"✓ berth information: {berth_data[0]} ({berth_data[1]}, {berth_data[2]})")

    # get coastline data
    print("\n step 2: get coastline data")
    coastline_data = coastline_provider.get_coastline_data(berth_data[1], berth_data[2])
    print(f"✓ retrieved {len(coastline_data)} coastline points")

    # check spatial relationship
    print("\n step 3: check spatial relationship")
    tolerance = 0.001  # tolerance, adjust as needed
    is_on_coastline, coastline_name = is_berth_on_coastline(berth_data, coastline_data, tolerance)

    # output results
    if is_on_coastline:
        print(f"\n>>> result: {berth_data[0]} at {coastline_name} on")
    else:
        print(f"\n>>> result: {berth_data[0]} not on the coastline")


if __name__ == "__main__":
    main()
