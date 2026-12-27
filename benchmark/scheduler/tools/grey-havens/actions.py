# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

NSH_CONF = "/etc/nix/nsh.conf"
BUILD_DIRECTORY = "/var/lib/nix-perf-builds"

grey_havens_outputs: list[str] = []


def builder_names() -> list[str]:
    return [builder.name for builder in running_vms_for_machine_name("builder")]


def set_builder_builds_enabled(enabled: bool) -> None:
    state = "RESUME" if enabled else "DRAIN"
    server.succeed(f"scontrol update NodeName={','.join(builder_names())} State={state} Reason=benchmark")


def node_states() -> list[str]:
    return server.succeed("sinfo --noheader --Node --format=%t").split()


def finished_builds() -> list[str]:
    return server.succeed(f"ls {BUILD_DIRECTORY}/*/status 2>/dev/null || true").split()


def wait_for_ci_and_builder() -> None:
    server.wait_for_unit("slurmdbd.service")
    server.wait_for_open_port(6819)
    server.wait_for_unit("slurmctld.service")
    server.wait_for_unit("slurmrestd.service")
    server.wait_for_open_port(6820)
    # The plugin reads the state of its jobs from the accounting daemon, which
    # knows them once the controller has registered the cluster.
    server.wait_until_succeeds("sacctmgr --noheader --parsable2 list cluster format=cluster | grep -q .")
    for builder in running_vms_for_machine_name("builder"):
        builder.wait_for_unit("slurmd.service")
        builder.wait_for_unit("nix-daemon.socket")
        server.wait_until_succeeds(f"nix store info --store ssh-ng://{builder.name}")
    wait_for_condition(lambda: node_states() == ["idle"] * len(builder_names()))

    # The running controller creates the token, so NixOS can't write the complete settings.
    token = server.succeed("scontrol token lifespan=infinite").split("=", 1)[1].strip()
    server.succeed(
        "mkdir -p /root/nsh",
        f"cp --dereference /etc/nix/nsh-settings.conf {NSH_CONF}",
        f"echo slurm-jwt-token = {shlex.quote(token)} >> {NSH_CONF}",
    )


def slurm_build_command(url: str) -> str:
    packages = shlex.quote(f'(builtins.getFlake "{url}").hydraJobs')
    return f"nix build --impure --no-link --print-out-paths --log-format raw --store nsh:// --eval-store auto --expr {packages}"


def build_command(name: str, url: str) -> str:
    directory = f"{BUILD_DIRECTORY}/{name}"
    return f"mkdir -p {directory} && ({slurm_build_command(url)} > {directory}/outputs 2> {directory}/log; echo $? > {directory}/status)"


def queue_all_builds() -> None:
    server.succeed(f"rm -rf {BUILD_DIRECTORY}")

    def count_waiting_jobs() -> int:
        finished = finished_builds()
        assert not finished, f"a build ended before the release of the builders: {read_build_logs()}"
        states = server.succeed("squeue --noheader --format=%t").split()
        assert all(state == "PD" for state in states), f"a job started before the release of the builders: {states}"
        return len(states)

    for expected_jobs, (name, url) in enumerate(FLAKE_URLS.items(), start=1):
        command = shlex.quote(build_command(name, url))
        server.succeed(
            f"systemd-run --quiet --collect --unit=nix-perf-build-{name} --setenv=HOME=/root "
            f"--setenv=PATH=/run/current-system/sw/bin /bin/sh -c {command}"
        )
        wait_for_condition(lambda expected=expected_jobs: count_waiting_jobs() == expected)


def read_build_logs() -> str:
    return server.succeed(f"tail -n 30 {BUILD_DIRECTORY}/*/log 2>/dev/null || true")


def build_evaluated_flakes() -> None:
    set_builder_builds_enabled(True)
    wait_for_condition(lambda: len(finished_builds()) == len(REPOSITORY_NAMES))
    print(read_build_logs())
    grey_havens_outputs.clear()
    for name in REPOSITORY_NAMES:
        status = server.succeed(f"cat {BUILD_DIRECTORY}/{name}/status").strip()
        assert status == "0", f"The whole-graph build of {name} ended with exit status {status}."
        grey_havens_outputs.extend(server.succeed(f"cat {BUILD_DIRECTORY}/{name}/outputs").split())


def count_successful_builds() -> int:
    return len(grey_havens_outputs)


def enable_local_builds_and_wait_for_ci() -> None:
    server.succeed("/run/current-system/specialisation/server-builds-packages/bin/switch-to-configuration test")


def evaluate_and_build_flake(repository_name: str, timeout_seconds: int) -> None:
    server.succeed(f"nix flake prefetch --refresh {FLAKE_URLS[repository_name]}")
    command = f"{slurm_build_command(FLAKE_URLS[repository_name])} 2>&1"
    status, output = server.execute(command, timeout=dt.timedelta(seconds=timeout_seconds))
    if status != 0:
        raise ToolFailure(output or f"exit status {status}")


def build_log_command(derivation: str) -> str:
    logs = " || ".join(f"ssh {name} nix log {derivation} 2> /dev/null" for name in builder_names())
    return f"{{ {logs}; }}"


def check_package_listed(store_path: str) -> None:
    server.succeed(f"nix-store --check-validity {store_path}")


def verify_delivered_package(store_path: str) -> None:
    server.succeed(f"nix-store --verify-path {store_path}")
