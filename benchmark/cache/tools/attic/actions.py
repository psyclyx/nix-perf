# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT


def wait_until_cache_accepts_uploads() -> None:
    server.wait_for_unit("atticd.service")
    server.wait_for_open_port(8080)
    client.succeed("attic cache info main || attic cache create main --public")


def get_upload_command() -> str:
    return "attic push --ignore-upstream-cache-filter main"


def restart_cache_and_database() -> None:
    server.succeed("systemctl restart postgresql.service atticd.service")


def get_binary_cache_url() -> str:
    return "http://server:8080/main"


def nix_signing_public_key() -> str:
    return str(call_api_from_vm("http://server:8080/_api/v1/cache-config/main")["public_key"])


def configure_cache_retention() -> None:
    client.succeed("attic cache configure main --retention-period 14d")


def delete_unused_cache_packages(used_packages: list[str]) -> None:
    server.succeed("systemctl start delete-unused-packages.service")
