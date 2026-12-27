# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    _:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
      inherit (builtins.fromJSON (builtins.readFile ./module_option_group_counts.json))
        moduleCount
        optionsPerGroup
        optionGroupCountsByRepo
        ;
      groupCount = optionGroupCountsByRepo.${selected.repository_name};
      genGroups =
        lib: mkGroup:
        lib.genAttrs' (builtins.genList (group: group) groupCount) (
          group: lib.nameValuePair "group-${toString group}" (mkGroup group)
        );

      mkModule =
        number:
        { config, lib, ... }:
        let
          inherit (lib) mkOption types;
          nextModule = "module-${toString (if number + 1 == moduleCount then 0 else number + 1)}";
        in
        {
          options."module-${toString number}" = genGroups lib (_: {
            port = mkOption {
              type = types.int;
              default = 0;
            };
            address = mkOption {
              type = types.str;
              default = "";
            };
            packages = mkOption {
              type = types.listOf types.str;
              default = [ ];
            };
            environment = mkOption {
              type = types.attrsOf types.str;
              default = { };
            };
          });
          config = lib.mkMerge [
            {
              "module-${toString number}" = genGroups lib (group: {
                packages = lib.mkIf (config.${nextModule}."group-${toString group}".port > 0) [ selected.input ];
              });
            }
            {
              ${nextModule} = genGroups lib (group: {
                port = 1024 + number + group;
                address = lib.mkForce "${selected.input}:${
                  toString config."module-${toString number}"."group-${toString group}".port
                }";
                packages = lib.mkBefore [ "${selected.input}-${toString number}" ];
                environment = lib.mkDefault { address = "${selected.input}-${toString group}"; };
              });
            }
          ];
        };

      lib = import ./lib;
      inherit (lib.evalModules { modules = builtins.genList mkModule moduleCount; }) config;
    in
    assert builtins.length (builtins.attrNames config.module-0.group-0) == optionsPerGroup;
    {
      hydraJobs.job = derivation {
        name = "option-values";
        inherit (selected) system;
        builder = "/bin/sh";
        values = builtins.hashString "sha256" (builtins.toJSON config);
      };
    };
}
