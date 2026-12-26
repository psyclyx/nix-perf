# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

NSH_CONF = "/etc/nix/nsh.conf"
BUILD_DIRECTORY = "/var/lib/nix-perf-builds"

grey_havens_outputs: dict[str, str] = {}


def builder_names() -> list[str]:
    return [builder.name for builder in running_vms_for_machine_name("builder")]


def set_builder_state(state: str) -> None:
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

    # The plugin reads its settings from nsh.conf. The token comes from the
    # running controller, so the file is written here and not by NixOS.
    token = server.succeed("scontrol token lifespan=infinite").split("=", 1)[1].strip()
    system = server.succeed("nix config show system").strip()
    settings = {
        "job-scheduler": "slurm",
        "slurm-state-dir": "/root/nsh",
        "slurm-jwt-token": token,
        "systems": system,
        "remote-building": "true",
        "node-max-jobs": "0",
        "ssh-user": "root",
    }
    text = "".join(f"{key} = {value}\n" for key, value in settings.items())
    server.succeed(f"mkdir -p /etc/nix /root/nsh && printf %s {shlex.quote(text)} > {NSH_CONF}")


def build_command(name: str, url: str) -> str:
    directory = f"{BUILD_DIRECTORY}/{name}"
    installable = shlex.quote(f"{url}#hydraJobs.graph")
    build = f"nix build --impure --no-link --print-out-paths --store nsh:// --eval-store auto {installable}"
    return f"mkdir -p {directory} && ({build} > {directory}/outputs 2> {directory}/log; echo $? > {directory}/status)"


def queue_all_builds() -> None:
    set_builder_state("DRAIN")
    server.succeed(f"rm -rf {BUILD_DIRECTORY}")
    for name, url in FLAKE_URLS.items():
        # One whole-graph build per flake, as a unit so that it outlives this
        # call. It evaluates the flake and submits one Slurm job now; the job
        # waits for a builder.
        command = shlex.quote(build_command(name, url))
        server.succeed(
            f"systemd-run --quiet --collect --unit=nix-perf-build-{name} --setenv=HOME=/root "
            f"--setenv=PATH=/run/current-system/sw/bin /bin/sh -c {command}"
        )

    def jobs_wait_for_builders() -> bool:
        finished = finished_builds()
        assert not finished, f"a build ended before the release of the builders: {read_build_logs()}"
        states = server.succeed("squeue --noheader --format=%t").split()
        return len(states) == len(REPOSITORY_NAMES) and all(state == "PD" for state in states)

    wait_for_condition(jobs_wait_for_builders)


def read_build_logs() -> str:
    return server.succeed(f"tail -n 30 {BUILD_DIRECTORY}/*/log 2>/dev/null || true")


def build_evaluated_flakes() -> None:
    set_builder_state("RESUME")
    wait_for_condition(lambda: len(finished_builds()) == len(REPOSITORY_NAMES))
    print(read_build_logs())
    grey_havens_outputs.clear()
    for name in REPOSITORY_NAMES:
        status = server.succeed(f"cat {BUILD_DIRECTORY}/{name}/status").strip()
        assert status == "0", f"The whole-graph build of {name} ended with exit status {status}."
        grey_havens_outputs[name] = server.succeed(f"cat {BUILD_DIRECTORY}/{name}/outputs").strip()


def count_successful_builds() -> int:
    return len(grey_havens_outputs)
