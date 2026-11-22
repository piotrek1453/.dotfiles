#!/usr/bin/env python3

"""
# Description

This script connects to WWW interface of your
qBitTorrent instance, goes through every
torrent in the download list and saves
corresponding .torrent file to root
of the download location.

# Manual

Make sure "requests" Python package is installed.
Should be available in the system if packages were
installed using installation scripts from .dotfiles repo.
In qBitTorrent enable the WWW interface
in Tools->Settings->WWW Interface
set username and password in GUI
and then set QBIT_USER and QBIT_PASS
to reflect the settings
after that run the script.
IMPORTANT: make sure you're running a
recent version of qBitTorrent. Old ones
might fail with "endpoint not available" etc.
"""

import os
import re
import sys
from pathlib import Path

import requests

BASE_URL = os.getenv("QBIT_URL", "http://127.0.0.1:8080").rstrip("/")
USERNAME = os.getenv("QBIT_USER")
PASSWORD = os.getenv("QBIT_PASS")


def main():
    if not USERNAME or not PASSWORD:
        sys.exit("Set QBIT_USER and QBIT_PASS environment variables.")

    session = requests.Session()
    session.headers["Referer"] = BASE_URL + "/"

    # Login
    response = session.post(
        f"{BASE_URL}/api/v2/auth/login",
        data={"username": USERNAME, "password": PASSWORD},
        timeout=15,
    )
    response.raise_for_status()

    if response.status_code == 204:
        print("Login successful (qBittorrent 5.2+).")

    elif response.status_code == 200 and response.text.strip() == "Ok.":
        print("Login successful.")

    else:
        sys.exit(
            f"Login failed: HTTP {response.status_code},"
            f" response: {response.text!r}"
        )

    # Get all torrents
    response = session.get(
        f"{BASE_URL}/api/v2/torrents/info",
        params={"filter": "all"},
        timeout=30,
    )
    response.raise_for_status()

    torrents = response.json()
    print(f"Found {len(torrents)} torrents.\n")

    exported = 0
    skipped = 0
    failed = 0

    for torrent in torrents:
        name = torrent["name"]
        info_hash = torrent["hash"]
        content_path = Path(torrent["content_path"])

        # Determine the actual content root
        if content_path.is_dir():
            target_dir = content_path
        elif content_path.is_file():
            target_dir = content_path.parent
        else:
            print(f"[SKIP] {name}: content path unavailable")
            skipped += 1
            continue

        # Create a safe, unique filename
        safe_name = re.sub(r'[\\/:*?"<>|]', "_", name)
        filename = f"{safe_name}_{info_hash[:8]}.torrent"
        destination = target_dir / filename

        if destination.exists():
            print(f"[SKIP] {name}: torrent file already exists")
            skipped += 1
            continue

        try:
            # Export original .torrent file
            response = session.get(
                f"{BASE_URL}/api/v2/torrents/export",
                params={"hash": info_hash},
                timeout=30,
            )
            response.raise_for_status()

            if not response.content:
                raise RuntimeError("Empty torrent file")

            destination.write_bytes(response.content)

            print(f"[OK]   {name} -> {destination}")
            exported += 1

        except Exception as error:  # noqa: BLE001
            print(f"[FAIL] {name}: {error}")
            failed += 1

    session.post(f"{BASE_URL}/api/v2/auth/logout", timeout=15)

    print("\nSummary:")
    print(f"Exported: {exported}")
    print(f"Skipped:  {skipped}")
    print(f"Failed:   {failed}")


if __name__ == "__main__":
    main()
