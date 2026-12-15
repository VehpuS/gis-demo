# Layer server image: FastAPI catalog/tiles API at /api, Terracotta at /tc.

# The full Python image ships git, which pip needs for the pinned Terracotta fork commit.
FROM python:3.12 AS build
WORKDIR /src
COPY pyproject.toml README.md ./
COPY layer_server ./layer_server
RUN pip wheel --no-cache-dir --wheel-dir /wheels .

FROM python:3.12-slim
# rasterio's bundled GDAL needs libexpat, which the slim image leaves out.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libexpat1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=build /wheels /wheels
# Every dependency is already a wheel here; --no-deps keeps pip from fetching the git pin again.
RUN pip install --no-cache-dir --no-deps /wheels/*.whl && rm -rf /wheels

WORKDIR /app
# Catalog, Terracotta database and tile cache live in /data.
ENV LAYER_SERVER_CATALOG_URL=sqlite:////data/catalog.sqlite \
    LAYER_SERVER_TERRACOTTA_DB=/data/terracotta.sqlite \
    LAYER_SERVER_TILE_CACHE_DIR=/data/tile-cache

# PREPARE_DATA=1 loads the seed sources at build time, so a fresh container (for example a
# scaled-to-zero cloud instance) starts with a ready catalog instead of fetching every seed.
ARG PREPARE_DATA=0
RUN mkdir -p /data && if [ "$PREPARE_DATA" = "1" ]; then layer-server prepare-data; fi
VOLUME /data
EXPOSE 8000
CMD ["layer-server", "serve", "--host", "0.0.0.0", "--port", "8000"]
