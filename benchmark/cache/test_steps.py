# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT


def get_downloaded_package_store_path(selected_input: str) -> str:
    return str(server.succeed(f"realpath /etc/package-links/{selected_input}")).strip()


def prepare(selected_input: str) -> None:
    wait_until_cache_accepts_uploads()
    server.succeed(f"{get_upload_command()} {get_downloaded_package_store_path(selected_input)}")
    restart_cache_and_clear_file_caches()


def measure(selected_input: str) -> None:
    download = create_download_command(get_downloaded_package_store_path(selected_input))
    received_before = read_client_received_bytes()
    with save_elapsed_seconds("seconds"):
        client.succeed(download)
    save_metric_value("client_received_megabytes", (read_client_received_bytes() - received_before) / 1e6)


def check(selected_input: str) -> None:
    store_path = get_downloaded_package_store_path(selected_input)
    list_packages = f"nix path-info --recursive {store_path}"
    expected = set(server.succeed(list_packages).split())
    downloaded = set(client.succeed(f"{list_packages} --store {EMPTY_STORE_DIR}").split())
    assert downloaded == expected, f"The client misses the packages {expected - downloaded}."
    client.succeed(f"nix store verify --recursive --no-trust --store {EMPTY_STORE_DIR} {store_path}")
