# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    _:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
      size = builtins.fromJSON (builtins.readFile ./job_counts.json);
      inherit (size) layerCount dependenciesPerJob variablesPerJob;
      layerBreadth = size.jobCounts.${selected.repository_name} / layerCount;

      mkJob =
        layerBelow: layer: column:
        let
          name = "job-${toString layer}-${toString column}";
          getDependency =
            offset:
            let
              index = column + offset;
            in
            builtins.elemAt layerBelow (if index < layerBreadth then index else index - layerBreadth);
        in
        derivation (
          builtins.listToAttrs (
            builtins.genList (number: {
              name = "variable${toString number}";
              value = builtins.hashString "sha256" "${selected.input}-${name}-${toString number}";
            }) variablesPerJob
          )
          // {
            inherit name;
            inherit (selected) system;
            builder = "/bin/sh";
            args = [
              "-c"
              "echo > $out"
            ];
            dependencies = if layerBelow == [ ] then [ ] else builtins.genList getDependency dependenciesPerJob;
          }
        );

      addLayer =
        layers: layer: [ (builtins.genList (mkJob (builtins.head layers) layer) layerBreadth) ] ++ layers;
      layers = builtins.foldl' addLayer [ [ ] ] (builtins.genList (layer: layer) layerCount);
    in
    {
      hydraJobs = builtins.listToAttrs (
        map (job: {
          inherit (job) name;
          value = job;
        }) (builtins.concatLists layers)
      );
    };
}
