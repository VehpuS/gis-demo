"""Outbound request guard for public deployments.

The layer server fetches URLs that users type (capabilities documents, then tiles from those
services). On a cloud host that would let anyone reach internal addresses, such as the instance
metadata server, through it. ``GuardedTransport`` refuses requests, redirects included, to hosts
that resolve to loopback, private, link-local or other non-public addresses.

Resolution happens before httpx connects, so a host that changes its DNS answer between the two
could still slip through; that is acceptable for a demo and documented in the deployment design.
"""

from __future__ import annotations

import asyncio
import ipaddress
import socket

import httpx


class BlockedAddressError(httpx.ConnectError):
    """The request's host is not a public internet address."""


def is_public_address(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%", 1)[0])
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


async def check_host(host: str, port: int) -> None:
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise httpx.ConnectError(f"Cannot resolve {host}: {exc}") from exc
    blocked = sorted({info[4][0] for info in infos if not is_public_address(info[4][0])})
    if blocked:
        raise BlockedAddressError(
            f"{host} resolves to a non-public address ({', '.join(blocked)}); "
            "this server only fetches from the public internet"
        )


class GuardedTransport(httpx.AsyncBaseTransport):
    """Wraps another transport and refuses non-public destinations."""

    def __init__(self, inner: httpx.AsyncBaseTransport | None = None) -> None:
        self.inner = inner or httpx.AsyncHTTPTransport()

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        url = request.url
        if url.scheme not in ("http", "https"):
            raise BlockedAddressError(f"Only http and https URLs are allowed, not {url.scheme}")
        port = url.port or (443 if url.scheme == "https" else 80)
        await check_host(url.host, port)
        return await self.inner.handle_async_request(request)

    async def aclose(self) -> None:
        await self.inner.aclose()
