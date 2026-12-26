# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ mkShellDerivation, nix, ... }:
let
  inherit (mkShellDerivation "echo works > $out" { }) drvAttrs;
in
mkShellDerivation
  ''
    export HOME=$PWD
    expression='derivation (builtins.fromJSON (builtins.getEnv "dependencyAttributes"))'
    ${nix}/bin/nix-build --no-out-link --expr "$expression" > dependency
    read -r dependency < dependency
    read -r text < "$dependency"
    echo "$text" > $out
  ''
  {
    dependencyAttributes = builtins.toJSON drvAttrs;
    requiredSystemFeatures = [ "recursive-nix" ];
  }
