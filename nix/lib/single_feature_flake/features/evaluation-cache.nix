# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ mkShellDerivation, ... }:
let
  numbers = builtins.genList (number: number) 5000;
  sumOfNumbers = seed: builtins.foldl' (sum: number: sum + number - seed) 0 numbers;
  slowNumber = builtins.foldl' (sum: seed: sum + sumOfNumbers seed) 0 numbers;
in
mkShellDerivation "echo ${if slowNumber == 0 then "works" else "wrong"} > $out" { }
