# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  pkgs,
  lib,
  inputs,
  ...
}:
let
  inherit (pkgs.stdenv.hostPlatform) system;
  nsh = inputs.nix-scheduler-hook.packages.${system}.nix-scheduler-hook;
  # The Nix fork that the plugin is built against. Every machine runs it, so
  # the server's plugin and the builders' daemons speak the same protocol.
  nix = inputs.nix-scheduler-hook.inputs.determinate.inputs.nix.packages.${system}.nix-cli;
  keys = import "${pkgs.path}/nixos/tests/ssh-keys.nix" pkgs;
  mungeKey = "nix-perf-munge-key-only-for-benchmark-machines-0000";
  jwtKey = "nix-perf-jwt-key-only-for-benchmark-machines-0000";

  # Slurm expects the same slurm.conf on every machine: the controller, the
  # node list and the partition come from the test's builders.
  slurmConfiguration =
    { nodes, ... }:
    let
      builders = lib.filterAttrs (vmName: _: lib.hasPrefix "builder" vmName) nodes;
    in
    {
      services.slurm = {
        clusterName = "benchmark";
        controlMachine = "server";
        nodeName = lib.mapAttrsToList (
          vmName: builder: "${vmName} CPUs=${toString builder.virtualisation.cores} State=UNKNOWN"
        ) builders;
        partitionName = [
          "benchmark Nodes=${lib.concatStringsSep "," (lib.attrNames builders)} Default=YES MaxTime=INFINITE State=UP"
        ];
        # The REST API authenticates with JWT. The scheduler looks at the
        # queue every second, like the Hydra queue runner in this benchmark.
        extraConfig = ''
          AuthAltTypes=auth/jwt
          SchedulerParameters=sched_interval=1,bf_interval=1
        '';
      };
      systemd.tmpfiles.rules = [ "f /etc/munge/munge.key 0400 munge munge - ${mungeKey}" ];
      nix.package = nix;
    };
in
{
  version = "nsh ${inputs.nix-scheduler-hook.shortRev or "dirty"} on Nix ${nix.version}";
  actions = ./actions.py;

  machines = {
    server = {
      imports = [ slurmConfiguration ];

      services.slurm = {
        server.enable = true;
        rest.enable = true;
        enableStools = true;
      };
      systemd.tmpfiles.rules = [ "f /var/spool/slurmctld/jwt_hs256.key 0400 slurm slurm - ${jwtKey}" ];

      environment = {
        systemPackages = [ pkgs.gitMinimal ];
        etc.builder-ssh-key = {
          source = keys.snakeOilEd25519PrivateKey;
          mode = "0400";
        };
      };
      programs.ssh.extraConfig = ''
        Host builder*
          User root
          IdentityFile /etc/builder-ssh-key
          StrictHostKeyChecking no
      '';

      # `nix build --store nsh://` hands the whole graph to the plugin, and
      # nothing may build on the server itself.
      nix.settings = {
        plugin-files = "${nsh}/lib/nsh.so";
        max-jobs = 0;
      };
    };

    builder =
      { config, ... }:
      {
        imports = [ slurmConfiguration ];

        services.slurm.client.enable = true;
        services.openssh.enable = true;
        users.users.root.openssh.authorizedKeys.keys = [ keys.snakeOilEd25519PublicKey ];
        nix.settings.max-jobs = config.virtualisation.cores;
      };
  };
}
