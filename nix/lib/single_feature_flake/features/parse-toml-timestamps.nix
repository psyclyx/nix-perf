# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ mkShellDerivation, ... }:
let
  parsed = builtins.fromTOML "day = 1979-05-27";
in
mkShellDerivation "echo ${if parsed.day.value == "1979-05-27" then "works" else "wrong"} > $out" { }
