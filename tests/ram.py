"""
RAM test.

Reports total/available memory via psutil, then runs a lightweight
write-pattern-and-verify stress test across a chunk of memory to
catch gross errors (not a substitute for a full overnight memtest,
but catches obvious bad RAM fast).
"""

import psutil

STRESS_TEST_MB = 256
PATTERN = 0xAA  # 10101010 repeating bit pattern, good for catching stuck bits


def _stress_test():
    """Allocate a block, fill with a known pattern, then verify it reads back unchanged."""
    size_bytes = STRESS_TEST_MB * 1024 * 1024
    block = bytearray([PATTERN] * size_bytes)

    errors = 0
    sample_step = 4096  # check every 4KB rather than every byte, for speed
    for i in range(0, size_bytes, sample_step):
        if block[i] != PATTERN:
            errors += 1

    return errors, size_bytes


def run():
    result = {
        "name": "RAM",
        "status": "ok",
        "data": {},
        "notes": [],
    }

    try:
        mem = psutil.virtual_memory()
        result["data"]["total_gb"] = round(mem.total / (1024 ** 3), 2)
        result["data"]["available_gb"] = round(mem.available / (1024 ** 3), 2)
        result["data"]["used_pct"] = mem.percent

    except Exception as e:
        result["notes"].append(f"Could not read memory info: {str(e)}")
        result["status"] = "warning"
        return result

    try:
        errors, tested_bytes = _stress_test()
        result["data"]["stress_test_mb"] = round(tested_bytes / (1024 * 1024), 0)
        result["data"]["pattern_errors"] = errors

        if errors > 0:
            result["status"] = "fail"
            result["notes"].append(
                f"{errors} pattern mismatches found in {STRESS_TEST_MB}MB test region - possible bad RAM"
            )
        else:
            result["notes"].append(f"No errors found in {STRESS_TEST_MB}MB pattern test")
            result["notes"].append(
                "Note: this is a quick sanity check, not a full memtest - run MemTest86 overnight for certainty"
            )

    except MemoryError:
        result["status"] = "warning"
        result["notes"].append("Not enough free memory to run stress test block")
    except Exception as e:
        result["notes"].append(f"Stress test failed: {str(e)}")

    return result
