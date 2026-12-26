# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

FLAKE_BUILD_TIMEOUT_SECONDS = 180


def find_feature_error(repository_name: str) -> str | None:
    try:
        evaluate_and_build_flake(repository_name, FLAKE_BUILD_TIMEOUT_SECONDS)
    except ToolFailure as error:
        return str(error)
    return None


def prepare(selected_input: str) -> None:
    server.wait_until_succeeds("curl --fail --silent https://client/nix-cache-info", timeout=60)
    wait_for_ci_and_builder()


def measure(selected_input: str) -> None:
    errors_without_server_builds = {name: find_feature_error(name) for name in REPOSITORY_NAMES}
    enable_local_builds_and_wait_for_ci()
    for name, first_error in errors_without_server_builds.items():
        if first_error is None:
            save_feature_support(name, None)
            continue
        commit_new_input(name, ["input"])
        error = find_feature_error(name)
        reason = f"This works only if the server builds packages itself. Otherwise the error is:\n{first_error}"
        save_feature_support(name, error, reason if error is None else None)


def check(selected_input: str) -> None:
    pass
