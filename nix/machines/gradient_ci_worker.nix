# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

inputs:
{
  pkgs,
  lib,
  config,
  ...
}:
let
  packages = inputs.gradient.packages.${pkgs.stdenv.hostPlatform.system};
  uuidPart =
    start: length: lib.substring start length (builtins.hashString "sha256" config.networking.hostName);
in
{
  imports = [ inputs.gradient.nixosModules.gradient ];

  nix.package = packages.gradient-nix;
  environment.etc.gradient-worker-peers.text = "*:bml4LXBlcmYgd29ya2VyIHRva2VuLCBvbmx5IGZvciBiZW5jaG1hcmsgbWFjaGlu\n";

  services.gradient.worker = {
    enable = true;
    packages.gradient = packages.gradient;
    serverUrl = "ws://server/proto";
    id = "${uuidPart 0 8}-${uuidPart 8 4}-4${uuidPart 12 3}-8${uuidPart 15 3}-${uuidPart 18 12}";
    peersFile = "/etc/gradient-worker-peers";
  };
}
