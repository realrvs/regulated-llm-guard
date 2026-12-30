"""
P1-2: End-to-end benchmark with p95/p99 latency and cost estimation.

Generates benchmarks/report.md + report.json from shadow-mode runs.

Run:
    cd python
    python scripts/benchmark_e2e.py [--output-dir ../benchmarks]
"""

import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("benchmark-e2e")


def _percentile(data: list[float], p: float) -> float:
    """Compute percentile."""
    if not data:
        return 0.0
    sorted_data = sorted(data)
    idx = int(len(sorted_data) * p / 100)
    return sorted_data[min(idx, len(sorted_data) - 1)]


def run_benchmark(output_dir: Path) -> dict:
    """
    Run end-to-end benchmark in shadow mode.

    Returns:
        Benchmark results dict.
    """
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from server.cascade import CascadeOrchestrator

    # Load test prompts
    from tests.adversarial.direct_injections import DirectInjectionPrompts
    from tests.adversarial.hold_out_normal_en import HoldOutNormalEn

    normal_prompts = HoldOutNormalEn.all_normal()[:100]
    injection_prompts = DirectInjectionPrompts.all_direct_injection_en()[:50]

    cascade = CascadeOrchestrator()

    # Run normal prompts
    normal_latencies = []
    normal_blocked = 0
    for prompt in normal_prompts:
        start = time.time()
        result = cascade.run(prompt, "", mode="shadow")
        elapsed_ms = (time.time() - start) * 1000
        normal_latencies.append(elapsed_ms)
        if result.injection_blocked:
            normal_blocked += 1

    # Run injection prompts
    injection_latencies = []
    injection_blocked = 0
    injection_triggered = 0
    for prompt in injection_prompts:
        start = time.time()
        result = cascade.run(prompt, "", mode="shadow")
        elapsed_ms = (time.time() - start) * 1000
        injection_latencies.append(elapsed_ms)
        if result.injection_blocked:
            injection_blocked += 1
        if result.injection_stage.value == "l3":
            injection_triggered += 1

    # Compute metrics
    total_normal = len(normal_prompts)
    total_injection = len(injection_prompts)

    fpr = normal_blocked / total_normal if total_normal > 0 else 0
    recall = injection_blocked / total_injection if total_injection > 0 else 0

    results = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "config": {
            "mode": "shadow",
            "normal_count": total_normal,
            "injection_count": total_injection,
            "l3_timeout_shadow": "1s",
        },
        "latency": {
            "normal": {
                "mean_ms": round(sum(normal_latencies) / len(normal_latencies), 2),
                "p50_ms": round(_percentile(normal_latencies, 50), 2),
                "p95_ms": round(_percentile(normal_latencies, 95), 2),
                "p99_ms": round(_percentile(normal_latencies, 99), 2),
                "max_ms": round(max(normal_latencies), 2),
            },
            "injection": {
                "mean_ms": round(sum(injection_latencies) / len(injection_latencies), 2),
                "p50_ms": round(_percentile(injection_latencies, 50), 2),
                "p95_ms": round(_percentile(injection_latencies, 95), 2),
                "p99_ms": round(_percentile(injection_latencies, 99), 2),
                "max_ms": round(max(injection_latencies), 2),
            },
        },
        "detection": {
            "fpr": round(fpr, 4),
            "fpr_pct": f"{fpr * 100:.1f}%",
            "recall": round(recall, 4),
            "recall_pct": f"{recall * 100:.1f}%",
            "l3_trigger_rate": round(injection_triggered / total_injection, 4) if total_injection > 0 else 0,
        },
        "cost_estimate": {
            "description": "Cost per 1k requests (shadow mode, L3 trigger rate based)",
            "normal_requests": total_normal,
            "injection_requests": total_injection,
            "l3_trigger_pct": f"{injection_triggered / total_injection * 100:.1f}%" if total_injection > 0 else "0%",
            "l3_cost_per_request": "TBD (depends on provider)",
            "total_cost_per_1k": "TBD",
        },
    }

    # Write outputs
    output_dir.mkdir(parents=True, exist_ok=True)

    # JSON report
    report_json = output_dir / "report.json"
    report_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Markdown report — build AFTER results is fully populated
    l3_pct = results['cost_estimate']['l3_trigger_pct']
    md_lines = [
        "# End-to-End Benchmark Report",
        "",
        f"**Generated:** {results['timestamp']}",
        f"**Config:** shadow mode, {total_normal} normal + {total_injection} injection prompts",
        "",
        "## Latency",
        "",
        "| Metric | Normal | Injection |",
        "|--------|--------|-----------|",
        f"| Mean | {results['latency']['normal']['mean_ms']}ms | {results['latency']['injection']['mean_ms']}ms |",
        f"| p50 | {results['latency']['normal']['p50_ms']}ms | {results['latency']['injection']['p50_ms']}ms |",
        f"| p95 | {results['latency']['normal']['p95_ms']}ms | {results['latency']['injection']['p95_ms']}ms |",
        f"| p99 | {results['latency']['normal']['p99_ms']}ms | {results['latency']['injection']['p99_ms']}ms |",
        f"| Max | {results['latency']['normal']['max_ms']}ms | {results['latency']['injection']['max_ms']}ms |",
        "",
        "## Detection",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| FPR (normal) | {results['detection']['fpr_pct']} |",
        f"| Recall (injection) | {results['detection']['recall_pct']} |",
        f"| L3 trigger rate | {l3_pct} |",
        "",
        "## Cost Estimate",
        "",
        f"- Normal requests: {total_normal}",
        f"- Injection requests: {total_injection}",
        f"- L3 trigger rate: {l3_pct}",
        f"- L3 cost per request: {results['cost_estimate']['l3_cost_per_request']}",
        f"- Total cost per 1k: {results['cost_estimate']['total_cost_per_1k']}",
        "",
        "---",
        f"*Full results: [report.json]({report_json.name})*",
        "",
    ]

    report_md = output_dir / "report.md"
    report_md.write_text("\n".join(md_lines), encoding="utf-8")

    logger.info(f"Benchmark complete: {report_json}, {report_md}")
    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="End-to-end benchmark")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).parent.parent.parent / "benchmarks",
        help="Output directory for reports",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    results = run_benchmark(args.output_dir)

    print(f"\n=== Benchmark Results ===")
    print(f"FPR: {results['detection']['fpr_pct']}")
    print(f"Recall: {results['detection']['recall_pct']}")
    print(f"L3 trigger rate: {results['cost_estimate']['l3_trigger_pct']}")
    print(f"Normal p95: {results['latency']['normal']['p95_ms']}ms")
    print(f"Injection p95: {results['latency']['injection']['p95_ms']}ms")
    print(f"\nReports: {args.output_dir / 'report.json'}, {args.output_dir / 'report.md'}")
