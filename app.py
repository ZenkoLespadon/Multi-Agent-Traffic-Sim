from OSMMap import OSMMap

if __name__ == "__main__":
    osm_file = "craiova_electroputere.osm"
    osm_map = OSMMap(osm_file)
    osm_map.plot_map()
