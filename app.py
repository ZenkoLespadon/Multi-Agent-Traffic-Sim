import xml.etree.ElementTree as ET
import matplotlib.pyplot as plt

# === OSM File ===
OSM_FILE = "map_1_v4_cleaned_modified.osm"  # Replace with your path if needed

# === Types recognized as "roads" ===
ROUTE_TYPES = {
    'motorway', 'trunk', 'primary', 'secondary', 'tertiary',
    'unclassified', 'residential', 'service', 'living_street',
    'primary_link', 'secondary_link', 'tertiary_link'
}

# === Data Structures ===
nodes = {}
routes, sidewalks = [], []
crosswalks, signalized_crosswalks = [], []
traffic_signals = []

# === Read the OSM file ===
tree = ET.parse(OSM_FILE)
root = tree.getroot()

# === Extract nodes ===
for node in root.findall('node'):
    node_id = node.attrib['id']
    lat = float(node.attrib['lat'])
    lon = float(node.attrib['lon'])
    tags = {tag.attrib['k']: tag.attrib['v'] for tag in node.findall('tag')}
    nodes[node_id] = (lat, lon, tags)

    if tags.get('highway') == 'crossing':
        if tags.get('crossing') == 'traffic_signals':
            signalized_crosswalks.append((lat, lon))
        else:
            crosswalks.append((lat, lon))

    if tags.get('highway') == 'traffic_signals':
        traffic_signals.append((lat, lon))

# === Extract ways ===
for way in root.findall('way'):
    tags = {tag.attrib['k']: tag.attrib['v'] for tag in way.findall('tag')}
    nds = [nd.attrib['ref'] for nd in way.findall('nd')]
    highway_type = tags.get('highway')

    if highway_type:
        if tags.get('footway') == 'sidewalk':
            sidewalks.append(nds)
        elif highway_type in ROUTE_TYPES:
            routes.append(nds)

    if highway_type == 'crossing' or tags.get('footway') == 'crossing':
        coords = [nodes[n][0:2] for n in nds if n in nodes]
        if tags.get('crossing') == 'traffic_signals':
            signalized_crosswalks.append(coords)
        else:
            crosswalks.append(coords)

# === Plot the map ===
plt.figure(figsize=(12, 10))

# Roads
for nds in routes:
    coords = [(nodes[n][1], nodes[n][0]) for n in nds if n in nodes]
    if len(coords) >= 2:
        xs, ys = zip(*coords)
        plt.plot(xs, ys, color='black', linewidth=1.5)

# Sidewalks
for nds in sidewalks:
    coords = [(nodes[n][1], nodes[n][0]) for n in nds if n in nodes]
    if len(coords) >= 2:
        xs, ys = zip(*coords)
        plt.plot(xs, ys, color='purple', linestyle='dashed', linewidth=1.5)

# Crosswalks
for item in crosswalks:
    if isinstance(item, list):
        coords = [(lon, lat) for lat, lon in item]
        if len(coords) >= 2:
            xs, ys = zip(*coords)
            plt.plot(xs, ys, color='deepskyblue', linewidth=2)
    else:
        lon, lat = item[1], item[0]
        plt.scatter(lon, lat, color='deepskyblue', s=20)

# Signalized crosswalks
for item in signalized_crosswalks:
    if isinstance(item, list):
        coords = [(lon, lat) for lat, lon in item]
        if len(coords) >= 2:
            xs, ys = zip(*coords)
            plt.plot(xs, ys, color='limegreen', linewidth=2)
    else:
        lon, lat = item[1], item[0]
        plt.scatter(lon, lat, color='limegreen', s=20)

# Traffic signals
xs = [lon for lat, lon in traffic_signals]
ys = [lat for lat, lon in traffic_signals]
plt.scatter(xs, ys, color='red', s=40, zorder=5)

# === Collect and display green points (signalized crosswalks) ===
green_points = []

for item in signalized_crosswalks:
    if isinstance(item, list):
        for lat, lon in item:
            green_points.append((lat, lon))
    else:
        green_points.append(item)

# Print the list of green points
print("Liste des points verts (signalized crosswalks) :")
for point in green_points:
    print(point)


plt.title("OSM Map: roads, sidewalks, crosswalks, traffic signals")
plt.axis('off')
plt.tight_layout()
plt.show()