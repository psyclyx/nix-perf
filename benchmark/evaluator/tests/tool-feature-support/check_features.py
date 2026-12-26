# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

FEATURE_EVALUATION_TIMEOUT_SECONDS = 120


def check_second_evaluation_over_half_time(repository_name: str) -> None:
    seconds = []
    for _ in range(2):
        start = time.monotonic()
        evaluate_flake(repository_name, FEATURE_EVALUATION_TIMEOUT_SECONDS)
        seconds.append(time.monotonic() - start)
    first, second = seconds
    if second >= first / 2:
        raise ToolFailure(f"The first evaluation took {first:.2f} seconds, the second one {second:.2f} seconds.")


def find_feature_error(repository_name: str) -> str | None:
    try:
        if repository_name == "evaluation-cache":
            check_second_evaluation_over_half_time(repository_name)
        evaluate_flake(repository_name, FEATURE_EVALUATION_TIMEOUT_SECONDS)
        check_derivation_matches_nix(repository_name)
    except ToolFailure as error:
        return str(error)
    return None


def prepare(selected_input: str) -> None:
    wait_until_service_ready()
    for name in REPOSITORY_NAMES:
        output = client.succeed(f"cat $(nix build --no-link --print-out-paths {get_job_address(name)})").strip()
        assert output == "works", f"The job of {name} built the text {output}."
        commit_new_input(name, ["input"])


def measure(selected_input: str) -> None:
    for name in REPOSITORY_NAMES:
        save_feature_support(name, find_feature_error(name))


def check(selected_input: str) -> None:
    pass
