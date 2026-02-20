"""
Evaluation script for benchmarking the GraphRAG system.
Runs commands from the ground-truth dataset through the pipeline
and computes metrics such as Exact Match, Recall@K, Precision@K, MRR, etc.
"""

import json
import time
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Any

import numpy as np

from command_pipeline import CommandPipeline


def _flatten_ground_truth_devices(devices_field: List[Any]) -> List[str]:
    """
    Ground truth "devices" can either be a list of strings or dicts (for scenarios).
    Returns a flat list of device IDs.
    """
    device_ids = []
    for entry in devices_field:
        if isinstance(entry, dict) and "id" in entry:
            device_ids.append(entry["id"])
        elif isinstance(entry, str):
            device_ids.append(entry)
    return device_ids


def _extract_predicted_devices(system_output: Any) -> List[str]:
    """
    Extract device IDs from the pipeline output, which can be AgentResponse
    or dict-like. Returns a list of device IDs.
    """
    items = []
    if hasattr(system_output, "items"):
        items = system_output.items
    elif isinstance(system_output, dict) and "items" in system_output:
        items = system_output["items"]

    device_ids = []
    for item in items:
        if isinstance(item, dict) and "device_id" in item:
            device_ids.append(item["device_id"])
    return device_ids


def _compute_single_device_metrics(retrieved_ids: List[str],
                                   ground_truth_ids: List[str],
                                   k_values: List[int]) -> Dict[str, float]:
    """
    Compute metrics for commands that ideally target a single device, but we reuse
    them for multi-device commands as well for comparison.
    """
    metrics = {}

    if len(ground_truth_ids) == 1:
        metrics["exact_match"] = 1.0 if retrieved_ids and retrieved_ids[0] == ground_truth_ids[0] else 0.0

    for k in k_values:
        relevant_in_topk = len(set(retrieved_ids[:k]) & set(ground_truth_ids))
        metrics[f"recall@{k}"] = relevant_in_topk / len(ground_truth_ids) if ground_truth_ids else 0.0
        metrics[f"precision@{k}"] = relevant_in_topk / k if retrieved_ids else 0.0

    ranks = []
    for gt_id in ground_truth_ids:
        if gt_id in retrieved_ids:
            ranks.append(retrieved_ids.index(gt_id) + 1)
    metrics["mrr"] = 1.0 / min(ranks) if ranks else 0.0

    return metrics


def _compute_multi_device_metrics(retrieved_ids: List[str],
                                  ground_truth_ids: List[str],
                                  k_values: List[int]) -> Dict[str, float]:
    """
    Compute metrics tailored for multi-device commands:
    Top-K Recall, Precision, MRR, Coverage.
    """
    metrics = {}

    for k in k_values:
        relevant_in_topk = len(set(retrieved_ids[:k]) & set(ground_truth_ids))
        metrics[f"top_k_recall@{k}"] = relevant_in_topk / len(ground_truth_ids) if ground_truth_ids else 0.0
        metrics[f"precision@{k}"] = relevant_in_topk / k if retrieved_ids else 0.0

    ranks = []
    for gt_id in ground_truth_ids:
        if gt_id in retrieved_ids:
            ranks.append(retrieved_ids.index(gt_id) + 1)

    metrics["mrr"] = np.mean([1.0 / r for r in ranks]) if ranks else 0.0
    metrics["coverage"] = len(set(retrieved_ids) & set(ground_truth_ids)) / len(ground_truth_ids) if ground_truth_ids else 0.0

    return metrics


