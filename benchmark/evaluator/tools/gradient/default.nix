# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ lib, inputs, ... }:
{
  version = "main ${inputs.gradient.shortRev}";
  actions = [
    ../../../../nix/machines/admin_api_client.py
    ./actions.py
  ];

  machines.client =
    { config, repositoryNames, ... }:
    {
      imports = [
        (import ../../../../nix/machines/gradient_ci_worker.nix inputs)
        (import ../../../../nix/machines/gradient_ci_server_benchmark.nix inputs)
      ];

      networking.hosts."127.0.0.1" = [ "server" ];
      nix.settings.max-jobs = lib.mkForce config.virtualisation.cores;

      services.gradient = {
        state.tasks = lib.genAttrs repositoryNames (_: {
          only_evaluate = true;
        });
        # Sizes for 8 cores and 32 GB of memory from the Gradient guide "Tune Evaluation Speed"
        worker = {
          eval = {
            forkWorkers = config.virtualisation.cores;
            maxRss = 2 * 1024 * 1024 * 1024;
            metrics = false;
          };
          build = {
            maxConcurrent = config.virtualisation.cores;
            metrics = true;
          };
          capabilities = {
            eval = true;
            build = true;
          };
        };
      };
    };
}
