"""Reference PI step and test runner for tests/pi.yaml (see docs/algorithms/pi.md).

Run: python3 tests/pi_reference.py
"""

import math
import pathlib
import sys

import yaml


def clamp(value, low, high):
    return max(low, min(value, high))


def pi_step(integral, error, dt, active, kp, ki, minimum):
    """One step. Returns (integral, request); request None means no request."""
    if not active or error is None or math.isnan(error):
        return 0.0, None
    integral = clamp(integral + ki * error * dt, 0.0, 100.0)
    return integral, clamp(kp * error + integral, minimum, 100.0)


def close(a, b):
    if a is None or b is None:
        return a is b
    return abs(a - b) < 1e-6


def main():
    spec = yaml.safe_load(pathlib.Path(__file__).with_name("pi.yaml").read_text())
    failures = 0
    for case in spec["cases"]:
        params = {**spec["params"], **case.get("params", {})}
        integral = float(case.get("integral", 0))
        for n, step in enumerate(case["steps"], 1):
            integral, request = pi_step(
                integral, step["error"], step["dt"], step["active"],
                params["kp"], params["ki"], params["min"],
            )
            if not (close(integral, step["integral"]) and close(request, step["request"])):
                failures += 1
                print(f"FAIL {case['name']} step {n}: integral {integral}, request {request}, "
                      f"expected {step['integral']}, {step['request']}")
    total = sum(len(c["steps"]) for c in spec["cases"])
    print(f"{total - failures}/{total} steps pass")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
