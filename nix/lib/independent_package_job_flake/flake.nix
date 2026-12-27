# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    _:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
      jobCounts = builtins.fromJSON (builtins.readFile ./repository_job_counts.json);

      mkPackage =
        name: salt:
        derivation {
          inherit name salt;
          inherit (selected) system;
          builder = "/bin/sh";
          args = [
            "-c"
            "echo > $out"
          ];
        };
    in
    {
      hydraJobs = {
        changed = mkPackage "changed-package" "${selected.input}-${selected.shared_input}";
      }
      // builtins.listToAttrs (
        builtins.genList (number: {
          name = "job-${toString number}";
          value = mkPackage "unchanged-package-${toString number}" selected.input;
        }) jobCounts.${selected.repository_name}
      );
    };
}
