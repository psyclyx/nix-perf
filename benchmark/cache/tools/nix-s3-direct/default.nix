# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ pkgs, lib, ... }:
let
  storage = import ../../cache_storage.nix { inherit pkgs lib; };
  cacheUploadMachine.imports = [
    storage.s3CacheAccess
    ../../test_signing_key.nix
  ];
in
{
  inherit (pkgs.nix) version;
  actions = ./actions.py;

  machines = {
    server = cacheUploadMachine;
    client = cacheUploadMachine;
  };
}
