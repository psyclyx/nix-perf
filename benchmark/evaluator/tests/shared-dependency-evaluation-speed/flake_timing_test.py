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
    list_derivations = "builtins.concatMap (job: [ job.drvPath ]) (builtins.attrValues jobs)"
    for name in REPOSITORY_NAMES:
        flake = f"{REPOSITORIES_DIRECTORY}/{name}#hydraJobs"
        separate_lines = f"jobs: builtins.concatStringsSep \"\\n\" ({list_derivations})"
        client.succeed(
            f"nix eval --raw --read-only {flake} --apply {shlex.quote(separate_lines)} > /tmp/expected-derivations",
        )
        missing = client.succeed("xargs nix-store --check-validity --print-invalid < /tmp/expected-derivations").split()
        assert not missing, f"The tool didn't write {len(missing)} .drv files that Nix expects, for example {missing[0]}."

