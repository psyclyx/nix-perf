# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

EVALUATION_TIMEOUT_SECONDS = 1800


def measure_flake_memory(repository_name: str) -> int:
    restart_vm_on_same_cpu_threads(client)
    wait_until_service_ready()
    sync_and_wait_for_vms_idle([client])
    memory_before_kib = start_memory_log_and_return_initial_use(client)
    evaluate_all_flake_jobs(repository_name, EVALUATION_TIMEOUT_SECONDS)
    return max(stop_memory_recording(client)) - memory_before_kib


def prepare(selected_input: str) -> None:
    wait_until_service_ready()


def measure(selected_input: str) -> None:
    job_counts = json.loads(client.succeed(f"cat {REPOSITORIES_DIRECTORY}/few-jobs/job_counts.json"))["jobCounts"]
    few_jobs_kib = measure_flake_memory("few-jobs")
    many_jobs_kib = measure_flake_memory("many-jobs")
    save_metric_value("peak_eval_memory_increase_mib", many_jobs_kib / 1024)
    save_metric_value(
        "max_mem_increase_kib_per_extra_derivation",
        (many_jobs_kib - few_jobs_kib) / (job_counts["many-jobs"] - job_counts["few-jobs"]),
    )


def check(selected_input: str) -> None:
    for name in REPOSITORY_NAMES:
        check_all_job_derivations_exist(name)
