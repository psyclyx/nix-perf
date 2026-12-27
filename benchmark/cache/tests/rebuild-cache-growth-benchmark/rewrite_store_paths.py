# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

NIX_HASH_CHARACTERS = b"0123456789abcdfghijklmnpqrsvwxyz"


def replace_nix_store_hashes_for_rebuild(content: bytes, rebuild: str) -> bytes:
    def make_new_path(match: re.Match[bytes]) -> bytes:
        digest = hashlib.sha256(rebuild.encode() + match[1]).digest()
        return b"/nix/store/" + bytes(NIX_HASH_CHARACTERS[byte % 32] for byte in digest) + b"-"

    return re.sub(rb"/nix/store/([%s]{32})-" % NIX_HASH_CHARACTERS, make_new_path, content)


def copy_with_new_hashes(source: Path, target: Path, rebuild: str) -> int:
    if source.is_symlink():
        link = replace_nix_store_hashes_for_rebuild(str(source.readlink()).encode(), rebuild)
        target.symlink_to(link.decode())
        return 0
    if source.is_dir():
        target.mkdir()
        return sum(copy_with_new_hashes(child, target / child.name, rebuild) for child in source.iterdir())
    content = source.read_bytes()
    target.write_bytes(replace_nix_store_hashes_for_rebuild(content, rebuild))
    shutil.copymode(source, target)
    return len(content)


def main() -> None:
    rebuild, total_bytes = sys.argv[1], int(sys.argv[2])
    with tempfile.TemporaryDirectory(dir="/root") as directory:
        copies: list[str] = []
        copied_bytes = 0
        for number, package in enumerate(map(Path, sys.stdin.read().split())):
            if copied_bytes >= total_bytes:
                break
            copy = Path(directory, str(number), f"{package.name[33:]}-build-{rebuild}")
            copy.parent.mkdir()
            copied_bytes += copy_with_new_hashes(package, copy, rebuild)
            copies.append(str(copy))
        assert copied_bytes >= total_bytes, f"The packages have only {copied_bytes} bytes."
        subprocess.run(["nix-store", "--add", *copies], check=True)


main()
