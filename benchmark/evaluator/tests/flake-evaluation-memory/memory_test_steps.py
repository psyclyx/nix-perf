# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

EVALUATION_TIMEOUT_SECONDS = 1800
PEAK_MEMORY_FILE = "/run/peak-memory-kib"
RECORD_PEAK_MEMORY = f"""
peak=0
while sleep 0.05; do
  while read -r name value _; do
    case $name in
      AnonPages:) process_memory=$value ;;
      Shmem:) shared_memory=$value ;;
    esac
  done < /proc/meminfo
  if [ $((process_memory + shared_memory)) -gt $peak ]; then
    peak=$((process_memory + shared_memory))
    echo $peak > {PEAK_MEMORY_FILE}
  fi
done
"""


def measure_flake_memory(repository_name: str) -> int:
    restart_vm_on_same_cpu_threads(client)
    wait_until_service_ready()
    sync_and_wait_for_vms_idle([client])
    client.succeed(
        "systemd-run --quiet --collect --unit=record-peak-memory --setenv=PATH=/run/current-system/sw/bin"
        f" /bin/sh -c {shlex.quote(RECORD_PEAK_MEMORY)}",
    )
    client.wait_until_succeeds(f"test -s {PEAK_MEMORY_FILE}", timeout=60)
    memory_before_kib = int(client.succeed(f"cat {PEAK_MEMORY_FILE}"))
    evaluate_all_flake_jobs(repository_name, EVALUATION_TIMEOUT_SECONDS)
    client.succeed("systemctl stop record-peak-memory.service")
    assert client.execute("journalctl --dmesg --quiet --grep 'Out of memory'")[0] != 0, (
        "Linux stopped a process because the machine had no free memory."
    )
    return int(client.succeed(f"cat {PEAK_MEMORY_FILE}")) - memory_before_kib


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
