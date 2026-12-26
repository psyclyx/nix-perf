# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ mkShellDerivation, ... }:
let
  text = "work" |> (word: "${word}s");
in
mkShellDerivation "echo ${text} > $out" { }
