# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

import statistics

DELAYS_MS = (20, 80)
ROUND_COUNT = 5
PACKAGES_PER_UPLOAD_COMMAND = 1000
ONE_PACKAGE_UPLOAD_COMMAND_COUNT = 10
PACKAGES_PER_DELAY = PACKAGES_PER_UPLOAD_COMMAND + ONE_PACKAGE_UPLOAD_COMMAND_COUNT
PACKAGE_COUNT = PACKAGES_PER_UPLOAD_COMMAND + ROUND_COUNT * len(DELAYS_MS) * PACKAGES_PER_DELAY


@contextmanager
def upload_delay(milliseconds: int) -> Generator[None]:
    client.succeed(f"tc qdisc add dev eth1 root netem delay {milliseconds}ms limit 1000000")
    ping = client.succeed("ping -q -c 20 -i 0.05 server")
    shortest_ms = float(ping.split(" = ")[1].split("/")[0])
    assert milliseconds <= shortest_ms < milliseconds + 2, f"The network delay is {shortest_ms} ms instead of {milliseconds} ms."
    yield
    dropped_packets = json.loads(client.succeed("tc -statistics -json qdisc show dev eth1 root"))[0]["drops"]
    assert dropped_packets == 0, f"The simulated network lost {dropped_packets} packets."
    client.succeed("tc qdisc delete dev eth1 root")


def time_first_package_uploads(
    upload_command: str, first_package: int, package_count: int, packages_per_command: int
) -> float:
    print_paths = f"sed --quiet {first_package + 1},{first_package + package_count}p /root/package-paths"
    milliseconds = upload_paths_from_command(upload_command, print_paths, packages_per_command)
    return milliseconds / (package_count / packages_per_command)


def prepare(selected_input: str) -> None:
    wait_until_cache_accepts_uploads()
    client.succeed(create_packages_command(PACKAGE_COUNT, selected_input))
    time_first_package_uploads(get_upload_command(), 0, PACKAGES_PER_UPLOAD_COMMAND, PACKAGES_PER_UPLOAD_COMMAND)
    wait_for_postgres_statistics()


def measure(selected_input: str) -> None:
    upload_command = get_upload_command()
    next_package = PACKAGES_PER_UPLOAD_COMMAND
    many_packages_ms: dict[int, list[float]] = {delay: [] for delay in DELAYS_MS}
    one_package_ms: dict[int, list[float]] = {delay: [] for delay in DELAYS_MS}
    for round_number in range(ROUND_COUNT):
        for delay in DELAYS_MS if round_number % 2 == 0 else reversed(DELAYS_MS):
            with upload_delay(delay):
                many_packages_ms[delay].append(
                    time_first_package_uploads(
                        upload_command, next_package, PACKAGES_PER_UPLOAD_COMMAND, PACKAGES_PER_UPLOAD_COMMAND
                    )
                )
                next_package += PACKAGES_PER_UPLOAD_COMMAND
                one_package_ms[delay].append(
                    time_first_package_uploads(upload_command, next_package, ONE_PACKAGE_UPLOAD_COMMAND_COUNT, 1)
                )
                next_package += ONE_PACKAGE_UPLOAD_COMMAND_COUNT

    def count_round_trips(command_ms: dict[int, list[float]]) -> float:
        short_delay, long_delay = DELAYS_MS
        extra_ms = min(command_ms[long_delay]) - min(command_ms[short_delay])
        return extra_ms / (long_delay - short_delay)

    save_metric_value(
        "ms_per_new_package_with_20_ms_network_delay",
        statistics.median(many_packages_ms[20]) / PACKAGES_PER_UPLOAD_COMMAND,
    )
    save_metric_value("round_trips_per_upload_command_with_1000_new_packages", count_round_trips(many_packages_ms))
    save_metric_value("round_trips_per_upload_command_with_one_new_package", count_round_trips(one_package_ms))


def check(selected_input: str) -> None:
    query = shlex.join(["nix", "path-info", "--store", get_binary_cache_url()])
    client.succeed(f"xargs {query} < /root/package-paths > /dev/null")
    samples = client.succeed("shuf --head-count=500 /root/package-paths").split()
    client.succeed(create_download_command(*samples))
