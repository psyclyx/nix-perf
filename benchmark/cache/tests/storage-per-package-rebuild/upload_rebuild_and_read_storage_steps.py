# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

TOTAL_BYTES = 2**30
REBUILD_COUNT = 3


def binary_cache_package_bytes() -> int:
    bucket = json.loads(storage.succeed("garage json-api GetBucketInfo '{\"globalAlias\": \"packages\"}'"))
    folders = "/nix/store $(ls --directory /var/lib/gradient 2> /dev/null)"
    folder_sizes = server.succeed(f"du --summarize --apparent-size --block-size=1 {folders} | cut --fields=1")
    return int(bucket["bytes"]) + sum(map(int, folder_sizes.split()))


def wait_for_stable_used_bytes() -> int:
    used_bytes = -1
    while used_bytes != (used_bytes := binary_cache_package_bytes()):
        time.sleep(10)
    return used_bytes


def upload_build(number: int) -> int:
    client.succeed(f"xargs {get_upload_command()} < /root/build-{number} > /dev/null")
    return wait_for_stable_used_bytes()


def prepare(selected_input: str) -> None:
    wait_until_cache_accepts_uploads()
    list_packages = "nix-store --query --requisites $(realpath /etc/package-links/*) | sort"
    random_bytes = f"openssl enc -aes-256-ctr -nosalt -pbkdf2 -pass pass:{selected_input} < /dev/zero 2> /dev/null"
    client.succeed(f"{list_packages} | shuf --random-source=<({random_bytes}) > /root/package-order")
    for number in range(REBUILD_COUNT + 1):
        client.succeed(
            f"python3 -I /etc/rewrite-store-paths.py {selected_input}-{number} {TOTAL_BYTES}"
            f" < /root/package-order > /root/build-{number}"
        )


def measure(selected_input: str) -> None:
    package_sizes = client.succeed("xargs nix-store --query --size < /root/build-0")
    package_bytes = sum(map(int, package_sizes.split()))
    empty_bytes = wait_for_stable_used_bytes()
    used_bytes = [upload_build(number) - empty_bytes for number in range(REBUILD_COUNT + 1)]
    print(f"{package_bytes} bytes in every build. Stored bytes after each upload: {used_bytes}")
    save_metric_value("first_upload_stored_percent_of_uncompressed_package_size", used_bytes[0] * 100 / package_bytes)
    save_metric_value(
        "rebuild_extra_stored_percent_of_uncompressed_package_size",
        (used_bytes[-1] - used_bytes[0]) * 100 / REBUILD_COUNT / package_bytes,
    )


def check(selected_input: str) -> None:
    for number in range(REBUILD_COUNT + 1):
        packages = client.succeed(f"cat /root/build-{number}").split()
        client.succeed(create_download_command(*packages))
