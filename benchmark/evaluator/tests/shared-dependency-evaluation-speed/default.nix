# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  pkgs,
  lib,
  lib-perf,
  jobCount ? 20000,
  sharedLayerCount ? 20,
  additionsPerDerivation ? 3000,
  ...
}:
{
  name = "Shared Dependency Evaluation Speed Test";
  description = "Evaluate ${toString jobCount} jobs that share ${toString jobCount} dependencies, and ${toString jobCount} jobs that each have one dependency of their own. Parallel workers often evaluate shared dependencies again.";
  steps = [
    ../../evaluator_test_steps.py
    ./flake_timing_test.py
  ];
  flake = lib-perf.writeManyJobFlakeRepo {
    inherit
      pkgs
      jobCount
      sharedLayerCount
      additionsPerDerivation
      ;
  };
  repositoryNames = [
    "separate-dependencies"
    "shared-dependencies"
  ];
  machines.client = import ../../evaluator_machine.nix;
  possibleInputs = map (number: "salt-${toString number}") (lib.range 1 20);
  metrics =
    lib.mapAttrs
      (_: relevanceDescription: {
        inherit relevanceDescription;
        unit = "ms/derivation";
      })
      {
        ms_per_derivation_separate_dependencies = "Shows the speed for packages without anything in common. Compare it with the result for shared dependencies to see repeated work.";
        ms_per_derivation_shared_dependencies = "The packages of real repositories share most of their dependencies. Tools with several workers often evaluate the same dependency once per worker, which takes longer.";
        cpu_ms_per_derivation_separate_dependencies = "Shows the CPU time without repeated work. It is the reference for the CPU time with shared dependencies.";
        cpu_ms_per_derivation_shared_dependencies = "A value far above the CPU time with separate dependencies means that the tool evaluates dependencies several times. This work takes CPU cores from other jobs.";
      };
  timeoutSeconds = 7200;
  expectedMeasurementMinutes = 10;
  knownLimits = [
    "Both flakes have the same number of jobs and .drv files and each job has one direct dependency. The shared dependencies form ${toString sharedLayerCount} layers and also depend on each other, which adds ${
      toString (jobCount - jobCount / sharedLayerCount)
    } links. The difference between both results therefore includes some work that isn't repeated. Nix shows how much."
    "Nix evaluates all jobs in one process and never repeats work, so its CPU time is the reference. The other tools use one worker for each CPU core."
    "The CPU time covers the whole machine: the tool, the Nix daemon and, for Gradient, its server and database."
    "Every derivation adds up ${toString additionsPerDerivation} numbers, which stands for the evaluation work of a package. Real packages can need more or less."
    "The test uses no nixpkgs code. Workers of most tools use little memory. iets workers can reach their default limit of 4 GiB, and iets then restarts them. The machine has enough memory for all workers at that limit."
    "The time includes the start of the tool and the copy of the flake into the Nix store."
  ];
}
