"""Reference PI step and test runner for tests/pi.yaml (see docs/algorithms/pi.md).

Run: python3 tests/pi_reference.py
     python3 tests/pi_reference.py --cpp build/pi_test   (also checks the C++ step)
     python3 tests/pi_reference.py --jinja                (also checks the Jinja macro)

The C++ step is esphome/heater_pi.h, built with tests/pi_test.cpp:
     g++ -std=c++17 -o build/pi_test tests/pi_test.cpp
"""

import argparse
import math
import pathlib
import subprocess
import sys

import yaml


def clamp(value, low, high):
    return max(low, min(value, high))


def known(value):
    return value is not None and not math.isnan(value)


def pi_step(integral, error, dt, active, kp, ki, minimum, integral_error=None, available=None,
            slope=None, horizon=0):
    """One step. Returns (integral, request); request None means no request.

    integral_error: what the integral adds up; None is the error itself, or the
    predicted error error - slope * horizon when slope and a horizon > 0 are known.
    available: the % the heater can deliver now; None is unknown.
    """
    if not active or error is None or math.isnan(error):
        return 0.0, None
    if not known(integral_error):
        predict = known(slope) and known(horizon) and horizon > 0
        integral_error = error - slope * horizon if predict else error
    saturated = available is not None and not math.isnan(available) and kp * error + integral >= available
    if not (saturated and integral_error > 0):
        integral += ki * integral_error * dt
    integral = clamp(integral, 0.0, 100.0)
    return integral, clamp(kp * error + integral, minimum, 100.0)


def run_reference(params, integral, steps):
    results = []
    for step in steps:
        integral, request = pi_step(
            integral, step["error"], step["dt"], step["active"],
            params["kp"], params["ki"], params["min"], step.get("integral_error"),
            step.get("available"), step.get("slope"), step.get("horizon", 0),
        )
        results.append((integral, request))
    return results


def run_cpp(binary, params, integral, steps):
    lines = [f"{params['kp']} {params['ki']} {params['min']} {integral}"]
    lines += [f"{s['error']} {s['dt']} {1 if s['active'] else 0} "
              f"{'nan' if s.get('integral_error') is None else s['integral_error']} "
              f"{'nan' if s.get('available') is None else s['available']} "
              f"{'nan' if s.get('slope') is None else s['slope']} "
              f"{s.get('horizon', 0)}" for s in steps]
    out = subprocess.run([binary], input="\n".join(lines) + "\n", capture_output=True,
                         text=True, check=True).stdout.split("\n")
    results = []
    for line in out[: len(steps)]:
        i, r = line.split()
        results.append((float(i), None if r.lower() in ("nan", "-nan") else float(r)))
    return results


def run_jinja(params, integral, steps):
    import json

    import jinja2

    folder = pathlib.Path(__file__).parent.parent / "homeassistant" / "custom_templates"
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(folder))
    template = env.from_string(
        "{% from 'heater_pi.jinja' import heater_pi_step %}"
        "{{ heater_pi_step(integral, error, dt, active, kp, ki, minimum, integral_error, available, slope, horizon) }}"
    )
    results = []
    for step in steps:
        out = json.loads(template.render(
            integral=integral, error=step["error"], dt=step["dt"], active=step["active"],
            kp=params["kp"], ki=params["ki"], minimum=params["min"],
            integral_error=step.get("integral_error"), available=step.get("available"),
            slope=step.get("slope"), horizon=step.get("horizon", 0),
        ))
        integral = out["integral"]
        results.append((integral, out["request"]))
    return results


def close(a, b):
    if a is None or b is None:
        return a is b
    return abs(a - b) < 1e-4


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cpp", help="compiled tests/pi_test.cpp, to check the C++ step too")
    parser.add_argument("--jinja", action="store_true",
                        help="check homeassistant/custom_templates/heater_pi.jinja too")
    args = parser.parse_args()

    spec = yaml.safe_load(pathlib.Path(__file__).with_name("pi.yaml").read_text())
    runners = {"reference": run_reference}
    if args.cpp:
        runners["C++"] = lambda p, i, s: run_cpp(args.cpp, p, i, s)
    if args.jinja:
        runners["Jinja"] = run_jinja

    failures = 0
    for label, run in runners.items():
        checked = 0
        for case in spec["cases"]:
            params = {**spec["params"], **case.get("params", {})}
            results = run(params, float(case.get("integral", 0)), case["steps"])
            for n, (step, (integral, request)) in enumerate(zip(case["steps"], results), 1):
                checked += 1
                if not (close(integral, step["integral"]) and close(request, step["request"])):
                    failures += 1
                    print(f"FAIL {label}: {case['name']} step {n}: integral {integral}, "
                          f"request {request}, expected {step['integral']}, {step['request']}")
        print(f"{label}: {checked} steps checked")
    print("all pass" if not failures else f"{failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
