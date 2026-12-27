# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from agent.benchmark_definition import Metric
from agent.comparison import ComparisonStatement
from agent.result_folders import LoadedRun
from website.comparison_page_json import SOURCE_LABELS, tool_metric_summary
from website.render_pages import render_page
from website.run_report import feature_support_table_rows

Mark = Literal["best", "second-best"]
MARKS: tuple[Mark, Mark] = ("best", "second-best")


@dataclass(frozen=True)
class ToolCell:
    text: str
    mark: Mark | None


@dataclass(frozen=True)
class MeasuredTableRow:
    label: str
    unit: str
    better: Literal["lower", "higher"]
    cells: Mapping[str, ToolCell]


def metric_better_worse_pairs(run: LoadedRun, name: str, metric: Metric) -> set[tuple[str, str]]:
    comparisons = [item for item in run.compare_tools() if item.metric == name]
    noise = next(item for item in comparisons if item.second_tool == run.benchmark.duplicate_labels.duplicate)
    if noise.ratio is None:
        return set()
    threshold = max(1 + metric.smallest_relevant_difference, noise.ratio, 1 / noise.ratio)
    pairs = set()
    for item in comparisons:
        if item is noise:
            continue
        tools = (item.first_tool, item.second_tool)
        match item.statement:
            case ComparisonStatement.BETTER:
                pairs.add(tools)
            case ComparisonStatement.WORSE:
                pairs.add(tools[::-1])
            case ComparisonStatement.SINGLE_MACHINE_SET if item.ratio is not None:
                if max(item.ratio, 1 / item.ratio) > threshold:
                    pairs.add(tools if (item.ratio < 1) == (metric.better == "lower") else tools[::-1])
    return pairs


def mark_top_two_tools(tools: Collection[str], better_worse_pairs: Collection[tuple[str, str]]) -> dict[str, Mark]:
    marks: dict[str, Mark] = {}
    if not better_worse_pairs:
        return marks
    for mark in MARKS:
        remaining = [tool for tool in tools if tool not in marks]
        beaten = {worse for better, worse in better_worse_pairs if better in remaining}
        marks |= {tool: mark for tool in remaining if tool not in beaten}
    return marks


def tool_result_text(value: str | None, failed: int, total: int) -> str:
    if value is None:
        return "failed" if failed else "-"
    return f"{value} ({failed} of {total} failed)" if failed else value


def metric_table_row(run: LoadedRun, name: str, metric: Metric) -> MeasuredTableRow:
    failed = {measurement.tool for measurement in run.measurements if measurement.failure is not None}
    marks = mark_top_two_tools(run.benchmark.tools.keys() - failed, metric_better_worse_pairs(run, name, metric))
    cells = {}
    for tool in run.benchmark.tools:
        own = [measurement for measurement in run.measurements if measurement.tool == tool]
        summary = tool_metric_summary(tool, own, name, metric, is_noisy=False)
        value = None if summary["median"] is None else summary["text"]["median"]
        cells[tool] = ToolCell(tool_result_text(value, summary["failed"], len(own)), marks.get(tool))
    return MeasuredTableRow(name.replace("_", " "), metric.unit, metric.better, cells)


def feature_table_row(run: LoadedRun) -> MeasuredTableRow:
    features = feature_support_table_rows(run)
    supported = {
        tool: sum(
            not (result["error"] or result["partial_reason"] or result["results_differ"])
            for result in (row["tools"][tool] for row in features)
        )
        for tool in run.benchmark.tools
        if all(row["tools"][tool]["checked"] for row in features)
    }
    own = {tool: [item for item in run.measurements if item.tool == tool] for tool in run.benchmark.tools}
    failed = {tool: sum(item.failure is not None for item in items) for tool, items in own.items()}
    comparable = [tool for tool in supported if not failed[tool]] if run.description.finished else []
    marks = mark_top_two_tools(
        comparable,
        [(first, second) for first in comparable for second in comparable if supported[first] > supported[second]],
    )
    cells = {
        tool: ToolCell(
            tool_result_text(str(supported[tool]) if tool in supported else None, failed[tool], len(items)),
            marks.get(tool),
        )
        for tool, items in own.items()
    }
    return MeasuredTableRow("fully supported features", f"of {len(features)}", "higher", cells)


def measured_test_table_rows(run: LoadedRun) -> list[MeasuredTableRow]:
    benchmark = run.benchmark
    rows = [metric_table_row(run, name, metric) for name, metric in sorted(benchmark.metrics.items())]
    return [feature_table_row(run), *rows] if benchmark.features else rows


def runs_with_new_tools(runs: Sequence[LoadedRun]) -> list[LoadedRun]:
    chosen: list[LoadedRun] = []
    shown: set[str] = set()
    for run in runs:
        measured = {item.tool for item in run.measurements if item.failure is None} & set(run.benchmark.tools)
        if not chosen or measured - shown:
            chosen.append(run)
            shown |= measured
    return chosen


def write_benchmark_type_page(
    output: Path,
    type_name: str,
    heading: str,
    test_names: Mapping[str, str],
    runs_of_tests: Mapping[str, Sequence[LoadedRun]],
    tools: Collection[str],
) -> None:
    measured = [
        {
            "name": name,
            "link": f"{test}/index.html" if number == 0 else f"../runs/{run.description.name}/index.html",
            "run": run.description,
            "rows": measured_test_table_rows(run),
        }
        for test, name in test_names.items()
        for number, run in enumerate(runs_with_new_tools(runs_of_tests.get(test, [])))
    ]
    unmeasured = [
        {"name": name, "link": f"{test}/index.html"} for test, name in test_names.items() if not runs_of_tests.get(test)
    ]
    (output / type_name / "index.html").write_text(
        render_page(
            "category_overview.html",
            "../",
            heading=heading,
            tools=sorted(tools),
            measured=measured,
            unmeasured=unmeasured,
            source_labels=SOURCE_LABELS,
            breadcrumbs=[("All tests", "index.html")],
        )
    )
