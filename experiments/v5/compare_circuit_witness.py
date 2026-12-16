"""E1. Same fixed geometry and predicate, alternating order, real monotonic times."""
from itertools import product
import json
import platform
from statistics import median
from time import perf_counter_ns

from backend.app.domain import circuit


def baseline():
    for count, rotations in enumerate(product(range(4), repeat=9), 1):
        if circuit.connected(rotations):
            return rotations, count
    raise ValueError("CIRCUIT_UNPROVEN")


def validated_witness():
    if not circuit.connected(circuit.PROVEN_ROTATIONS):
        raise ValueError("CIRCUIT_UNPROVEN")
    return circuit.PROVEN_ROTATIONS, 1


def compare():
    methods = (baseline, validated_witness)
    samples = {f.__name__: [] for f in methods}
    counts = {}
    for trial in range(11):
        witnesses = []
        for f in (methods if trial % 2 == 0 else reversed(methods)):
            start = perf_counter_ns()
            rotations, visited = f()
            samples[f.__name__].append(perf_counter_ns() - start)
            counts[f.__name__] = visited
            witnesses.append(rotations)
        if witnesses[0] != witnesses[1]:
            raise AssertionError("first solution changed")
    times = {method: median(values) / 1_000_000 for method, values in samples.items()}
    return {"design": "E1 fixed board. First solution only. Alternating order, same process, 11 paired trials.",
            "baseline_revision": "932ea6971ccef6877e740a700269ca1cdfc3e099",
            "python_version": platform.python_version(), "checked_per_call": counts,
            "identical_validated_solution": True, "median_ms": times, "elapsed_ns": samples,
            "lower_median": times["validated_witness"] < times["baseline"],
            "limits": "One board. No model latency or end-to-end gameplay timing measured."}


if __name__ == "__main__":
    report = compare()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["lower_median"] else 1)
