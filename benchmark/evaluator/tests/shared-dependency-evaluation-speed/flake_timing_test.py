# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

EVALUATION_TIMEOUT_SECONDS = 1800


def prepare(selected_input: str) -> None:
    wait_until_service_ready()
    for name in REPOSITORY_NAMES:
        evaluate_all_flake_jobs(name, EVALUATION_TIMEOUT_SECONDS)
        commit_new_input(name, ["input"])


def measure(selected_input: str) -> None:
    starts_with_shared = int(selected_input.removeprefix("salt-")) % 2 == 0
    for name in sorted(REPOSITORY_NAMES, reverse=starts_with_shared):
        size = json.loads(client.succeed(f"cat {REPOSITORIES_DIRECTORY}/{name}/graph_size.json"))
        derivations = 2 * size["jobCount"]
        cpu_start = read_vm_cpu_time_ms(client)
        start = time.monotonic()
        evaluate_all_flake_jobs(name, EVALUATION_TIMEOUT_SECONDS)
        milliseconds = (time.monotonic() - start) * 1000
        cpu_milliseconds = read_vm_cpu_time_ms(client) - cpu_start
        metric = name.replace("-", "_")
        save_metric_value(f"ms_per_derivation_{metric}", milliseconds / derivations)
        save_metric_value(f"cpu_ms_per_derivation_{metric}", cpu_milliseconds / derivations)


def check(selected_input: str) -> None:
    for name in REPOSITORY_NAMES:
        check_all_job_derivations_exist(name)
