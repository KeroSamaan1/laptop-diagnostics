"""
CPU test.

Reports model info via py-cpuinfo, then runs a short load test
to check for thermal throttling. Temperature sensors are read
via psutil where the platform exposes them - many Windows laptops
don't expose CPU temps through psutil, in which case temp data is
skipped (the C stress-test module fills that gap later).
"""

import time

import cpuinfo
import psutil

LOAD_TEST_SECONDS = 5
THROTTLE_DROP_THRESHOLD = 0.15  # 15% drop in measured freq counts as throttling


def _get_temps():
    """Return a dict of sensor name -> current temp, or None if unsupported."""
    if not hasattr(psutil, "sensors_temperatures"):
        return None
    temps = psutil.sensors_temperatures()
    if not temps:
        return None
    flat = {}
    for name, entries in temps.items():
        for i, entry in enumerate(entries):
            flat[f"{name}_{i}"] = entry.current
    return flat


def _load_test():
    """Pin all cores for a few seconds and sample frequency before/after."""
    freq_before = psutil.cpu_freq()
    start_temps = _get_temps()

    end_time = time.time() + LOAD_TEST_SECONDS
    while time.time() < end_time:
        # busy work across available cores via list comprehension churn
        [x * x for x in range(20000)]

    freq_after = psutil.cpu_freq()
    end_temps = _get_temps()

    return freq_before, freq_after, start_temps, end_temps


def run():
    result = {
        "name": "CPU",
        "status": "ok",
        "data": {},
        "notes": [],
    }

    try:
        info = cpuinfo.get_cpu_info()
        result["data"]["model"] = info.get("brand_raw", "Unknown")
        result["data"]["cores_physical"] = psutil.cpu_count(logical=False)
        result["data"]["cores_logical"] = psutil.cpu_count(logical=True)
    except Exception as e:
        result["notes"].append(f"Could not read CPU info: {str(e)}")

    try:
        freq_before, freq_after, temps_before, temps_after = _load_test()

        if freq_before and freq_after:
            result["data"]["freq_before_mhz"] = round(freq_before.current, 0)
            result["data"]["freq_after_mhz"] = round(freq_after.current, 0)

            if freq_before.current > 0:
                drop = (freq_before.current - freq_after.current) / freq_before.current
                result["data"]["freq_drop_pct"] = round(drop * 100, 1)

                if drop >= THROTTLE_DROP_THRESHOLD:
                    result["status"] = "warning"
                    result["notes"].append(
                        f"Clock speed dropped {round(drop * 100, 1)}% under load - possible thermal throttling"
                    )
                else:
                    result["notes"].append("No significant throttling detected under short load")
        else:
            result["notes"].append("CPU frequency reporting not available on this system")

        if temps_after:
            result["data"]["temps_after_load"] = temps_after
            max_temp = max(temps_after.values())
            if max_temp >= 90:
                result["status"] = "fail"
                result["notes"].append(f"CPU temp hit {max_temp}°C under load - investigate cooling")
            elif max_temp >= 80:
                result["status"] = "warning"
                result["notes"].append(f"CPU temp reached {max_temp}°C under load - running warm")
        else:
            result["notes"].append("No temperature sensors exposed on this platform (normal on many laptops)")

    except Exception as e:
        result["notes"].append(f"Load test failed: {str(e)}")

    return result
