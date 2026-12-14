# Tasks

## 1. Resolver and evaluation

- [ ] 1.1 Implement variable resolution to masked arrays for Terracotta and bridge layers (band, time), fetched concurrently; verify with tests mixing a fixture COG and a mocked decoded WMS layer
- [ ] 1.2 Add `/api/compute/{z}/{x}/{y}.png` using `terracotta.expressions`, with limits on length, variables and time; verify rejection of unsafe expressions and too many variables

## 2. Styling

- [ ] 2.1 Support colormap + stretch and classified breaks; verify output colours on a synthetic gradient tile

## 3. Derived layers

- [ ] 3.1 Store derived layers in the catalog with cycle detection; verify chained evaluation and cycle rejection in tests

## 4. Queries

- [ ] 4.1 Add point query endpoint returning each input and result value; verify against known fixture pixels
- [ ] 4.2 Add polygon stats endpoint with tile-count limit; verify stats on a fixture and 400 on oversized polygons

## 5. Workbench UI

- [ ] 5.1 CodeMirror expression editor with variable binding picker and backend validation messages; verify invalid input shows error and keeps prior result
- [ ] 5.2 Live result layer and save-as-derived-layer; verify saved layer appears in the catalog
- [ ] 5.3 Point inspector and polygon stats with histogram; verify against mocked query responses
- [ ] 5.4 Include expressions and bindings in the shared URL state; verify round-trip in a Playwright test

## 6. Docs

- [ ] 6.1 Document expression syntax, bindings and examples (NDWI, flood mask, land cover filter) in `backend/README.md`; verify examples run locally
