# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

def wait_until_service_ready() -> None:
    wait_for_connected_workers(1)


def evaluate_flake(repository_name: str, timeout_seconds: float) -> None:
    evaluate_repository(repository_name, timeout_seconds)


def evaluate_all_flake_jobs(repository_name: str, timeout_seconds: float) -> None:
    evaluate_flake(repository_name, timeout_seconds)
