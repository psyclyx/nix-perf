# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

def wait_until_cache_accepts_uploads() -> None:
    storage.wait_for_unit("garage-create-bucket-key.service")


def get_upload_command() -> str:
    upload_url = f"{get_binary_cache_url()}&compression=zstd&secret-key=/etc/package-signing-keys/secret"
    return f"nix copy --to {shlex.quote(upload_url)}"


def restart_cache_and_database() -> None:
    pass


def get_binary_cache_url() -> str:
    return str(client.succeed("cat /etc/binary-cache-url"))


def nix_signing_public_key() -> str:
    return str(server.succeed("cat /etc/package-signing-keys/public"))


def configure_cache_retention() -> None:
    raise ToolFailure("Nix can't delete packages from an S3 cache.")


def delete_unused_cache_packages(used_packages: list[str]) -> None:
    configure_cache_retention()
