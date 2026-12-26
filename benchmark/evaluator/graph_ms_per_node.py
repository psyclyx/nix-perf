# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

EVALUATION_TIMEOUT_SECONDS = 1800


def count_graph_nodes() -> int:
    size = json.loads(client.succeed(f"cat {REPOSITORIES_DIRECTORY}/flake1/graph_size.json"))
    nodes: int = size["breadth"] * size["depth"]
    return nodes


def check_derivations_save_node_ms(metric: str) -> None:
    start = time.monotonic()
    evaluate_flake("flake1", EVALUATION_TIMEOUT_SECONDS)
    seconds = time.monotonic() - start
    check_derivation_matches_nix("flake1")
    save_metric_value(metric, seconds * 1000 / count_graph_nodes())


def prepare(selected_input: str) -> None:
    wait_until_service_ready()
    evaluate_flake("flake1", EVALUATION_TIMEOUT_SECONDS)


def measure(selected_input: str) -> None:
    commit_new_input("flake1", ["input", "shared_input"])
    check_derivations_save_node_ms("first_eval_ms_per_derivation")
    check_derivations_save_node_ms("second_eval_ms_per_derivation")
    commit_new_input("flake1", ["input"])
    check_derivations_save_node_ms("ms_per_derivation_lower_half_known")


def check(selected_input: str) -> None:
    pass
