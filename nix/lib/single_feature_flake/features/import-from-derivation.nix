# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ mkShellDerivation, ... }:
let
  value = import (mkShellDerivation "echo '\"works\"' > $out" { name = "imported.nix"; });
in
mkShellDerivation "echo ${value} > $out" { }
