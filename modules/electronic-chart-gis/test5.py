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

    def get_ship_position(self, mmsi: str) -> Optional[Tuple[str, float, float]]:
        """
        get vessel position using the single-vessel location API
        MMSI: unique vessel identifier (9 digits)
        """
        # step 1: construct URL (following the documented format)
        endpoint = "GetSingleShip"
        # The documented parameter is 'key'; pass it together with the MMSI.
        url = f"{self.base_url}/{endpoint}?key={self.api_key}&mmsi={mmsi}"
        print(f"Requesting ShipXY endpoint: {endpoint}")

        try:
            # step 2: send request and receive data
            print("send API request...")
            response = requests.get(url, timeout=30)
            response.raise_for_status()  # Check the HTTP response status.

            data = response.json()
            print("complete API response:", json.dumps(data, indent=2, ensure_ascii=False))

            # step 3: parse and process data
            return self.parse_and_process_berth_data(data)

        except requests.exceptions.RequestException as e:
            print(f"ShipXY request failed ({type(e).__name__}).")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON parsing failed: {e}")
            return None

    def parse_and_process_berth_data(self, data: dict) -> Optional[Tuple[str, float, float]]:
        """
        parse vessel position data
        return: (ship/berth name, longitude, latitude)
        """
        if not data:
            print("API response data is empty")
            return None

        try:
            # check API response status code
            api_status = data.get('status')
            api_message = data.get('message', 'no additional error information')
            print(f"API response status: {api_status}, message: {api_message}")

            # A nonzero status indicates an API error.
            if api_status != 0:
                print(f"ShipXY API returned status {api_status}; check the status code documentation.")
                return None

            # parse vessel data
            ship_data = data.get('data', {})
            if not ship_data:
                print("The API returned an empty 'data' field; no vessel data found.")
                return None

            # extract vessel information
            ship_name = ship_data.get('ship_name') or ship_data.get('name', 'unknown ship')

            # ShipXY returns longitude in 'lng' rather than 'lon'.
            longitude = ship_data.get('lng')
            latitude = ship_data.get('lat')  # the latitude field is unchanged

            # check that latitude and longitude are present and valid
            if longitude is None or latitude is None:
                print(f"latitude or longitude is missing. longitude field: {longitude}, latitude field: {latitude}")
                # try other possible field names
                longitude = ship_data.get('lon') or ship_data.get('longitude')
                if longitude is None:
                    print("other longitude field names also failed")
                    return None

            # try converting to floating point
            try:
                lon_float = float(longitude)
                lat_float = float(latitude)
            except (TypeError, ValueError) as e:
                print(f"failed to convert latitude or longitude: {e}. original longitude: {longitude}, original latitude: {latitude}")
                return None

            # check whether the coordinates are 0 or obviously invalid
            if lon_float == 0.0 and lat_float == 0.0:
                print("warning: both coordinates are 0, this usually indicates invalid data or that the ship has not enabled AIS equipment.")
            elif lon_float == 0.0:
                print("warning: the retrieved longitude is 0, the data may be invalid.")

            print(f"vessel found: {ship_name}, longitude: {lon_float}, latitude: {lat_float}")
            return (f"{ship_name} berth", lon_float, lat_float)

        except Exception as e:
            print(f"unexpected error while parsing or processing data: {e}")
            import traceback
            traceback.print_exc()
            return None


