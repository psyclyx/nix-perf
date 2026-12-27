# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    { self }:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
    in
    {
      hydraJobs.job = derivation {
        name = "job-with-source";
        inherit (selected) system;
        salt = selected.input;
        source = "${self}";
        builder = "/bin/sh";
        args = [
          "-c"
          "echo > $out"
        ];
      };
    };
}
