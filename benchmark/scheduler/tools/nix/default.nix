# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ pkgs, lib, ... }:
let
  emptyCache = import ../../empty_cache.nix { inherit pkgs; };
  buildMachines = import ../../build_machines.nix { inherit pkgs lib; };
in
{
  inherit (pkgs.nix) version;
  actions = ./actions.py;

  machines = {
    client = emptyCache.clientConfiguration;

    server = {
      imports = [
        emptyCache.serverConfiguration
        buildMachines.noServerBuilds
        buildMachines.sshBuilds
      ];

      environment.systemPackages = [ pkgs.gitMinimal ];
      nix.settings.substituters = lib.mkForce [ emptyCache.url ];
    };

    builder = buildMachines.sshBuilder;
  };
}
