import httpx
import pytest

from layer_server import netguard
from layer_server.app import create_app
from layer_server.tiles import TileService


@pytest.mark.parametrize(
    "address,public",
    [
        ("8.8.8.8", True),
        ("2001:4860:4860::8888", True),
        ("127.0.0.1", False),
        ("10.1.2.3", False),
        ("172.16.0.1", False),
        ("192.168.1.1", False),
        ("169.254.169.254", False),  # cloud metadata server
        ("100.64.0.1", False),  # carrier-grade NAT
        ("0.0.0.0", False),
        ("::1", False),
        ("fd00::1", False),
        ("fe80::1%eth0", False),
        ("::ffff:127.0.0.1", False),
        ("224.0.0.1", False),
    ],
)
def test_is_public_address(address, public):
    assert netguard.is_public_address(address) is public


class _Recorder(httpx.AsyncBaseTransport):
    def __init__(self):
        self.seen = []

    async def handle_async_request(self, request):
        self.seen.append(str(request.url))
        if request.url.path == "/redirect":
            return httpx.Response(302, headers={"location": "http://127.0.0.1/secret"})
        return httpx.Response(200, text="ok")


async def test_guard_blocks_private_hosts_and_redirects():
    inner = _Recorder()
    async with httpx.AsyncClient(transport=netguard.GuardedTransport(inner)) as client:
        with pytest.raises(netguard.BlockedAddressError):
            await client.get("http://169.254.169.254/computeMetadata/v1/")
        with pytest.raises(netguard.BlockedAddressError):
            await client.get("http://localhost:8000/api/sources")
        with pytest.raises(netguard.BlockedAddressError):
            await client.get("http://8.8.8.8/redirect", follow_redirects=True)
    # Only the public first hop reached the network.
    assert inner.seen == ["http://8.8.8.8/redirect"]


async def test_guard_allows_public_hosts():
    inner = _Recorder()
    async with httpx.AsyncClient(transport=netguard.GuardedTransport(inner)) as client:
        response = await client.get("http://8.8.8.8/capabilities")
    assert response.text == "ok"


def test_registering_a_private_source_is_refused_when_guarded(settings):
    from fastapi.testclient import TestClient

    settings.block_private_networks = True
    with TestClient(create_app(settings)) as client:
        response = client.post(
            "/api/sources",
            json={"url": "http://169.254.169.254/wms", "kind": "wms"},
        )
    assert response.status_code == 502
    assert "non-public address" in response.json()["detail"]


def test_tile_cache_size_limit(settings):
    settings.tile_cache_size_mb = 5
    service = TileService(settings, httpx.AsyncClient())
    try:
        assert service.cache.size_limit == 5 * 1024 * 1024
    finally:
        service.close()
