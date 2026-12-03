"""Resumable, checksum-verified downloads, with optional aria2 connections."""

import fcntl
import hashlib
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit


def download_token(url):
    target = urlsplit(url)
    endpoint = urlsplit(os.environ.get("HF_ENDPOINT") or "https://huggingface.co")
    if target.hostname in {endpoint.hostname, "huggingface.co"}:
        token = os.environ.get("HF_TOKEN")
        if token and target.scheme != "https":
            raise ValueError("HF_TOKEN requires an HTTPS download endpoint")
        return token
    return None


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None and (
            urlsplit(req.full_url).netloc != urlsplit(newurl).netloc
            or urlsplit(newurl).scheme != "https"
        ):
            redirected.remove_header("Authorization")
        return redirected


class MetadataRedirect(SafeRedirect):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if headers.get("X-Linked-Size"):
            return None
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None:
            redirected.method = "HEAD"
        return redirected


def remote_size(url):
    headers = {"User-Agent": "minimax-h3-studio"}
    if token := download_token(url):
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, method="HEAD", headers=headers)
    try:
        with urllib.request.build_opener(MetadataRedirect()).open(request, timeout=5) as response:
            return int(response.headers.get("X-Linked-Size") or response.headers.get("Content-Length") or 0) or None
    except urllib.error.HTTPError as exc:
        with exc:
            if 300 <= exc.code < 400 and exc.headers.get("X-Linked-Size"):
                return int(exc.headers["X-Linked-Size"])


def fetch_file(urls, dest, checksum=None, connections=1, *, on_progress=None, check=None, install=None, verify_existing=False):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.with_name(dest.name + ".lock").open("ab") as lock:
        if check:
            while True:
                check()
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    time.sleep(0.25)
        else:
            fcntl.flock(lock, fcntl.LOCK_EX)
        if dest.is_file() and dest.stat().st_size > 0:
            if verify_existing:
                verify_checksum(dest, checksum)
        else:
            for index, url in enumerate(urls):
                try:
                    download(url, dest, checksum, connections, on_progress=on_progress, check=check)
                    break
                except urllib.error.HTTPError as exc:
                    if exc.code != 404 or index == len(urls) - 1:
                        raise
                    print(f"    not on {urlsplit(url).hostname}; trying {urlsplit(urls[index + 1]).hostname}")
        if install:
            install()


class ChecksumMismatch(OSError):
    pass


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024


def verify_checksum(path, expected_sha256):
    if not expected_sha256:
        return
    digest = hashlib.sha256()
    with path.open("rb") as inp:
        while chunk := inp.read(8 << 20):
            digest.update(chunk)
    if digest.hexdigest() != expected_sha256:
        raise ChecksumMismatch(f"SHA256 mismatch for {path.name}")
    print(f"    {path.name}: SHA256 verified", flush=True)


def download(url, dest, expected_sha256=None, connections=1, *, on_progress=None, check=None):
    token = download_token(url)
    part = dest.with_name(dest.name + ".part")
    if connections > 1:
        aria2 = shutil.which("aria2c")
        if not aria2:
            raise RuntimeError(
                "--connections > 1 requires aria2c; use --connections 1 for urllib"
            )
        if token:
            raise RuntimeError(
                "use --connections 1 with HF_TOKEN to keep tokens out of process arguments"
            )
        subprocess.run(
            [
                aria2,
                "--continue=true",
                "--auto-file-renaming=false",
                "--allow-overwrite=true",
                "--file-allocation=none",
                f"--max-connection-per-server={connections}",
                f"--split={connections}",
                "--min-split-size=8M",
                "--console-log-level=warn",
                "--summary-interval=20",
                "--max-tries=5",
                "--retry-wait=3",
                f"--dir={dest.parent}",
                f"--out={part.name}",
                url,
            ],
            check=True,
        )
        finish_download(part, dest, expected_sha256)
        return
    if part.with_name(part.name + ".aria2").exists():
        raise IOError(
            f"{part.name} has segmented resume data; rerun with --connections 8"
        )
    have = part.stat().st_size if part.exists() else 0
    headers = {"User-Agent": "minimax-h3-studio"}
    if have:
        headers["Range"] = f"bytes={have}-"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = urllib.request.build_opener(SafeRedirect()).open(
            urllib.request.Request(url, headers=headers), timeout=60
        )
    except urllib.error.HTTPError as exc:
        # A transfer interrupted after writing the last byte may only need verification.
        if have and exc.code == 416 and exc.headers.get("Content-Range") == f"bytes */{have}":
            exc.close()
            finish_download(part, dest, expected_sha256)
            return
        if have and exc.code == 416:
            exc.close()
            part.unlink()
            return download(url, dest, expected_sha256, connections, on_progress=on_progress, check=check)
        raise
    with response as resp:
        if resp.status == 206:
            content_range = resp.headers.get("Content-Range", "")
            if not content_range.startswith(f"bytes {have}-"):
                raise IOError(f"invalid resume range for {dest.name}")
            total = int(content_range.rsplit("/", 1)[1])
        else:
            have = 0
            total = int(resp.headers.get("Content-Length") or 0)
        if check:
            check()
        mode = "ab" if have else "wb"
        done, last = have, 0.0
        if on_progress:
            on_progress(done, total)
        read_chunk = resp.read1 if check else resp.read
        with open(part, mode) as out:
            while chunk := read_chunk((1 if check else 8) << 20):
                out.write(chunk)
                done += len(chunk)
                if check:
                    check()
                now = time.monotonic()
                if now - last > 2 or done == total:
                    last = now
                    pct = f"{done / total:6.1%}" if total else ""
                    print(
                        f"\r    {dest.name}: {pct} {human(done)} / {human(total)}",
                        end="",
                        flush=True,
                    )
                    if on_progress:
                        on_progress(done, total)
    print()
    if total and done != total:
        raise IOError(f"incomplete download: {done} of {total} bytes; rerun to resume")
    finish_download(part, dest, expected_sha256)


def finish_download(part, dest, expected_sha256):
    try:
        verify_checksum(part, expected_sha256)
    except ChecksumMismatch:
        part.unlink()
        raise
    part.rename(dest)
