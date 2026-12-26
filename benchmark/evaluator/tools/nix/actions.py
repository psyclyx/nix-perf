# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

def wait_until_service_ready() -> None:
    pass


def evaluate_flake(repository_name: str, timeout_seconds: float) -> None:
    evaluate_flake_as_user(f"nix path-info --derivation {get_job_address(repository_name)}", timeout_seconds)


def evaluate_all_flake_jobs(repository_name: str, timeout_seconds: float) -> None:
    get_paths = shlex.quote("builtins.mapAttrs (_: job: job.drvPath)")
    flake = f"{REPOSITORIES_DIRECTORY}/{repository_name}#hydraJobs"
    evaluate_flake_as_user(f"nix eval --json {flake} --apply {get_paths}", timeout_seconds)
