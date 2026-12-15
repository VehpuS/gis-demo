import os
import socket
import subprocess
import sys
import time

import httpx


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_serve_starts_and_serves_both_apps(tmp_path):
    port = _free_port()
    env = {
        **os.environ,
        "LAYER_SERVER_CATALOG_URL": f"sqlite:///{tmp_path / 'catalog.sqlite'}",
        "LAYER_SERVER_TERRACOTTA_DB": str(tmp_path / "tc.sqlite"),
        "LAYER_SERVER_LOAD_SEEDS": "false",
    }
    proc = subprocess.Popen(
        [sys.executable, "-m", "layer_server.cli", "serve", "--port", str(port)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(100):
            try:
                if httpx.get(f"{base}/api/health").status_code == 200:
                    break
            except httpx.TransportError:
                time.sleep(0.1)
        assert httpx.get(f"{base}/api/health").json() == {"status": "ok"}
        assert httpx.get(f"{base}/tc/datasets").status_code == 200
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def test_prepare_data_creates_databases_and_exits(tmp_path):
    env = {
        **os.environ,
        "LAYER_SERVER_CATALOG_URL": f"sqlite:///{tmp_path / 'catalog.sqlite'}",
        "LAYER_SERVER_TERRACOTTA_DB": str(tmp_path / "tc.sqlite"),
        "LAYER_SERVER_TILE_CACHE_DIR": str(tmp_path / "cache"),
        "LAYER_SERVER_LOAD_SEEDS": "false",
    }
    result = subprocess.run(
        [sys.executable, "-m", "layer_server.cli", "prepare-data"],
        env=env,
        capture_output=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "catalog.sqlite").exists()
    assert (tmp_path / "tc.sqlite").exists()