class CoastlineDataProvider:
    """
    coastline data provider
    use built-in coastline data and OpenStreetMap data for a dual check
    """

    def __init__(self):
        # built-in coastline data for major Chinese ports
        self.coastline_data = {
            "Qingdao Port": [
                (120.3000, 36.0500, "Qingdao coastline"),
                (120.3050, 36.0520, "Qingdao coastline"),
                (120.3100, 36.0550, "Qingdao coastline"),
                (120.3150, 36.0580, "Qingdao coastline"),
                (120.3200, 36.0620, "Qingdao coastline"),
                (120.3250, 36.0650, "Qingdao coastline"),
                (120.3300, 36.0680, "Qingdao coastline"),
                (120.3350, 36.0720, "Qingdao coastline"),
                (120.3400, 36.0750, "Qingdao coastline")
            ],
            "Shanghai Port": [
                (121.4500, 31.4000, "Shanghai coastline"),
                (121.4550, 31.4050, "Shanghai coastline"),
                (121.4600, 31.4100, "Shanghai coastline"),
                (121.4650, 31.4150, "Shanghai coastline"),
                (121.4700, 31.4200, "Shanghai coastline"),
                (121.4750, 31.4250, "Shanghai coastline")
            ],
            "Shenzhen Port": [
                (113.8500, 22.5000, "Shenzhen coastline"),
                (113.8550, 22.5050, "Shenzhen coastline"),
                (113.8600, 22.5100, "Shenzhen coastline"),
                (113.8650, 22.5150, "Shenzhen coastline"),
                (113.8700, 22.5200, "Shenzhen coastline")
            ],
            "Tianjin Port": [
                (117.7000, 38.9500, "Tianjin coastline"),
                (117.7050, 38.9550, "Tianjin coastline"),
                (117.7100, 38.9600, "Tianjin coastline"),
                (117.7150, 38.9650, "Tianjin coastline"),
                (117.7200, 38.9700, "Tianjin coastline")
            ],
            "Dalian Port": [
                (121.6500, 38.9000, "Dalian coastline"),
                (121.6550, 38.9050, "Dalian coastline"),
                (121.6600, 38.9100, "Dalian coastline"),
                (121.6650, 38.9150, "Dalian coastline"),
                (121.6700, 38.9200, "Dalian coastline")
            ],
            "Ningbo-Zhoushan Port": [
                (121.9500, 29.9500, "Ningbo-Zhoushan coastline"),
                (121.9550, 29.9550, "Ningbo-Zhoushan coastline"),
                (121.9600, 29.9600, "Ningbo-Zhoushan coastline"),
                (121.9650, 29.9650, "Ningbo-Zhoushan coastline"),
                (121.9700, 29.9700, "Ningbo-Zhoushan coastline")
            ]
        }

        # central coordinates of major ports, used to select the nearest coastline
        self.port_centers = {
            "Qingdao Port": (120.3200, 36.0650),
            "Shanghai Port": (121.4650, 31.4150),
            "Shenzhen Port": (113.8600, 22.5100),
            "Tianjin Port": (117.7100, 38.9600),
            "Dalian Port": (121.6600, 38.9100),
            "Ningbo-Zhoushan Port": (121.9600, 29.9600)
        }

    def get_nearest_coastline(self, lon: float, lat: float) -> List[Tuple[float, float, str]]:
        """
        get coastline data for the nearest port by coordinates
        """
        # calculate distance to each port
        min_distance = float('inf')
        nearest_port = "Qingdao Port"  # default to Qingdao Port

        for port, center in self.port_centers.items():
            distance = math.sqrt((lon - center[0]) ** 2 + (lat - center[1]) ** 2)
            if distance < min_distance:
                min_distance = distance
                nearest_port = port

        print(f"select the nearest port: {nearest_port}, distance: {min_distance:.4f} degrees")
        return self.coastline_data.get(nearest_port, self.coastline_data["Qingdao Port"])

    def get_coastline_data_builtin(self, center_lon: float, center_lat: float) -> List[Tuple[float, float, str]]:
        """
        get built-in coastline data
        """
        coastline_data = self.get_nearest_coastline(center_lon, center_lat)
        print(f"use built-in coastline data: {len(coastline_data)} points")
        return coastline_data

    def get_coastline_data_osm(self, center_lon: float, center_lat: float, radius_km: float = 10) -> List[
        Tuple[float, float, str]]:
        """
        from OpenStreetMap get coastline data
        radius_km: search radius (kilometers)
        """
        try:
            # calculate bounding box
            lat_degree = radius_km / 111.0
            lon_degree = radius_km / (111.0 * math.cos(math.radians(center_lat)))

            bbox = (
                center_lon - lon_degree,  # min_lon
                center_lat - lat_degree,  # min_lat
                center_lon + lon_degree,  # max_lon
                center_lat + lat_degree  # max_lat
            )

            print(f"OpenStreetMap search area: {bbox}")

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
                                "OpenStreetMap coastline"
                            ))

            print(f"from OpenStreetMap retrieved {len(coastline_points)} coastline points")
            return coastline_points

        except Exception as e:
            print(f"from OpenStreetMap failed to get coastline data: {e}")
            return []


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
    print("berth-to-coastline position checker (two data sources)")
    print("=" * 50)

    # use your API key
    API_KEY = os.environ['SHIPXY_API_KEY']
    ship_client = ShipXYAPIClient(API_KEY)
    coastline_provider = CoastlineDataProvider()

    # get berth information
    print("\n select how to obtain berth data:")
    print("1. use MMSI query vessel position")
    print("2. enter coordinates manually")

    choice = input("please select(1/2): ").strip()

    if choice == "1":
        # use MMSI query
        mmsi = input("enter ship MMSI(9 digits): ").strip()
        berth_data = ship_client.get_ship_position(mmsi)

        if not berth_data:
            print("unable to use API get vessel information, please check MMSI is correct or use manual input")
            # provide manual input as a fallback
            print("\n switch to manual input:")
            try:
                berth_name = input("enter berth name: ").strip()
                lon = float(input("enter longitude: "))
                lat = float(input("enter latitude: "))
                berth_data = (berth_name, lon, lat)
            except ValueError:
                print("invalid coordinate format, exiting program")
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

    print(f"berth information: {berth_data[0]} ({berth_data[1]}, {berth_data[2]})")

    # get coastline data - two data sources
    print("\n get coastline data...")

    # use built-in coastline data
    coastline_data_builtin = coastline_provider.get_coastline_data_builtin(berth_data[1], berth_data[2])

    # use OpenStreetMap coastline data
    coastline_data_osm = coastline_provider.get_coastline_data_osm(berth_data[1], berth_data[2])

    # check spatial relationship - two data sources
    tolerance = 0.001  # tolerance, adjust as needed

    # check using built-in data
    is_on_coastline_builtin, coastline_name_builtin = is_berth_on_coastline(berth_data, coastline_data_builtin,
                                                                            tolerance)

    # use OpenStreetMap data check
    is_on_coastline_osm, coastline_name_osm = is_berth_on_coastline(berth_data, coastline_data_osm, tolerance)

    # combined decision
    print("\n" + "=" * 50)
    print("dual-source check results:")
    print(f"built-in data: {'on the coastline' if is_on_coastline_builtin else 'not on the coastline'}")
    print(f"OpenStreetMap data: {'on the coastline' if is_on_coastline_osm else 'not on the coastline'}")
    print("=" * 50)

    # final decision logic: if either data source indicates the point is on the coastline, consider it on the coastline
    if is_on_coastline_builtin or is_on_coastline_osm:
        # prefer the coastline name from built-in data, otherwise use OpenStreetMap of
        coastline_name = coastline_name_builtin if is_on_coastline_builtin else coastline_name_osm
        print(f"{berth_data[0]} at {coastline_name} on")
    else:
        print(f"{berth_data[0]} not on the coastline")


if __name__ == "__main__":
    main()
