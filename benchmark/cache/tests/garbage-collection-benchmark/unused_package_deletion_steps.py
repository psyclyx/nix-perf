# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

GROUP_PACKAGE_COUNT = 100
GROUP_COUNTS = {"unused-many": 100, "unused-few": 1, "used": 500}

uploaded_file_counts: dict[str, int] = {}


def count_cached_files() -> int:
    s3_files = storage.succeed("garage bucket info packages | awk '$1 == \"Objects:\" { print $2 }'")
    server_files = server.succeed(
        "ls /nix/store | wc --lines; if [ -d /var/lib/gradient ]; then find /var/lib/gradient -type f | wc --lines; fi"
    )
    return sum(int(count) for count in (s3_files + server_files).split())


def advance_vm_clocks() -> None:
    for vm in machines_qemu:
        vm.succeed("date --set='+5 days'")


def read_group_top_store_paths(set_name: str) -> list[str]:
    return str(client.succeed(f"cat /root/{set_name}")).split()


def upload_package_set(set_name: str, selected_input: str) -> None:
    files_before = count_cached_files()
    create_packages = ["nix-instantiate", "--eval", "--strict", "--json", "--read-write-mode"]
    create_packages += ["--argstr", "salt", f"{selected_input}-{set_name}"]
    create_packages += ["--arg", "groupCount", str(GROUP_COUNTS[set_name]), "/etc/dependent-random-packages.nix"]
    client.succeed(
        f"{shlex.join(create_packages)} | jq --raw-output '.[]' > /root/{set_name}"
        f" && xargs --max-procs=8 --max-args=25 {get_upload_command()} < /root/{set_name} > /dev/null"
    )
    uploaded_file_counts[set_name] = count_cached_files() - files_before
    package_count = GROUP_COUNTS[set_name] * GROUP_PACKAGE_COUNT
    assert uploaded_file_counts[set_name] >= package_count, (
        f"The upload of {package_count} packages added only {uploaded_file_counts[set_name]} files."
    )


def time_deleting_unused_packages(unused_set: str, used_sets: list[str]) -> float:
    used_packages = [path for name in used_sets for path in read_group_top_store_paths(name)]
    files_after = count_cached_files() - uploaded_file_counts[unused_set]
    sync_and_wait_for_vms_idle(machines_qemu)
    advance_vm_clocks()
    start = time.monotonic()
    delete_unused_cache_packages(used_packages)
    seconds = time.monotonic() - start
    # The object counter of the S3 storage can be a moment late.
    wait_for_condition(lambda: count_cached_files() == files_after, timeout_seconds=30)
    return seconds


def prepare(selected_input: str) -> None:
    wait_until_cache_accepts_uploads()
    configure_cache_retention()
    upload_package_set("unused-many", selected_input)
    advance_vm_clocks()
    upload_package_set("unused-few", selected_input)
    advance_vm_clocks()
    upload_package_set("used", selected_input)
    wait_for_postgres_statistics()


def measure(selected_input: str) -> None:
    seconds_many = time_deleting_unused_packages("unused-many", ["unused-few", "used"])
    seconds_few = time_deleting_unused_packages("unused-few", ["used"])
    extra_packages = (GROUP_COUNTS["unused-many"] - GROUP_COUNTS["unused-few"]) * GROUP_PACKAGE_COUNT
    save_metric_value("ms_per_deleted_package", (seconds_many - seconds_few) * 1000 / extra_packages)
    save_metric_value("gc_delete_100_unused_from_50000_seconds", seconds_few)


def check(selected_input: str) -> None:
    path_info = shlex.join(["nix", "path-info", "--store", get_binary_cache_url()])
    client.succeed(
        f"for path in $(cat /root/unused-many /root/unused-few); do if {path_info} $path 2> /dev/null; then exit 1; fi; done",
        f"{path_info} $(cat /root/used) > /dev/null",
    )
    for store_path in read_group_top_store_paths("used")[::100]:
        client.succeed(create_download_command(store_path))
