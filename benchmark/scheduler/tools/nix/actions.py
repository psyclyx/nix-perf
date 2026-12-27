# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

nix_derivations: list[str] = []
nix_builds: list[dict[str, Any]] = []


def wait_for_ci_and_builder() -> None:
    server.wait_for_unit("nix-daemon.socket")
    for builder in running_vms_for_machine_name("builder"):
        server.wait_until_succeeds(f"nix store info --store 'ssh-ng://root@{builder.name}?ssh-key=/etc/builder-ssh-key'")


def set_builder_builds_enabled(enabled: bool) -> None:
    pass


def queue_all_builds() -> None:
    nix_derivations.clear()
    for url in FLAKE_URLS.values():
        derivations = shlex.quote(
            f'map (job: "${{job.drvPath}}^*") (builtins.attrValues (builtins.getFlake "{url}").hydraJobs)'
        )
        nix_derivations.extend(json.loads(server.succeed(f"nix eval --impure --json --expr {derivations}")))


def build_evaluated_flakes() -> None:
    nix_builds[:] = json.loads(server.succeed(f"nix build --no-link --json {shlex.join(nix_derivations)}"))


def count_successful_builds() -> int:
    return len(nix_builds)


def enable_local_builds_and_wait_for_ci() -> None:
    server.succeed("/run/current-system/specialisation/server-builds-packages/bin/switch-to-configuration test")


def evaluate_and_build_flake(repository_name: str, timeout_seconds: int) -> None:
    server.succeed(f"nix flake prefetch --refresh {FLAKE_URLS[repository_name]}")
    packages = shlex.quote(f'(builtins.getFlake "{FLAKE_URLS[repository_name]}").hydraJobs')
    command = f"nix build --impure --no-link --expr {packages} 2>&1"
    status, output = server.execute(command, timeout=dt.timedelta(seconds=timeout_seconds))
    if status != 0:
        raise ToolFailure(output or f"exit status {status}")


def build_log_command(derivation: str) -> str:
    return f"nix log {derivation}"


def check_package_listed(store_path: str) -> None:
    server.succeed(f"nix-store --check-validity {store_path}")


def verify_delivered_package(store_path: str) -> None:
    server.succeed(f"nix-store --verify-path {store_path}")
