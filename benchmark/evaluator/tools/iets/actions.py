# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

def wait_until_service_ready() -> None:
    pass


def evaluate_flake(repository_name: str, timeout_seconds: float) -> None:
    # `iets eval-jobs` doesn't use the evaluation cache of iets.
    command = f"iets build --no-build {get_job_address(repository_name)}"
    evaluate_flake_as_user(f"IETS_NIX_FALLBACK=never IETS_WORKERS=$(nproc) {command}", timeout_seconds)


def evaluate_all_flake_jobs(repository_name: str, timeout_seconds: float) -> None:
    command = f"iets eval-jobs --workers $(nproc) --flake {REPOSITORIES_DIRECTORY}/{repository_name}#hydraJobs"
    evaluate_flake_as_user(f"IETS_NIX_FALLBACK=never {command}", timeout_seconds)
