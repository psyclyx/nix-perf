# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT


def get_job_address(repository_name: str) -> str:
    return f"{REPOSITORIES_DIRECTORY}/{repository_name}#hydraJobs.job"


def evaluate_flake_as_user(command: str, timeout_seconds: float) -> None:
    results_file = "/tmp/evaluation-results"
    run_client_command_with_timeout(
        f"runuser --login evaluator --command {shlex.quote(command)} > {results_file}", timeout_seconds
    )
    lines = client.succeed(f"grep '\"error\":' {results_file} || true").splitlines()
    results = [json.loads(line) for line in lines if line.startswith("{")]
    if errors := [str(result["error"]) for result in results if result.get("error")]:
        raise ToolFailure("\n".join(errors))


def check_derivation_matches_nix(repository_name: str) -> None:
    expected = client.succeed(f"nix eval --raw --read-only {get_job_address(repository_name)}.drvPath")
    status, _ = client.execute(f"nix-store --check-validity {expected}")
    if status != 0:
        raise ToolFailure(f"The tool didn't write the same .drv file as Nix: {expected}")


def check_all_job_derivations_exist(repository_name: str) -> None:
    list_derivations = "builtins.concatMap (job: [ job.drvPath ]) (builtins.attrValues jobs)"
    flake = f"{REPOSITORIES_DIRECTORY}/{repository_name}#hydraJobs"
    separate_lines = f"jobs: builtins.concatStringsSep \"\\n\" ({list_derivations})"
    client.succeed(
        f"nix eval --raw --read-only {flake} --apply {shlex.quote(separate_lines)} > /tmp/expected-derivations",
    )
    missing = client.succeed("xargs nix-store --check-validity --print-invalid < /tmp/expected-derivations").split()
    assert not missing, f"The tool didn't write {len(missing)} .drv files that Nix expects, for example {missing[0]}."
