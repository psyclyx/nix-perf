# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    _:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
      mirror = builtins.fromJSON (builtins.readFile ./mirror.json);
      # The same expression as the test definition, so the packages and their
      # inputs are the ones in the store of the virtual machines.
      pkgs = import mirror.nixpkgs {
        inherit (selected) system;
        config = { };
        overlays = [ ];
      };
    in
    {
      hydraJobs.graph = (import ./mirror_packages.nix).mkMirrorRoot {
        inherit pkgs;
        inherit (selected) system;
        inherit (mirror) count;
        salt = selected.input;
      };
    };
}
