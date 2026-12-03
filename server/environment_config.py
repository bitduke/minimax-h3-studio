"""Persistent settings for the local Studio service and its setup entry point."""

import ipaddress
import json
import os
import secrets
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def state_directory():
    return Path(os.environ.get("H3_STATE_DIR") or ROOT / ".studio").expanduser().absolute()


def read_config():
    try:
        value = json.loads((state_directory() / "settings.json").read_text())
    except FileNotFoundError:
        return {}
    if not isinstance(value, dict):
        raise ValueError("Studio settings must be a JSON object")
    return value


def save_config(values):
    directory = state_directory()
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as out:
        temporary = Path(out.name)
        try:
            json.dump(values, out, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
            temporary.replace(directory / "settings.json")
        finally:
            temporary.unlink(missing_ok=True)


def setup_key():
    directory = state_directory()
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / "setup.key"
    try:
        with path.open() as inp:
            return inp.read().strip()
    except FileNotFoundError:
        key = secrets.token_urlsafe(32)
        with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as out:
            temporary = Path(out.name)
            try:
                out.write(key + "\n")
                out.flush()
                try:
                    os.link(temporary, path)
                except FileExistsError:
                    return path.read_text().strip()
            finally:
                temporary.unlink(missing_ok=True)
        return key


def is_loopback(host):
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup-key", action="store_true", required=True)
    parser.parse_args()
    print(setup_key())
