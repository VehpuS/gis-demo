# Tasks

## 1. Remote fetchers

- [ ] 1.1 Implement WMS GetMap fetch for an XYZ tile (3857 native and 4326 + reproject); verify against a mocked server that returned tiles are 256x256 and georeferenced to the tile bounds
- [ ] 1.2 Implement WMTS fetch for GoogleMapsCompatible and non-Mercator matrix sets with mosaic + warp; verify with fixture tiles and a seam test across adjacent tiles
- [ ] 1.3 Add `time` handling and validation against the layer's time dimension; verify 400 on out-of-range time

## 2. Unified tile endpoint

- [ ] 2.1 Add `/api/tiles/{layer_id:path}/{z:int}/{x:int}/{y:int}.png` dispatching to Terracotta or the remote fetchers; verify both kinds return PNGs via FastAPI's `TestClient`, including ids with `/` (`tc:dem/glo30`) and `:` (`emodnet-bathymetry:emodnet:mean`)
- [ ] 2.2 Return transparent tiles outside layer bounds without upstream calls; verify with a request counter on the mock

## 3. Cache and limits

- [ ] 3.1 Add disk cache with TTL keyed by layer/time/z/x/y, never caching failures; verify cache hit on repeat and retry after a mocked 503
- [ ] 3.2 Add per-host rate limiting and concurrency caps, configurable per source; verify with a test that bursts requests and measures upstream call rate

## 4. Colour decoding

- [ ] 4.1 Support declared legends on catalog layers and a `values` fetch path returning masked arrays; verify decoding of a fixture paletted PNG, including unmatched colours masked

## 5. Docs

- [ ] 5.1 Document the tile endpoint, caching and rate-limit settings in `backend/README.md`; verify a GIBS example URL renders a tile locally
