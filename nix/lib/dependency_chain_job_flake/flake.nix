# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    _:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
      counts = builtins.fromJSON (builtins.readFile ./dependency_build_counts.json);

      mkPackage =
        name: salt: script:
        derivation {
          inherit name salt;
          inherit (selected) system;
          builder = "/bin/sh";
          args = [
            "-c"
            script
          ];
        };

      makeDependencyGroup =
        number:
        let
          mkDependency = name: mkPackage "dependency-${name}-${toString number}" selected.shared_input;
          independentPackages = builtins.genList (
            index: mkDependency "independent-${toString index}" "echo > $out"
          ) (counts.packagesPerDependencyGroup - 1);
        in
        mkDependency "group" "echo ${toString independentPackages} > $out";

      dependencyGroups = builtins.genList makeDependencyGroup (
        builtins.foldl' (a: b: if a > b then a else b) 0 counts.dependencyGroupCountsPerChain
      );

      builds =
        builtins.foldl'
          (
            builds: chain:
            let
              dependencies = builtins.genList (builtins.elemAt dependencyGroups) (
                builtins.elemAt counts.dependencyGroupCountsPerChain chain
              );
              number = builtins.length builds;
            in
            builds
            ++ [
              (mkPackage "build-${toString number}" selected.input ''
                : ${
                  toString (
                    dependencies ++ (if builds == [ ] then [ ] else [ (builtins.elemAt builds (number - 1)) ])
                  )
                }
                read -r uptime _ < /proc/uptime
                echo "$uptime" > $out
              '')
            ]
          )
          [ ]
          (
            builtins.concatMap (chain: builtins.genList (_: chain) counts.buildsPerChain) (
              builtins.genList (index: index) (builtins.length counts.dependencyGroupCountsPerChain)
            )
          );
    in
    {
      hydraJobs.job = mkPackage "start-times" selected.input ''
        for build in ${toString builds}; do
          read -r uptime < "$build"
          echo "$uptime"
        done > $out
      '';
    };
}
