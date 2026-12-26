# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  pkgs,
  lib,
  lib-perf,
  packageCount ? 32,
  ...
}:
let
  inherit (pkgs.stdenv.hostPlatform) system;
  # The same nixpkgs expression as the flake the client serves, so the virtual
  # machines have exactly the inputs of the packages it salts.
  mirrorPkgs = import pkgs.path {
    inherit system;
    config = { };
    overlays = [ ];
  };
  inputs = lib-perf.mirror.inputsOf mirrorPkgs packageCount;
in
{
  name = "Dispatch Mirror Test";
  description = "Build 32 large real packages (the Linux kernel, Firefox, GHC, LLVM, GCC, Rust and more) with a fresh salt, so every one of them compiles for real.";
  steps = ../../mirror_steps.py;
  build = pkgs.linkFarm "mirror-inputs-${toString packageCount}" (
    lib.imap1 (index: inputs: {
      name = "${toString index}-${inputs.name}";
      path = inputs;
    }) inputs
  );
  # Interpolated: the option type turns a bare path into builtins.storePath, which pure evaluation refuses.
  storePaths = [ "${pkgs.path}" ] ++ inputs;
  flake = lib-perf.writeBenchmarkMirrorRepo { inherit pkgs packageCount; };
  machines = {
    server = {
      cpuCores = 4;
      memoryMiB = 16 * 1024;
      diskMiB = 100 * 1024;
    };
    builder = {
      machineCount = 4;
      cpuCores = 12;
      memoryMiB = 24 * 1024;
      diskMiB = 96 * 1024;
    };
  };
  possibleInputs = map (number: "salt-${toString number}") (lib.range 1 5);
  metrics.seconds_total.unit = "s";
  timeoutSeconds = 12 * 3600;
  expectedMeasurementMinutes = 6 * 60;
  sizes = {
    small = {
      machineSets = 1;
      inputsPerMachineSet = 1;
      repetitions = 1;
    };
    full = {
      machineSets = 1;
      inputsPerMachineSet = 1;
      repetitions = 2;
    };
  };
  knownLimits = [
    "The time starts after the evaluation of all flakes. The results say nothing about evaluation speed."
    "The packages compile for real, so the time is mostly their build time. The tools differ in how they spread the packages over the four builders and in the time they add around every build."
    "Each package is built once per measurement with a fresh salt. Its inputs are in the store of every virtual machine before the start, so nothing is downloaded or built twice."
    "The builders have 12 CPU cores and 24 GiB of memory each, enough for Firefox, LLVM and GHC. Nix builds one package per builder at a time for Hydra and Gradient; grey-havens builds the whole graph of a flake as one Slurm job on one builder, with up to 12 packages at a time there."
    "Hydra has no way to pause builders, so its time includes the start of the builder service. Gradient already has its builders connected."
    "All virtual machines run on the same computer. The results don't include the delays of a real network."
  ];
}
