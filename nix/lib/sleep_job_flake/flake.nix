# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    _:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
      settings = builtins.fromJSON (builtins.readFile ./sleep_settings.json);
      coreutils = builtins.appendContext settings.coreutils { ${settings.coreutils}.path = true; };
    in
    {
      hydraJobs = builtins.listToAttrs (
        builtins.genList (number: {
          name = "job-${toString number}";
          value = derivation {
            name = "sleep-package-${toString number}";
            inherit (selected) system;
            salt = selected.input;
            builder = "/bin/sh";
            args = [
              "-c"
              "${coreutils}/bin/sleep ${toString settings.secondsPerPackage} && echo > $out"
            ];
          };
        }) settings.packageCount
      );
    };
}
