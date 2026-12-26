# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ mkShellDerivation, ... }:
let
  dependency = mkShellDerivation "echo works > $out" {
    __contentAddressed = true;
    outputHashMode = "git";
    outputHashAlgo = "sha1";
  };
in
mkShellDerivation "read -r text < ${dependency}; echo $text > $out" { }
