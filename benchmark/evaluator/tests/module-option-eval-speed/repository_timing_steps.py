# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

import statistics

EVALUATION_TIMEOUT_SECONDS = 1800
ROUND_COUNT = 5


def prepare(selected_input: str) -> None:
    wait_until_service_ready()
    for name in REPOSITORY_NAMES:
        evaluate_flake(name, EVALUATION_TIMEOUT_SECONDS)


def measure(selected_input: str) -> None:
    counts = json.loads(
        client.succeed(f"cat {REPOSITORIES_DIRECTORY}/{REPOSITORY_NAMES[0]}/module_option_group_counts.json")
    )
    options = {
        name: counts["moduleCount"] * counts["optionsPerGroup"] * groups
        for name, groups in counts["optionGroupCountsByRepo"].items()
    }
    elapsed: dict[str, list[float]] = {name: [] for name in REPOSITORY_NAMES}
    cpu: dict[str, list[float]] = {name: [] for name in REPOSITORY_NAMES}
    for round_number in range(ROUND_COUNT):
        for name in REPOSITORY_NAMES if round_number % 2 == 0 else reversed(REPOSITORY_NAMES):
            commit_new_input(name, ["input"])
            sync_and_wait_for_vms_idle(machines_qemu)
            cpu_start = read_vm_cpu_time_ms(client)
            start = time.monotonic()
            evaluate_flake(name, EVALUATION_TIMEOUT_SECONDS)
            elapsed[name].append((time.monotonic() - start) * 1e6)
            cpu[name].append((read_vm_cpu_time_ms(client) - cpu_start) * 1e3)
            check_derivation_matches_nix(name)

    additional_options = options["many-options"] - options["few-options"]
    for metric, values in {"elapsed_us_per_option": elapsed, "cpu_us_per_option_all_cores": cpu}.items():
        print(f"{metric}, before the division by the options: {values}")
        difference = statistics.median(values["many-options"]) - statistics.median(values["few-options"])
        save_metric_value(metric, difference / additional_options)


def check(selected_input: str) -> None:
    pass
