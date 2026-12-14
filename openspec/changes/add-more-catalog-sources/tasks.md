# Tasks

## 1. Seeds

- [x] 1.1 Add terrestris OSM, GEBCO, USGS US Topo and USGS 3DEP hillshade sources to the seed file with licence, attribution and polite limits; verify the seed-file test passes
- [x] 1.2 Import the layers a seeded service still offers and log renamed ones; verify with a test where one seeded layer is missing
- [ ] 1.3 In a session that can reach the hosts, run `pytest -m network` and fix any layer names or attributions that differ; verify the network test passes
- [ ] 1.4 Record trimmed capabilities documents from GIBS, EMODnet, terrestris, GEBCO and USGS as fixtures (with the trimming script) and point the parser tests at them; verify the parser tests pass on recorded documents
- [ ] 1.5 Add ESA WorldCover WMTS (Terrascope) and more Copernicus DEM / WorldCover COG tiles for the demo tour areas; verify tiles render through `/api/tiles`

## 2. Investigations (write up findings in this change's design.md)

- [ ] 2.1 GovMap (Israel): find any public WMS/WMTS/ArcGIS REST endpoint and its terms; record whether it can be seeded
- [ ] 2.2 data.europa.eu catalogue API: sketch "discover sources by keyword" and decide whether it is its own change
- [ ] 2.3 Copernicus Data Space and NASA Earthdata: outline an opt-in credentials model for keyed sources; decide whether it is its own change
- [ ] 2.4 Mine freegisdata.rtwilson.com and cogeo.org for further key-less sources; add the good ones to task 1.5 or a follow-up
