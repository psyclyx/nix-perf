# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  pkgs,
  lib,
  lib-perf,
  ...
}:
let
  jobCountsByRepo = {
    many-jobs = 5000;
    few-jobs = 500;
  };
in
{
  name = "Unchanged Package Check Speed Test";
  description = "A commit changes 1 package in a flake with 5,000 other packages that are already built. The result is the additional time per unchanged package compared to the same commit with 500 packages.";
  steps = ./build_all_and_measure_package_change_steps.py;
  flake = lib-perf.writeJobCountFlakeRepo { inherit pkgs jobCountsByRepo; };
  repositoryNames = lib.attrNames jobCountsByRepo;
  machines = {
    server = {
      cpuCores = 4;
      memoryMiB = 16 * 1024;
      diskMiB = 32 * 1024;
    };
    builder = {
      cpuCores = 2;
      memoryMiB = 4 * 1024;
      diskMiB = 32 * 1024;
    };
  };
  possibleInputs = map (number: "salt-${toString number}") (lib.range 1 20);
  metrics.milliseconds_per_unchanged_job = {
    unit = "ms/package";
    relevanceDescription = "Most commits change only a few packages, but the CI system checks all of them. In a large repository, every commit waits for these checks.";
  };
  timeoutSeconds = 2 * 3600;
  expectedMeasurementMinutes = 25;
  knownLimits = [
    "The result includes the evaluation of every package and the check that it is already built. The `nix` result shows how long both steps take without a CI system."
    "Fetching the commit and building the changed package take the same time in both flakes. The comparison excludes them from the result."
    "Every measurement uses 5 commits per flake and takes the median. The packages don't depend on each other."
    "The benchmark asks Hydra and Gradient again and again whether the commit is finished. The pause between two requests is 0.1 seconds, or 1% of the elapsed time if that is more. This and the request itself make a measured time slightly too long."
    "Every flake defines each package as its own job. A tool can need less time per package if one job depends on all packages."
    "A tool fails if a build takes longer than 1 second per package in the repository."
    "grey-havens builds one derivation that depends on every package of the commit, as one Slurm job on one builder. The plugin asks the builder in one request which packages it already has, builds only the others there and copies the result back to the server. The time includes the reservation of the builder."
    "Gradient and Hydra share the same PostgreSQL settings for memory, connections and disk writes, sized for this server. The Gradient developers chose them, not the Hydra developers. Gradient requires PostgreSQL 19 and its NixOS module sets a few more values. Hydra uses the default PostgreSQL version of NixOS."
    "All virtual machines run on the same computer. The results don't include the delays of a real network."
  ];
}
