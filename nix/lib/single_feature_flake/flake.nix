# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    _:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
      nixPackage = builtins.fromJSON (builtins.readFile ./nix_package.json);
    in
    {
      hydraJobs.job = import (./features + "/${selected.repository_name}.nix") {
        nix = builtins.appendContext nixPackage { ${nixPackage}.path = true; };
        mkShellDerivation =
          script: attributes:
          derivation (
            {
              name = "single-feature";
              inherit (selected) system;
              salt = selected.input;
              builder = "/bin/sh";
              args = [
                "-c"
                script
              ];
            }
            // attributes
          );
      };
    };
}
