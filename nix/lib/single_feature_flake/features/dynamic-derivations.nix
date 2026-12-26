# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ mkShellDerivation, ... }:
let
  contentAddressed = {
    __contentAddressed = true;
    outputHashMode = "recursive";
    outputHashAlgo = "sha256";
  };
  dependency = mkShellDerivation "echo works > $out" contentAddressed;
  derivationFile = builtins.unsafeDiscardOutputDependency dependency.drvPath;
  createdDerivation =
    mkShellDerivation "read -r text < ${derivationFile}; printf %s \"$text\" > $out"
      (
        contentAddressed
        // {
          name = "created.drv";
          outputHashMode = "text";
        }
      );
in
mkShellDerivation
  "read -r text < ${builtins.outputOf createdDerivation.outPath "out"}; echo $text > $out"
  { }
