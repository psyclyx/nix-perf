# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ mkShellDerivation, ... }:
let
  dependency = mkShellDerivation "echo works > $out" { __impure = true; };
in
mkShellDerivation "read -r text < ${dependency}; echo $text > $out" { __impure = true; }
