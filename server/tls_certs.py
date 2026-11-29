"""Self-signed local Root CA (100y) and auto-renewed server certificate (800d) for optional HTTPS."""

import ipaddress
import logging
import os
import socket
import ssl
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

log = logging.getLogger("h3.tls")

CA_DAYS = 36500      # 100 years; install and trust once on client devices.
SERVER_DAYS = 800    # Within Apple's 825-day limit for locally trusted leaf certs.
RENEW_WITHIN = 30 * 86400


def _run_openssl(*args):
    proc = subprocess.run(
        ["openssl", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"openssl {' '.join(args[:2])} failed: {msg}")
    return proc.stdout


def discover_san_entries(extra_hosts=()):
    """Collect DNS names and IP addresses for the server certificate's Subject Alternative Name."""
    dns = {"localhost"}
    ips = {"127.0.0.1"}

    hostname = socket.gethostname()
    if hostname:
        dns.add(hostname)

    # Probe outbound interface IP without sending packets.
    for target in ("1.1.1.1", "8.8.8.8"):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.connect((target, 80))
                ips.add(sock.getsockname()[0])
        except OSError:
            pass

    # Enumerate local IPv4 addresses on Linux when `ip` is available.
    try:
        out = subprocess.run(
            ["ip", "-4", "-o", "addr", "show", "scope", "global"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 4:
                addr = parts[3].split("/", 1)[0]
                try:
                    ipaddress.ip_address(addr)
                    ips.add(addr)
                except ValueError:
                    pass
    except OSError:
        pass

    for raw in extra_hosts:
        item = raw.strip()
        if not item:
            continue
        try:
            ipaddress.ip_address(item)
            ips.add(item)
        except ValueError:
            dns.add(item)

    return sorted(dns), sorted(ips)


def _san_signature(dns, ips):
    return "\n".join([*(f"DNS:{d}" for d in dns), *(f"IP:{i}" for i in ips)]) + "\n"


def _create_root_ca(ca_key: Path, ca_crt: Path):
    with TemporaryDirectory() as tmp:
        conf = Path(tmp) / "ca.cnf"
        conf.write_text(
            "[req]\n"
            "distinguished_name = dn\n"
            "x509_extensions = v3_ca\n"
            "prompt = no\n"
            "[dn]\n"
            "CN = MiniMax-H3 Studio Local CA\n"
            "O = MiniMax-H3 Studio\n"
            "[v3_ca]\n"
            "basicConstraints = critical, CA:TRUE\n"
            "keyUsage = critical, digitalSignature, cRLSign, keyCertSign\n"
            "subjectKeyIdentifier = hash\n"
        )
        key_tmp = Path(tmp) / "ca.key"
        crt_tmp = Path(tmp) / "ca.crt"
        _run_openssl("genrsa", "-out", str(key_tmp), "2048")
        _run_openssl(
            "req", "-x509", "-new", "-nodes",
            "-key", str(key_tmp),
            "-sha256",
            "-days", str(CA_DAYS),
            "-config", str(conf),
            "-out", str(crt_tmp),
        )
        ca_key.write_bytes(key_tmp.read_bytes())
        os.chmod(ca_key, 0o600)
        ca_crt.write_bytes(crt_tmp.read_bytes())
        os.chmod(ca_crt, 0o644)
    log.info("generated 100-year local Root CA at %s", ca_crt)


def _server_cert_valid(ca_crt: Path, server_key: Path, server_crt: Path, san_file: Path, expected_san: str):
    if not (server_key.is_file() and server_crt.is_file() and san_file.is_file()):
        return False
    if san_file.read_text() != expected_san:
        return False
    check_exp = subprocess.run(
        ["openssl", "x509", "-checkend", str(RENEW_WITHIN), "-noout", "-in", str(server_crt)],
        capture_output=True,
        check=False,
    )
    if check_exp.returncode != 0:
        return False
    verify = subprocess.run(
        ["openssl", "verify", "-CAfile", str(ca_crt), str(server_crt)],
        capture_output=True,
        check=False,
    )
    return verify.returncode == 0


def _create_server_cert(ca_key: Path, ca_crt: Path, server_key: Path, server_crt: Path, dns, ips):
    with TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        san_lines = [
            *(f"DNS.{idx} = {name}" for idx, name in enumerate(dns, 1)),
            *(f"IP.{idx} = {ip}" for idx, ip in enumerate(ips, 1)),
        ]
        cn = ips[0] if len(ips) == 1 else next((ip for ip in ips if ip != "127.0.0.1"), "localhost")
        req_conf = tmp_dir / "server.cnf"
        req_conf.write_text(
            "[req]\n"
            "distinguished_name = dn\n"
            "prompt = no\n"
            "[dn]\n"
            f"CN = {cn}\n"
            "O = MiniMax-H3 Studio\n"
        )
        ext_conf = tmp_dir / "server.ext"
        ext_conf.write_text(
            "basicConstraints = critical, CA:FALSE\n"
            "keyUsage = critical, digitalSignature, keyEncipherment\n"
            "extendedKeyUsage = serverAuth\n"
            "subjectKeyIdentifier = hash\n"
            "authorityKeyIdentifier = keyid,issuer\n"
            "subjectAltName = @alt_names\n"
            "[alt_names]\n"
            + "\n".join(san_lines)
            + "\n"
        )
        key_tmp = tmp_dir / "server.key"
        csr_tmp = tmp_dir / "server.csr"
        crt_tmp = tmp_dir / "server.crt"
        srl_tmp = tmp_dir / "ca.srl"
        _run_openssl("genrsa", "-out", str(key_tmp), "2048")
        _run_openssl("req", "-new", "-key", str(key_tmp), "-config", str(req_conf), "-out", str(csr_tmp))
        _run_openssl(
            "x509", "-req",
            "-in", str(csr_tmp),
            "-CA", str(ca_crt),
            "-CAkey", str(ca_key),
            "-CAcreateserial",
            "-CAserial", str(srl_tmp),
            "-out", str(crt_tmp),
            "-days", str(SERVER_DAYS),
            "-sha256",
            "-extfile", str(ext_conf),
        )
        server_key.write_bytes(key_tmp.read_bytes())
        os.chmod(server_key, 0o600)
        server_crt.write_bytes(crt_tmp.read_bytes())
        os.chmod(server_crt, 0o644)
    log.info("generated %d-day server TLS cert at %s (SAN: %s)", SERVER_DAYS, server_crt, ", ".join([*dns, *ips]))


def ensure_tls_files(tls_dir: Path, extra_hosts=()):
    """Ensure cached Root CA and valid server cert/key exist under tls_dir."""
    tls_dir.mkdir(parents=True, exist_ok=True)
    ca_key = tls_dir / "ca.key"
    ca_crt = tls_dir / "ca.crt"
    server_key = tls_dir / "server.key"
    server_crt = tls_dir / "server.crt"
    san_file = tls_dir / "san.txt"

    if not (ca_key.is_file() and ca_crt.is_file()):
        _create_root_ca(ca_key, ca_crt)

    dns, ips = discover_san_entries(extra_hosts)
    expected_san = _san_signature(dns, ips)
    if not _server_cert_valid(ca_crt, server_key, server_crt, san_file, expected_san):
        _create_server_cert(ca_key, ca_crt, server_key, server_crt, dns, ips)
        san_file.write_text(expected_san)

    return ca_crt, server_crt, server_key


def build_ssl_context(tls_dir: Path, extra_hosts=()):
    _, server_crt, server_key = ensure_tls_files(tls_dir, extra_hosts=extra_hosts)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(certfile=str(server_crt), keyfile=str(server_key))
    return ctx
