# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

FOLDER_COUNT = 200
FILES_PER_FOLDER = 250
BYTES_PER_FILE = 4096
EVALUATION_TIMEOUT_SECONDS = 1800


def write_and_commit_random_files(password: str) -> None:
    client.succeed(
        f"for folder in $(seq {FOLDER_COUNT}); do"
        f" mkdir --parents {REPOSITORIES_DIRECTORY}/many-files/files/$folder"
        f" && head --bytes={FILES_PER_FOLDER * BYTES_PER_FILE * 3 // 4} /dev/zero"
        f" | openssl enc -aes-256-ctr -nosalt -pbkdf2 -pass pass:{password}-$folder"
        f" | base64 --wrap=0 | split --bytes={BYTES_PER_FILE} --suffix-length=3"
        f" - {REPOSITORIES_DIRECTORY}/many-files/files/$folder/file- || exit 1; done",
        f"git -C {REPOSITORIES_DIRECTORY}/many-files add --all",
    )
    commit_new_input("many-files", ["input"])
    client.succeed(
        f"git -C {REPOSITORIES_DIRECTORY}/many-files gc --quiet",
        f"chown -R git:git {REPOSITORIES_DIRECTORY}/many-files",
    )


def commit_file_change() -> None:
    client.succeed(f"echo changed > {REPOSITORIES_DIRECTORY}/many-files/files/1/file-aaa")
    commit_new_input("many-files", [])


def evaluate_repository_and_check_nix(repository_name: str) -> float:
    sync_and_wait_for_vms_idle(machines_qemu)
    start = time.monotonic()
    evaluate_flake(repository_name, EVALUATION_TIMEOUT_SECONDS)
    seconds = time.monotonic() - start
    check_derivation_matches_nix(repository_name)
    return seconds


def prepare(selected_input: str) -> None:
    wait_until_service_ready()
    for name in REPOSITORY_NAMES:
        evaluate_flake(name, EVALUATION_TIMEOUT_SECONDS)
    commit_new_input("few-files", ["input"])
    write_and_commit_random_files(selected_input)


def measure(selected_input: str) -> None:
    file_count = FOLDER_COUNT * FILES_PER_FOLDER
    few_files_seconds = evaluate_repository_and_check_nix("few-files")
    seconds = evaluate_repository_and_check_nix("many-files")
    save_metric_value("first_eval_us_per_file", (seconds - few_files_seconds) * 1e6 / file_count)
    commit_file_change()
    seconds = evaluate_repository_and_check_nix("many-files")
    save_metric_value("eval_us_per_file_after_one_file_commit", (seconds - few_files_seconds) * 1e6 / file_count)


def check(selected_input: str) -> None:
    pass
