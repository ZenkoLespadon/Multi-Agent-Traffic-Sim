import xml.etree.ElementTree as ET

# === Paramètre ===
OSM_FILE = "mapping 1 v3.osm"

# === Chargement ===
tree = ET.parse(OSM_FILE)
root = tree.getroot()

# === Structures ===
nodes = {}
ways = []

# === Collecte des nœuds ===
print("\n🔹 Tous les nœuds avec leurs tags :")
for node in root.findall('node'):
    node_id = node.attrib['id']
    lat = node.attrib['lat']
    lon = node.attrib['lon']
    tags = {tag.attrib['k']: tag.attrib['v'] for tag in node.findall('tag')}
    nodes[node_id] = (lat, lon, tags)
    if tags:
        print(f"[NODE] id={node_id} ({lat}, {lon}) → tags: {tags}")

# === Collecte des ways ===
print("\n🔸 Toutes les ways avec leurs tags et nœuds associés :")
for way in root.findall('way'):
    way_id = way.attrib['id']
    nds = [nd.attrib['ref'] for nd in way.findall('nd')]
    tags = {tag.attrib['k']: tag.attrib['v'] for tag in way.findall('tag')}
    ways.append((way_id, nds, tags))
    print(f"[WAY] id={way_id} → tags: {tags}")
    print(f"      ↳ nœuds: {nds}\n")
