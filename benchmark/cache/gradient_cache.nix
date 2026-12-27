# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  pkgs,
  inputs,
  storageConfiguration ? { },
}:
let
  cacheUploadMachine.environment.systemPackages = [
    inputs.gradient.packages.${pkgs.stdenv.hostPlatform.system}.gradient-cli
  ];
in
{
  version = "main ${inputs.gradient.shortRev}";
  actions = ./gradient_binary_cache.py;

  machines = {
    server = {
      imports = [
        (import ../../nix/machines/gradient_ci_server.nix inputs)
        cacheUploadMachine
        storageConfiguration
      ];
      services.gradient = {
        nar = {
          hotCacheBytes = 16 * 1024 * 1024 * 1024;
          maxUploadSize = 4 * 1024 * 1024 * 1024;
        };
        http = {
          cacheRequestsPerSecond = 1000000;
          cacheRequestBurst = 1000000;
        };
      };
    };
    client = cacheUploadMachine;
  };
}
