# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ mkShellDerivation, ... }:
let
  isExpectedHash =
    builtins.hashString "blake3" ""
    == "af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262";
in
mkShellDerivation "echo ${if isExpectedHash then "works" else "wrong"} > $out" { }
