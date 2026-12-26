# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT


def create_packages_command(package_count: int, password: str) -> str:
    return (
        "mkdir /root/packages && cd /root/packages"
        f" && head --bytes={package_count * 2250} /dev/zero"
        f" | openssl enc -aes-256-ctr -nosalt -pbkdf2 -pass pass:{password}"
        " | base64 --wrap=0 | split --bytes=3000 --numeric-suffixes --suffix-length=6 - package-"
        " && find . -type f | xargs --max-args=1000 nix-store --add > /root/package-paths"
    )


def wait_for_postgres_statistics() -> None:
    # PostgreSQL looks for tables without statistics once a minute. Its queries are slower until then.
    time.sleep(90)
