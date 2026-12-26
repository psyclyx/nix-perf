# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    _:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
      inherit (builtins.fromJSON (builtins.readFile ./log_size.json)) packageCount linesPerPackage;
      lineCount = toString linesPerPackage;

      mkPackage =
        name: script:
        derivation {
          inherit name;
          inherit (selected) system;
          salt = selected.input;
          builder = "/bin/sh";
          args = [
            "-c"
            script
          ];
        };

      logDestination =
        {
          printed-lines = "";
          discarded-lines = "> /dev/null";
        }
        .${selected.repository_name};

      packages = builtins.genList (
        number:
        mkPackage "lines-${toString number}" ''
          line=1
          while [ $line -le ${lineCount} ]; do
            echo "[$line/${lineCount}] Building CXX object src/module_$((line % 97))/file_$((line * 7919 % 100003)).cpp.o"
            line=$((line + 1))
          done ${logDestination}
          echo > $out
        ''
      ) packageCount;
    in
    {
      hydraJobs.job = mkPackage "all-lines" "echo ${toString packages} > $out";
    };
}
