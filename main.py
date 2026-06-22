"""
Laptop diagnostic tool - main entry point.

Runs every hardware test module, prints a live summary to the
terminal, then generates a PDF condition report. Display's color
sweep is interactive and skipped from the default run since it
needs a person watching the screen - run it separately with
`python -m tests.display`.
"""

import platform

from tests import battery, cpu, ram, storage, connectivity
from report import generator

STATUS_LABEL = {
    "ok": "[OK]",
    "warning": "[WARNING]",
    "fail": "[FAIL]",
}


def _print_result(result):
    label = STATUS_LABEL.get(result["status"], "[?]")
    print(f"\n{label} {result['name']}")
    for key, val in result["data"].items():
        if isinstance(val, (dict, list)):
            continue  # nested structures get skipped in the terminal view, full detail goes in the PDF
        print(f"   {key}: {val}")
    for note in result["notes"]:
        print(f"   -> {note}")


def run_all():
    print("\n========== Laptop Diagnostics ==========")
    print(f"System: {platform.system()} {platform.release()}")

    modules = [battery, storage, cpu, ram, connectivity]
    results = []

    for module in modules:
        name = module.__name__.split(".")[-1]
        print(f"\nRunning {name} test...")
        result = module.run()
        results.append(result)
        _print_result(result)

    print("\n==========================================\n")

    report_path = generator.generate(results, output_path="diagnostic-report.pdf")
    print(f"Report saved to: {report_path}")
    print("Run 'python -m tests.display' separately for the interactive screen check.\n")

    return results


if __name__ == "__main__":
    run_all()
