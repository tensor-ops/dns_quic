#!/usr/bin/env python3
"""Verified traffic generation + tcpdump capture + measured IPv4 packet features.

Linux / Python 3.11+. No synthetic measurements or success fallbacks.
See README.md before collection. HTTPS/DoH over TCP explicitly use HTTP/1.1.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import csv
import hashlib
import http.client
import importlib.metadata
import ipaddress
import json
import os
from pathlib import Path
import platform
import random
import re
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal
from functools import partial
from urllib.parse import urlsplit
import uuid

import dns.message
import dns.rcode
import certifi
from aioquic.asyncio.client import connect
from aioquic.asyncio.protocol import QuicConnectionProtocol
from aioquic.h3.connection import H3Connection, H3_ALPN
from aioquic.h3.events import HeadersReceived, DataReceived
from aioquic.quic.configuration import QuicConfiguration
from aioquic.quic.events import (
    ConnectionTerminated, ProtocolNegotiated, StreamDataReceived, StreamReset,
)
import dpkt

CLASSES = ("DOQ", "DOH3", "DOH", "HTTPS_WEB", "HTTP3_WEB", "QUIC_ECHO")
DNS_CLASSES = {"DOQ", "DOH3", "DOH"}
ECHO_ALPN = "research-echo/1"
FEATURE_COLUMNS = ["Current packet size", "Previous packet size",
                   "Current time gap", "Previous time gap"]
CSV_COLUMNS = FEATURE_COLUMNS + ["direction", "traffic_class", "binary_label",
    "network", "run_id", "session_id", "packet_index", "timestamp_epoch_s"]
DEFAULT_DOMAINS = ["example.com", "wikipedia.org", "github.com", "python.org",
                   "bbc.com", "cloudflare.com", "microsoft.com", "google.com"]
DEFAULT_WEB = ["https://www.cloudflare.com/", "https://www.google.com/"]


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def endpoint(url):
    u = urlsplit(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.fragment:
        raise ValueError("Use an https:// URL without credentials or fragment")
    host = u.hostname.encode("idna").decode("ascii")
    port = u.port or 443
    path = u.path or "/"
    if u.query:
        path += "?" + u.query
    path.encode("ascii")  # supply URL-escaped paths
    if any(c in path + host for c in "\r\n"):
        raise ValueError("Invalid URL")
    authority = host if port == 443 else f"{host}:{port}"
    return host, port, path, authority


def make_dns_query(domain):
    q = dns.message.make_query(domain, "A")
    q.id = 0  # mandatory for DoQ; also appropriate for DoH
    return q


def validate_dns(body, query):
    answer = dns.message.from_wire(body)
    if not query.is_response(answer):
        raise ValueError("DNS response does not match the query")
    if answer.rcode() not in (dns.rcode.NOERROR, dns.rcode.NXDOMAIN):
        raise ValueError(f"DNS error: {dns.rcode.to_text(answer.rcode())}")
    return {"dns_rcode": dns.rcode.to_text(answer.rcode()),
            "answer_rrsets": len(answer.answer)}


def validate_http(status, headers, body, query=None):
    if query is not None:
        if status != 200:
            raise ValueError(f"DoH HTTP status {status}")
        content_type = headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/dns-message":
            raise ValueError(f"Unexpected DoH content type: {content_type!r}")
        return validate_dns(body, query)
    # Redirects are not silently labeled as successful page downloads.
    if not 200 <= status < 300 or not body:
        raise ValueError(f"Web response rejected: status={status}, bytes={len(body)}")
    return {}


class H3Client(QuicConnectionProtocol):
    """One HTTP/3 request; process actual H3 response events through stream FIN."""
    def __init__(self, *args, max_body=8 * 1024 * 1024, **kwargs):
        super().__init__(*args, **kwargs)
        self.http = H3Connection(self._quic)
        self.alpn = None
        self.stream_id = None
        self.future = None
        self.headers = {}
        self.body = bytearray()
        self.max_body = max_body

    def fail(self, exc):
        if self.future is not None and not self.future.done():
            self.future.set_exception(exc)

    def quic_event_received(self, event):
        if isinstance(event, ProtocolNegotiated):
            self.alpn = event.alpn_protocol
        if isinstance(event, ConnectionTerminated):
            self.fail(ConnectionError(f"QUIC closed: {event.error_code} {event.reason_phrase}"))
            return
        if isinstance(event, StreamReset) and event.stream_id == self.stream_id:
            self.fail(ConnectionError(f"HTTP/3 stream reset: {event.error_code}"))
            return
        try:
            for item in self.http.handle_event(event):
                if not isinstance(item, (HeadersReceived, DataReceived)):
                    continue
                if item.stream_id != self.stream_id or self.future is None or self.future.done():
                    continue
                if isinstance(item, HeadersReceived):
                    incoming = {k.decode("ascii"): v.decode("latin1") for k, v in item.headers}
                    if ":status" not in incoming or int(incoming[":status"]) >= 200:
                        self.headers.update(incoming)
                else:
                    self.body.extend(item.data)
                    if len(self.body) > self.max_body:
                        raise ValueError("HTTP/3 response exceeds --max-body; session excluded")
                if item.stream_ended:
                    self.future.set_result((int(self.headers.get(":status", "0")),
                                            self.headers, bytes(self.body)))
        except Exception as exc:
            self.fail(exc)
            self.close()

    async def get(self, authority, path, accept):
        if self.alpn not in H3_ALPN:
            raise ValueError(f"HTTP/3 not negotiated: {self.alpn}")
        self.stream_id = self._quic.get_next_available_stream_id()
        self.future = asyncio.get_running_loop().create_future()
        self.http.send_headers(self.stream_id, [
            (b":method", b"GET"), (b":scheme", b"https"),
            (b":authority", authority.encode("ascii")), (b":path", path.encode("ascii")),
            (b"accept", accept.encode("ascii")), (b"user-agent", b"MetadataResearch/1.0"),
        ], end_stream=True)
        self.transmit()
        return await self.future


class StreamClient(QuicConnectionProtocol):
    """DoQ / custom echo: read the actual response until FIN."""
    def __init__(self, *args, max_body=65537, **kwargs):
        super().__init__(*args, **kwargs)
        self.alpn = None
        self.future = None
        self.stream_id = None
        self.body = bytearray()
        self.max_body = max_body

    def quic_event_received(self, event):
        if isinstance(event, ProtocolNegotiated):
            self.alpn = event.alpn_protocol
        if self.future is None or self.future.done():
            return
        if isinstance(event, ConnectionTerminated):
            self.future.set_exception(ConnectionError(f"QUIC closed: {event.error_code} {event.reason_phrase}"))
        elif isinstance(event, StreamReset) and event.stream_id == self.stream_id:
            self.future.set_exception(ConnectionError(f"QUIC stream reset: {event.error_code}"))
        elif isinstance(event, StreamDataReceived) and event.stream_id == self.stream_id:
            self.body.extend(event.data)
            if len(self.body) > self.max_body:
                self.future.set_exception(ValueError("QUIC response exceeds size limit"))
                self.close()
            elif event.end_stream:
                self.future.set_result(bytes(self.body))

    async def exchange(self, payload, expected_alpn):
        if self.alpn != expected_alpn:
            raise ValueError(f"Expected {expected_alpn}, negotiated {self.alpn}")
        self.stream_id = self._quic.get_next_available_stream_id()
        self.future = asyncio.get_running_loop().create_future()
        self._quic.send_stream_data(self.stream_id, payload, end_stream=True)
        self.transmit()
        return await self.future


async def quic_request(kind, ip, port, host, local_port, path, authority, query, args):
    alpn = H3_ALPN if kind in ("DOH3", "HTTP3_WEB") else ["doq" if kind == "DOQ" else ECHO_ALPN]
    config = QuicConfiguration(is_client=True, alpn_protocols=alpn,
                               server_name=host, idle_timeout=args.timeout)
    if args.ca_file:
        config.load_verify_locations(cafile=certifi.where(), cadata=Path(args.ca_file).read_bytes())
    config.verify_mode = ssl.CERT_REQUIRED
    client = partial(H3Client, max_body=args.max_body) if kind in ("DOH3", "HTTP3_WEB") else StreamClient
    async with connect(ip, port, configuration=config, create_protocol=client,
                       local_port=local_port) as protocol:
        if kind in ("DOH3", "HTTP3_WEB"):
            status, headers, body = await protocol.get(authority, path,
                "application/dns-message" if query is not None else "*/*")
            info = validate_http(status, headers, body, query)
            return dict(info, alpn=protocol.alpn, http_status=status, response_bytes=len(body))
        if kind == "DOQ":
            wire = query.to_wire()
            response = await protocol.exchange(len(wire).to_bytes(2, "big") + wire, "doq")
            if len(response) < 2 or int.from_bytes(response[:2], "big") != len(response) - 2:
                raise ValueError("Invalid DoQ length prefix / incomplete response")
            return dict(validate_dns(response[2:], query), alpn=protocol.alpn,
                        response_bytes=len(response) - 2)
        # Random workload bytes are ACTUALLY SENT and their echo is checked.
        # They are never used as fabricated capture sizes or timestamps.
        payload = os.urandom(args.echo_bytes)
        response = await protocol.exchange(payload, ECHO_ALPN)
        if response != payload:
            raise ValueError("QUIC echo response did not match transmitted bytes")
        return {"alpn": protocol.alpn, "response_bytes": len(response), "echo_verified": True}


def tcp_request(sock, ip, port, host, path, authority, query, args):
    """HTTP/1.1 only. Application bytes validate ground truth, not packet features."""
    context = ssl.create_default_context()
    if args.ca_file:
        context.load_verify_locations(cafile=args.ca_file)
    context.set_alpn_protocols(["http/1.1"])
    deadline = time.monotonic() + args.timeout
    sock.settimeout(args.timeout)
    sock.connect((ip, port))
    with context.wrap_socket(sock, server_hostname=host) as tls:
        if tls.selected_alpn_protocol() not in (None, "http/1.1"):
            raise ValueError("Unexpected ALPN for HTTP/1.1 client")
        accept = "application/dns-message" if query is not None else "*/*"
        request = (f"GET {path} HTTP/1.1\r\nHost: {authority}\r\n"
                   f"User-Agent: MetadataResearch/1.0\r\nAccept: {accept}\r\n"
                   "Accept-Encoding: identity\r\nConnection: close\r\n\r\n").encode("ascii")
        tls.sendall(request)
        response = http.client.HTTPResponse(tls)
        response.begin()
        body = bytearray()
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("HTTP response deadline exceeded")
            tls.settimeout(remaining)
            chunk = response.read1(min(65536, args.max_body + 1 - len(body)))
            if not chunk:
                if response.length not in (None, 0):
                    raise ValueError("Incomplete HTTP response body")
                break
            body.extend(chunk)
            if len(body) > args.max_body:
                raise ValueError("HTTP response exceeds --max-body; session excluded")
        headers = {k.lower(): v for k, v in response.getheaders()}
        info = validate_http(response.status, headers, bytes(body), query)
        if response.version != 11:
            raise ValueError("Expected an HTTP/1.1 response")
        return dict(info, alpn=tls.selected_alpn_protocol(), http_version="HTTP/1.1",
                    tls_version=tls.version(), http_status=response.status, response_bytes=len(body))


def bpf_filter(local_ip, local_port, remote_ip, remote_port, transport):
    # All parts come from parsed IP addresses, integer ports and our transport enum.
    ipaddress.IPv4Address(local_ip)
    ipaddress.IPv4Address(remote_ip)
    if transport not in ("tcp", "udp"):
        raise ValueError("Invalid transport")
    return (f"ip and {transport} and ((src host {local_ip} and src port {int(local_port)} "
            f"and dst host {remote_ip} and dst port {int(remote_port)}) or "
            f"(src host {remote_ip} and src port {int(remote_port)} "
            f"and dst host {local_ip} and dst port {int(local_port)}))")


class Capture:
    def __init__(self, iface, pcap, bpf):
        import getpass
        self.pcap = Path(pcap)
        self.log = self.pcap.with_suffix(".tcpdump.log")
        self.command = ["tcpdump", "-i", iface, "-nn", "-s", "0", "-U", "-B", "4096",
                        "-Z", getpass.getuser(), "-w", str(self.pcap), bpf]
        self.proc = None
        self.handle = None

    def start(self):
        self.handle = self.log.open("wb")
        self.proc = subprocess.Popen(self.command, stdout=subprocess.DEVNULL, stderr=self.handle,
                                     env=dict(os.environ, LC_ALL="C"))
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("tcpdump failed: " + self.log.read_text(errors="replace")[-1500:])
            if "listening on" in self.log.read_text(errors="replace"):
                return
            time.sleep(0.05)
        raise RuntimeError("tcpdump did not signal capture readiness")

    def stop(self):
        forced = False
        unexpected_exit = self.proc is not None and self.proc.poll() is not None
        if self.proc is not None and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGINT)
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                forced = True
                self.proc.kill()
                self.proc.wait()
        if self.handle:
            self.handle.close()
        text = self.log.read_text(errors="replace") if self.log.exists() else ""
        dropped = re.search(r"(\d+) packets? dropped by kernel", text)
        return {"kernel_dropped": int(dropped.group(1)) if dropped else None,
                "forced_stop": forced, "unexpected_exit": unexpected_exit,
                "returncode": self.proc.returncode if self.proc else None}


def decode_link_packet(buf, linktype):
    if linktype == 1:  # Ethernet, including decoded VLAN tags
        return dpkt.ethernet.Ethernet(buf).data
    if linktype == 113:  # Linux cooked v1
        return dpkt.sll.SLL(buf).data
    if linktype == 276:  # Linux cooked v2
        return dpkt.sll2.SLL2(buf).data
    if linktype in (12, 101, 228):  # raw IP / raw IPv4
        return dpkt.ip.IP(buf) if buf and buf[0] >> 4 == 4 else None
    if linktype == 0:  # loopback/null
        return dpkt.loopback.Loopback(buf).data
    raise ValueError(f"Unsupported PCAP link type: {linktype}")


def extract_rows(pcap, local_ip, local_port, remote_ip, remote_port, transport,
                 metadata, mtu=1500):
    """Read actual IPv4 total lengths and PCAP timestamps; reject damaged captures.

    Includes handshake packets, TCP ACKs, retransmissions and connection close.
    One UDP datagram is one observation, even if multiple QUIC packets are coalesced.
    """
    layer = dpkt.tcp.TCP if transport == "tcp" else dpkt.udp.UDP
    observations = []
    with Path(pcap).open("rb") as handle:
        reader = dpkt.pcap.Reader(handle)
        for timestamp, buf in reader:
            ip = decode_link_packet(buf, reader.datalink())
            if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, layer):
                continue
            l4 = ip.data
            src, dst = socket.inet_ntoa(ip.src), socket.inet_ntoa(ip.dst)
            forward = (src, int(l4.sport), dst, int(l4.dport)) == (
                local_ip, local_port, remote_ip, remote_port)
            reverse = (src, int(l4.sport), dst, int(l4.dport)) == (
                remote_ip, remote_port, local_ip, local_port)
            if not forward and not reverse:
                continue
            if ip.offset or ip.mf:
                raise ValueError("Fragmented IPv4 session: not supported by this extractor")
            size = int(ip.len)
            if size < 20 or len(ip) < size:
                raise ValueError("Truncated or invalid captured IPv4 packet")
            if size > mtu:
                raise ValueError(f"Captured IP length {size} > interface MTU {mtu}; check GRO/GSO/TSO/LRO")
            stamp = timestamp if isinstance(timestamp, Decimal) else Decimal(str(timestamp)).quantize(Decimal("0.000001"))
            if observations and stamp < observations[-1][1]:
                raise ValueError("Non-monotonic capture timestamps; session excluded")
            observations.append((size, stamp, 1 if forward else -1))
    if len(observations) < 2 or {x[2] for x in observations} != {1, -1}:
        raise ValueError("No complete bidirectional capture; check --interface and routing")
    rows, previous_size, previous_time, previous_gap = [], 0, None, Decimal(0)
    for index, (size, stamp, direction) in enumerate(observations):
        gap = Decimal(0) if previous_time is None else stamp - previous_time
        rows.append({"Current packet size": size, "Previous packet size": previous_size,
            "Current time gap": str(gap), "Previous time gap": str(previous_gap),
            "direction": direction, "traffic_class": metadata["traffic_class"],
            "binary_label": int(metadata["traffic_class"] in DNS_CLASSES),
            "network": metadata["network"], "run_id": metadata["run_id"],
            "session_id": metadata["session_id"], "packet_index": index,
            "timestamp_epoch_s": str(stamp)})
        previous_size, previous_time, previous_gap = size, stamp, gap
    return rows


def resolve_ipv4(host, port):
    return socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]


def route_source(remote_ip, port):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect((remote_ip, port))  # selects a route; sends no UDP application data
        return probe.getsockname()[0]


def reserve_socket(local_ip, transport):
    if transport == "tcp":
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind((local_ip, 0))
    else:
        # aioquic uses a dual-stack socket; briefly reserve its future local port.
        sock = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        sock.bind(("::", 0))
    return sock


def collect_one(kind, attempt, args, run_dir, run_id, domains, mtu):
    sid = f"{kind.lower()}_{attempt:05d}_{uuid.uuid4().hex[:8]}"
    meta = {"session_id": sid, "run_id": run_id, "network": args.network,
            "traffic_class": kind, "started_utc": utc_now(), "status": "failed"}
    pcap = run_dir / "pcaps" / f"{sid}.pcap"
    cap, sock, rows = None, None, []
    error = None
    rng = random.Random(f"{args.seed}:{kind}:{attempt}")
    try:
        query = make_dns_query(rng.choice(domains)) if kind in DNS_CLASSES else None
        if query is not None:
            meta["query_domain"] = query.question[0].name.to_text()
        if kind == "DOQ":
            host, port, path, authority = args.doq_host, args.doq_port, "", ""
        elif kind == "QUIC_ECHO":
            host, port, path, authority = args.echo_host, args.echo_port, "", ""
        else:
            urls = args.doh_url if kind in DNS_CLASSES else args.web_url
            url = rng.choice(urls)
            host, port, path, authority = endpoint(url)
            meta["url"] = url
            if query is not None:
                encoded = base64.urlsafe_b64encode(query.to_wire()).decode("ascii").rstrip("=")
                path += ("&" if "?" in path else "?") + "dns=" + encoded
        ip = resolve_ipv4(host, port)
        local_ip = route_source(ip, port)
        transport = "tcp" if kind in ("DOH", "HTTPS_WEB") else "udp"
        sock = reserve_socket(local_ip, transport)
        local_port = sock.getsockname()[1]
        meta.update(remote_host=host, remote_ip=ip, remote_port=port,
                    local_ip=local_ip, local_port=local_port, transport=transport,
                    pcap=str(pcap.relative_to(run_dir)))
        cap = Capture(args.interface, pcap, bpf_filter(local_ip, local_port, ip, port, transport))
        cap.start()  # handshake begins only after tcpdump is ready
        if transport == "tcp":
            result = tcp_request(sock, ip, port, host, path, authority, query, args)
        else:
            sock.close()  # aioquic binds this port; collision becomes a logged failure
            async def exchange():
                return await asyncio.wait_for(quic_request(kind, ip, port, host, local_port,
                    path, authority, query, args), timeout=args.timeout)
            result = asyncio.run(exchange())
        meta["application"] = result
        meta["application_verified"] = True
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    finally:
        if sock is not None:
            sock.close()
        if cap is not None:
            time.sleep(args.capture_tail)
            meta["capture"] = cap.stop()
    try:
        if error:
            raise RuntimeError(error)
        stats = meta["capture"]
        if stats["kernel_dropped"] != 0 or stats["forced_stop"] or stats["unexpected_exit"] or stats["returncode"] != 0:
            raise ValueError(f"Capture quality check failed: {stats}")
        rows = extract_rows(pcap, local_ip, local_port, ip, port, transport, meta, mtu)
        meta.update(status="accepted", packet_rows=len(rows))
    except Exception as exc:
        meta["error"] = f"{type(exc).__name__}: {exc}"
        rows = []
    if pcap.exists():
        meta["pcap_sha256"] = hashlib.sha256(pcap.read_bytes()).hexdigest()
    meta["finished_utc"] = utc_now()
    return rows, meta


def append_json(path, value):
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(value, sort_keys=True) + "\n")
        f.flush()


def arguments():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--network", required=True, help="Operator-supplied label; does not switch ISP")
    p.add_argument("--interface", required=True, help="Actual Linux capture interface, e.g. wlp2s0; not 'any'")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--sessions-per-class", type=int, help="Successful sessions per class (default 20)")
    group.add_argument("--target", type=int, help="Minimum measured packet rows per class; retain whole sessions")
    p.add_argument("--classes", nargs="+", choices=CLASSES, default=list(CLASSES[:-1]))
    p.add_argument("--max-attempts-per-class", type=int, default=1000)
    p.add_argument("--output", type=Path, default=Path("captures"))
    p.add_argument("--domains-file", type=Path, help="One DNS query domain per line")
    p.add_argument("--doh-url", action="append", help="Repeat for more resolvers; used for DOH and DOH3")
    p.add_argument("--web-url", action="append", help="Repeat for web targets; HTTPS and H3 must succeed independently")
    p.add_argument("--doq-host", default="dns.adguard-dns.com")
    p.add_argument("--doq-port", type=int, default=853)
    p.add_argument("--echo-host", help="Your own research-echo/1 server; required for QUIC_ECHO")
    p.add_argument("--echo-port", type=int, default=4433)
    p.add_argument("--echo-bytes", type=int, default=4096)
    p.add_argument("--ca-file", help="Optional trusted CA PEM for your test server; verification remains enabled")
    p.add_argument("--timeout", type=float, default=15)
    p.add_argument("--max-body", type=int, default=8 * 1024 * 1024)
    p.add_argument("--capture-tail", type=float, default=1.15)
    p.add_argument("--pause-min", type=float, default=0.3)
    p.add_argument("--pause-max", type=float, default=0.8)
    p.add_argument("--seed", type=int, default=42, help="Reproducible workload choices; never generates measurements")
    args = p.parse_args()
    args.sessions_per_class = args.sessions_per_class if args.sessions_per_class is not None else 20
    args.doh_url = args.doh_url or ["https://cloudflare-dns.com/dns-query"]
    args.web_url = args.web_url or DEFAULT_WEB
    args.classes = list(dict.fromkeys(args.classes))
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.network):
        p.error("--network may contain only letters, numbers, _ and -")
    if args.interface == "any" or args.interface not in dict((n, i) for i, n in socket.if_nameindex()):
        p.error("Choose one actual interface from: " + ", ".join(n for _, n in socket.if_nameindex()))
    if args.sessions_per_class < 1 or (args.target is not None and args.target < 1) or args.max_attempts_per_class < 1:
        p.error("Session, target and attempt counts must be positive")
    if args.timeout <= 0 or args.capture_tail < 0 or not 0 <= args.pause_min <= args.pause_max:
        p.error("Invalid timeout/pause values")
    if args.max_body < 1 or not 1 <= args.echo_bytes <= 65535:
        p.error("Invalid body or echo size")
    if "QUIC_ECHO" in args.classes and not args.echo_host:
        p.error("QUIC_ECHO requires --echo-host for your own server")
    for url in args.doh_url + args.web_url:
        try:
            endpoint(url)
        except ValueError as exc:
            p.error(str(exc))
    return args


def main():
    args = arguments()
    if platform.system() != "Linux" or not shutil.which("tcpdump"):
        raise SystemExit("Requires Linux and tcpdump. See README.md.")
    domains = DEFAULT_DOMAINS
    if args.domains_file:
        domains = [x.strip() for x in args.domains_file.read_text().splitlines()
                   if x.strip() and not x.lstrip().startswith("#")]
    if not domains:
        raise SystemExit("Domain list is empty")
    for name in domains:
        make_dns_query(name)
    mtu = int((Path("/sys/class/net") / args.interface / "mtu").read_text())
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:8]
    run_dir = args.output / args.network.lower() / run_id
    (run_dir / "pcaps").mkdir(parents=True, exist_ok=False)
    config = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}
    config.update(run_id=run_id, interface_mtu=mtu, created_utc=utc_now(),
        python=sys.version, platform=platform.platform(),
        versions={name: importlib.metadata.version(name) for name in ("aioquic", "dnspython", "dpkt")},
        feature_columns=FEATURE_COLUMNS, measurement="IPv4 total length and PCAP timestamps",
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        capture_includes="handshake, ACKs, retransmissions, application traffic and close",
        dns_domains=domains)
    (run_dir / "run.json").write_text(json.dumps(config, indent=2) + "\n")
    state = {c: {"attempts": 0, "accepted_sessions": 0, "packet_rows": 0} for c in args.classes}
    schedule = random.Random(args.seed)
    interrupted = False
    print(f"Output: {run_dir.resolve()}", flush=True)
    print("Network label is manual. Capture must use the active Jio/Airtel interface.", flush=True)

    def complete(c):
        s = state[c]
        return s["packet_rows"] >= args.target if args.target else s["accepted_sessions"] >= args.sessions_per_class

    with (run_dir / "packets.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        try:
            while True:
                active = [c for c in args.classes if not complete(c) and
                          state[c]["attempts"] < args.max_attempts_per_class]
                if not active:
                    break
                schedule.shuffle(active)  # interleave classes to reduce time-of-run confounding
                for kind in active:
                    state[kind]["attempts"] += 1
                    rows, meta = collect_one(kind, state[kind]["attempts"], args, run_dir, run_id, domains, mtu)
                    append_json(run_dir / "sessions.jsonl", meta)
                    if rows:
                        writer.writerows(rows)
                        out.flush()
                        state[kind]["accepted_sessions"] += 1
                        state[kind]["packet_rows"] += len(rows)
                        print(f"{kind}: accepted {len(rows)} packets; {state[kind]}", flush=True)
                    else:
                        print(f"{kind}: EXCLUDED — {meta.get('error', 'unknown error')}", flush=True)
                    time.sleep(schedule.uniform(args.pause_min, args.pause_max))
        except KeyboardInterrupt:
            interrupted = True
            print("Stopped; completed records and raw captures are retained.", flush=True)
    summary = {"run_id": run_id, "network": args.network, "interrupted": interrupted,
               "classes": state, "all_targets_met": all(complete(c) for c in args.classes)}
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))

    # Auto-export combined and per-class datasets
    try:
        packets_file = run_dir / "packets.csv"
        if packets_file.exists() and packets_file.stat().st_size > 0:
            prefix = args.network.lower()
            export_dir = args.output / f"{prefix}_50k" if args.target == 10000 else run_dir / "export"
            export_dir.mkdir(parents=True, exist_ok=True)
            import pandas as pd
            df = pd.read_csv(packets_file)
            combined_name = f"{prefix}_50k.csv" if args.target == 10000 else f"final_multiprotocol_dataset_{prefix}.csv"
            df.to_csv(export_dir / combined_name, index=False)
            for cls_name in df["traffic_class"].unique():
                sub = df[df["traffic_class"] == cls_name]
                cls_clean = cls_name.lower()
                suffix = "10k" if args.target == 10000 else f"{len(sub)}"
                sub.to_csv(export_dir / f"{prefix}_{cls_clean}_{suffix}.csv", index=False)
            print(f"Auto-exported datasets to: {export_dir.resolve()}", flush=True)
    except Exception as e:
        print(f"Auto-export notice: {e}", flush=True)

    return 0 if summary["all_targets_met"] else 2


if __name__ == "__main__":
    sys.exit(main())
