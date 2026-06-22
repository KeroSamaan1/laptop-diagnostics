"""
Storage health test.

Shells out to smartctl (from smartmontools) to read SMART attributes
for each detected drive, and runs a basic sequential write/read
benchmark using a temp file as a sanity-check speed test.
"""

import json
import subprocess
import time
import os

TEST_FILE = "diag_speedtest.tmp"
TEST_SIZE_MB = 200


def _list_drives():
    """Use smartctl --scan to find drive device paths."""
    try:
        proc = subprocess.run(
            ["smartctl", "--scan", "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        return [d["name"] for d in data.get("devices", [])]
    except Exception:
        return []


def _get_smart_data(device):
    """Run smartctl -a on a device and return parsed JSON."""
    proc = subprocess.run(
        ["smartctl", "-a", device, "--json"],
        capture_output=True,
        text=True,
    )
    try:
        return json.loads(proc.stdout)
    except Exception:
        return None


def _speed_test():
    """Quick sequential write/read benchmark using a temp file."""
    data = os.urandom(1024 * 1024)
    size_mb = TEST_SIZE_MB

    start = time.time()
    with open(TEST_FILE, "wb") as f:
        for _ in range(size_mb):
            f.write(data)
    write_time = time.time() - start

    start = time.time()
    with open(TEST_FILE, "rb") as f:
        while f.read(1024 * 1024):
            pass
    read_time = time.time() - start

    if os.path.exists(TEST_FILE):
        os.remove(TEST_FILE)

    write_speed = round(size_mb / write_time, 1) if write_time > 0 else None
    read_speed = round(size_mb / read_time, 1) if read_time > 0 else None

    return write_speed, read_speed


def run():
    result = {
        "name": "Storage",
        "status": "ok",
        "data": {"drives": []},
        "notes": [],
    }

    drives = _list_drives()

    if not drives:
        result["status"] = "warning"
        result["notes"].append("smartctl found no drives - is smartmontools installed?")
    else:
        for device in drives:
            smart = _get_smart_data(device)
            drive_info = {"device": device}

            if smart is None:
                drive_info["error"] = "Could not read SMART data"
                result["notes"].append(f"{device}: SMART read failed")
                result["status"] = "warning"
                result["data"]["drives"].append(drive_info)
                continue

            health = smart.get("smart_status", {}).get("passed")
            drive_info["smart_passed"] = health

            model = smart.get("model_name")
            if model:
                drive_info["model"] = model

            attrs = smart.get("ata_smart_attributes", {}).get("table", [])
            for attr in attrs:
                name = attr.get("name", "")
                if name in ("Reallocated_Sector_Ct", "Reallocated_Event_Count"):
                    drive_info["reallocated_sectors"] = attr.get("raw", {}).get("value")
                if name == "Current_Pending_Sector":
                    drive_info["pending_sectors"] = attr.get("raw", {}).get("value")
                if name == "Reported_Uncorrect":
                    drive_info["uncorrectable_errors"] = attr.get("raw", {}).get("value")

            nvme_log = smart.get("nvme_smart_health_information_log")
            if nvme_log:
                drive_info["percentage_used"] = nvme_log.get("percentage_used")
                drive_info["media_errors"] = nvme_log.get("media_errors")

            if health is False:
                result["status"] = "fail"
                result["notes"].append(f"{device} ({model}): SMART status FAILED - drive is failing")
            elif drive_info.get("reallocated_sectors", 0) and drive_info["reallocated_sectors"] > 0:
                result["status"] = "warning"
                result["notes"].append(f"{device} ({model}): has reallocated sectors, monitor closely")
            else:
                result["notes"].append(f"{device} ({model}): SMART status OK")

            result["data"]["drives"].append(drive_info)

    try:
        write_speed, read_speed = _speed_test()
        result["data"]["write_speed_mb_s"] = write_speed
        result["data"]["read_speed_mb_s"] = read_speed
        result["notes"].append(f"Sequential write/read: {write_speed} MB/s / {read_speed} MB/s")
    except Exception as e:
        result["notes"].append(f"Speed test failed: {str(e)}")

    return result
