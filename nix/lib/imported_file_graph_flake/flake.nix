# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    _:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
      size = builtins.fromJSON (builtins.readFile ./graph_size.json);

      mkShellDerivation =
        salt: name: script:
        derivation {
          inherit name salt;
          inherit (selected) system;
          builder = "/bin/sh";
          args = [
            "-c"
            script
          ];
        };

      importLayer =
        previousValues: layer:
        let
          importNode =
            index: previousValue:
            import (
              mkShellDerivation
                (if layer <= size.sharedBottomLayerCount then selected.shared_input else selected.input)
                "node-${toString layer}-${toString (index + 1)}.nix"
                "echo $((${toString previousValue} + 1)) > $out"
            );
          values = builtins.genList (
            index: importNode index (builtins.elemAt previousValues index)
          ) size.breadth;
        in
        builtins.deepSeq values values;

      lastValues = builtins.foldl' importLayer (builtins.genList (_: 0) size.breadth) (
        builtins.genList (number: number + 1) size.depth
      );
      importCount = builtins.foldl' builtins.add 0 lastValues;
    in
    {
      hydraJobs.job =
        mkShellDerivation selected.input "imported-${toString importCount}-files"
          "echo > $out";
    };
}