def evaluate_command(pipeline: CommandPipeline,
                     command_record: Dict[str, Any],
                     k_values: List[int]) -> Dict[str, Any]:
    """
    Evaluate a single command against ground truth.
    """
    command_text = command_record["command"]
    category = command_record["category"]

    ground_truth = command_record["ground_truth"]
    ground_truth_devices = _flatten_ground_truth_devices(ground_truth.get("devices", []))

    try:
        start = time.time()
        system_output = pipeline.process_command(command_text)
        latency = time.time() - start

        retrieved_ids = _extract_predicted_devices(system_output)

        if category == "explicit_single":
            metrics = _compute_single_device_metrics(retrieved_ids, ground_truth_devices, k_values)
        else:
            metrics = _compute_multi_device_metrics(retrieved_ids, ground_truth_devices, k_values)
            single_metrics = _compute_single_device_metrics(retrieved_ids, ground_truth_devices, k_values)
            metrics.update(single_metrics)

        metrics["latency"] = latency
        metrics["num_retrieved"] = len(retrieved_ids)
        metrics["num_ground_truth"] = len(ground_truth_devices)

        return {
            "command": command_text,
            "category": category,
            "ground_truth_ids": ground_truth_devices,
            "retrieved_ids": retrieved_ids,
            "metrics": metrics,
            "success": True
        }

    except Exception as exc:
        return {
            "command": command_text,
            "category": category,
            "ground_truth_ids": ground_truth_devices,
            "retrieved_ids": [],
            "metrics": {},
            "success": False,
            "error": str(exc)
        }


def aggregate_metrics(results: List[Dict[str, Any]]) -> Dict[str, float]:
    """
    Aggregate metrics across a list of results.
    """
    agg = defaultdict(list)
    for result in results:
        if not result["success"]:
            continue
        for key, value in result["metrics"].items():
            if isinstance(value, (int, float)):
                agg[key].append(value)
    return {k: float(np.mean(v)) for k, v in agg.items()}


def print_summary(all_results: List[Dict[str, Any]]):
    """
    Print summary tables for per-category and overall metrics.
    """
    print("\n" + "=" * 80)
    print("GRAPH-RAG BENCHMARK SUMMARY")
    print("=" * 80)

    categories = sorted(set(result["category"] for result in all_results))
    for category in categories:
        category_results = [r for r in all_results if r["category"] == category and r["success"]]
        if not category_results:
            continue
        agg = aggregate_metrics(category_results)
        print(f"\nCategory: {category} (n={len(category_results)})")
        print("-" * 80)
        for metric_name in sorted(agg):
            print(f"{metric_name:<20}: {agg[metric_name]:.4f}")

    overall_results = [r for r in all_results if r["success"]]
    if overall_results:
        overall = aggregate_metrics(overall_results)
        print("\nOVERALL METRICS")
        print("-" * 80)
        for metric_name in sorted(overall):
            print(f"{metric_name:<20}: {overall[metric_name]:.4f}")


def main():
    ground_truth_path = Path("evaluation_ground_truth.json")
    if not ground_truth_path.exists():
        raise FileNotFoundError(f"Ground truth file not found: {ground_truth_path}")

    with ground_truth_path.open("r", encoding="utf-8") as f:
        ground_truth_data = json.load(f)

    commands = ground_truth_data["commands"]
    total = len(commands)
    print(f"\nLoaded {total} evaluation commands.")

    pipeline = CommandPipeline()
    results = []

    k_values = [1, 3, 5, 10]

    try:
        for idx, command_record in enumerate(commands, 1):
            print(f"[{idx:>2}/{total}] {command_record['command']}")
            result = evaluate_command(pipeline, command_record, k_values)
            results.append(result)

            if result["success"]:
                metrics = result["metrics"]
                if "exact_match" in metrics:
                    print(f"   Success | Exact Match: {metrics.get('exact_match', 0):.2f} | "
                          f"Recall@5: {metrics.get('recall@5', 0):.2f} | MRR: {metrics.get('mrr', 0):.2f} "
                          f"| Latency: {metrics.get('latency', 0):.2f}s")
                else:
                    print(f"   Success | Top-5 Recall: {metrics.get('top_k_recall@5', 0):.2f} | "
                          f"Coverage: {metrics.get('coverage', 0):.2f} | MRR: {metrics.get('mrr', 0):.2f} "
                          f"| Latency: {metrics.get('latency', 0):.2f}s")
            else:
                print(f"   FAILURE | Error: {result.get('error', 'Unknown error')}")

    finally:
        pipeline.close()

    print_summary(results)

    report_path = Path("evaluation_report.json")
    with report_path.open("w", encoding="utf-8") as f:
        json.dump({"results": results}, f, indent=2)

    print(f"\nDetailed results written to {report_path.resolve()}")


if __name__ == "__main__":
    main()

