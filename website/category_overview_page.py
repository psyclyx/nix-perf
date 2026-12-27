# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from agent.benchmark_definition import Metric
from agent.comparison import ComparisonStatement
from agent.result_folders import LoadedRun
from website.comparison_page_json import SOURCE_LABELS, tool_metric_summary
from website.render_pages import render_page
from website.run_report import feature_support_table_rows

INDISTINGUISHABLE_STATEMENTS = {
    ComparisonStatement.NO_RELEVANT_DIFFERENCE,
    ComparisonStatement.UNCLEAR,
    ComparisonStatement.INVALID,
}

Mark = Literal["best", "second-best"]


@dataclass(frozen=True)
class ToolCell:
    text: str
    mark: Mark | None = None


@dataclass(frozen=True)
class MeasuredTableRow:
    label: str
    unit: str
    better: Literal["lower", "higher"]
    cells: Mapping[str, ToolCell]


def mark_best_and_second_tools_by_median(
    medians: Mapping[str, float], better: Literal["lower", "higher"], is_same: Callable[[str, str], bool]
) -> dict[str, Mark]:
    marks: dict[str, Mark] = {}
    if len(medians) < 2:
        return marks
    remaining = sorted(medians, key=lambda tool: medians[tool], reverse=better == "higher")
    names: tuple[Mark, Mark] = ("best", "second-best")
    for mark in names:
        if remaining:
            leader = remaining[0]
            marks.update({tool: mark for tool in remaining if tool == leader or is_same(leader, tool)})
            remaining = [tool for tool in remaining if tool not in marks]
    return marks


def ratio_of_larger_to_smaller(first: float, second: float) -> float:
    return max(first, second) / min(first, second)


def difference_threshold(metric: Metric, medians: Mapping[str, float], tool: str, duplicate: str) -> float:
    limit = 1 + metric.smallest_relevant_difference
    if tool in medians and duplicate in medians:
        return max(limit, ratio_of_larger_to_smaller(medians[tool], medians[duplicate]))
    return limit


def metric_table_row(run: LoadedRun, name: str, metric: Metric) -> MeasuredTableRow:
    benchmark = run.benchmark
    duplicate = benchmark.duplicate_labels
    texts = {}
    medians = {}
    for label in benchmark.tool_labels:
        own = [measurement for measurement in run.measurements if measurement.tool == label]
        summary = tool_metric_summary(label, own, name, metric, is_noisy=False)
        failed = summary["failed"]
        if summary["median"] is None:
            texts[label] = "failed" if failed else "-"
        elif failed:
            texts[label] = f"{summary['text']['median']} ({failed} of {len(own)} failed)"
        else:
            texts[label] = summary["text"]["median"]
            medians[label] = summary["median"]
    threshold = difference_threshold(metric, medians, duplicate.tool, duplicate.duplicate)
    indistinguishable = {
        frozenset((item.first_tool, item.second_tool))
        for item in run.compare_tools()
        if item.metric == name and item.statement in INDISTINGUISHABLE_STATEMENTS
    }
    marks = mark_best_and_second_tools_by_median(
        {tool: value for tool, value in medians.items() if tool in benchmark.tools},
        metric.better,
        lambda first, second: frozenset((first, second)) in indistinguishable
        or ratio_of_larger_to_smaller(medians[first], medians[second]) <= threshold,
    )
    return MeasuredTableRow(
        name.replace("_", " "),
        metric.unit,
        metric.better,
        {tool: ToolCell(texts[tool], marks.get(tool)) for tool in benchmark.tools},
    )


def feature_table_row(run: LoadedRun) -> MeasuredTableRow:
    features = feature_support_table_rows(run)
    supported: dict[str, float] = {}
    for tool in run.benchmark.tools:
        results = [row["tools"][tool] for row in features]
        if all(result["checked"] for result in results):
            supported[tool] = sum(
                not (result["error"] or result["partial_reason"] or result["results_differ"]) for result in results
            )
    marks = mark_best_and_second_tools_by_median(
        supported, "higher", lambda first, second: supported[first] == supported[second]
    )
    failed = {measurement.tool for measurement in run.measurements if measurement.failure is not None}
    return MeasuredTableRow(
        "fully supported features",
        f"of {len(features)}",
        "higher",
        {
            tool: ToolCell(format(supported[tool], ".0f"), marks.get(tool))
            if tool in supported
            else ToolCell("failed" if tool in failed else "-")
            for tool in run.benchmark.tools
        },
    )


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
