# Schedulers

A comparison of how fast CI systems for Nix schedule builds.

## Tools

- `nix`: No CI system. Builds from `nix build` go from the server to the builders over SSH.
- `hydra` and `gradient`: CI systems with a web server, a database and builders.
- `grey-havens`: Slurm with the `nsh` store plugin of grey-havens ([nix-scheduler-hook](https://codeberg.org/lisanna/nix-scheduler-hook), branch `dev-saronic`, with the Nix fork it is built against). The server runs `slurmctld` and `slurmrestd`, every builder runs `slurmd` and its own Nix daemon. One `nix build --store nsh://` per flake submits one Slurm job that reserves a builder. The plugin then walks the graph on the server and builds it on that builder over `ssh-ng`, as many derivations at a time as the builder has CPU cores. The builders are drained while the jobs are submitted and resumed for the measurement.

Gradient comes from its `main` branch. `flake.lock` pins the commit and the report shows it. `nix flake update gradient` switches to the newest commit.

## Tests

- `dispatch-speed-chain`: 10,000 packages that complete instantly, each depending on the previous one
- `dispatch-speed-chain-300`: the same chain with 300 packages, for a quick comparison in about 15 minutes with `--size single`
- `dispatch-speed-wide`: 500,000 packages that complete instantly, with 5000 layers of 100 packages each
- `dispatch-speed-many`: 32 flakes at the same time, each with 10,000 packages that complete instantly. Every flake shares half of its packages with the others. Hydra gets one jobset per flake, Gradient one evaluation per flake and Nix one `nix build` for all flakes.
- `dispatch-mirror`: 32 large real packages (the Linux kernel, Firefox, GHC, LLVM, GCC, Rust and more, see `nix/lib/mirror_packages.nix`) with a fresh salt, so every one of them compiles for real. The build inputs are in the store of the virtual machines before the start.
- `dispatch-mirror-8` and `dispatch-mirror-1`: the first 8 packages of that list, and the Linux kernel alone

All tests evaluate every flake first. The time starts with the release of the 16 builders and ends with the completion of the last package. For grey-havens it includes the start of the Slurm job on the resumed builder, the walk of the graph over `ssh-ng` and the copy of the finished closure back to the server. For Hydra it includes the start of the builder service, for Nix the loading of the dependency graph.

The result is the total time divided by the number of packages, in milliseconds per build. Packages shared across multiple flakes count once.

The dispatch-speed tests use a server and 16 builders with 2 CPU cores each; the dispatch-mirror tests use a server and 4 builders with 12 CPU cores and 24 GiB of memory each, and report the total time in seconds. One measurement needs about 100 GiB of memory. The tests assume 2 hours per measurement for `dispatch-speed-chain`, 8 hours for `dispatch-speed-wide` and 3 hours for `dispatch-speed-many`. These figures are estimates. Only `dispatch-speed-chain-300` has been measured: `--size single` with all tools took 12 minutes. Hydra needs at least 1.4 hours for the chain. It waits at least 0.5 seconds between two rounds of starting builds and each round can start only one package of the chain.

The dispatch-speed tests use `test_steps.py` and set the graph size; their packages come from `nix/lib/dependency_graph.nix`. The dispatch-mirror tests use `mirror_steps.py`; their packages come from `nix/lib/mirror_packages.nix`.
