"""
Battery health test.

Reads live charge state from psutil and pulls design/full charge
capacity by generating and parsing a Windows battery report XML.
WMI's Win32_Battery class doesn't reliably expose capacity data
on many laptops, so the battery report is the more trustworthy source.
"""

import os
import subprocess
import xml.etree.ElementTree as ET

import psutil

REPORT_PATH = "battery-report.xml"


def _get_namespace(root):
    """Extract the XML namespace from the root tag, if present."""
    if "}" in root.tag:
        return {"ns": root.tag.split("}")[0].strip("{")}
    return {}


def _find(node, tag, ns):
    """Find a child tag, namespace-aware or not."""
    return node.find(f"ns:{tag}", ns) if ns else node.find(tag)


def run():
    result = {
        "name": "Battery",
        "status": "ok",
        "data": {},
        "notes": [],
    }

    battery = psutil.sensors_battery()

    if battery is None:
        result["status"] = "fail"
        result["notes"].append("No battery detected - may be a desktop or battery is disconnected")
        return result

    result["data"]["plugged_in"] = battery.power_plugged
    result["data"]["charge_pct"] = round(battery.percent, 1)

    try:
        subprocess.run(
            ["powercfg", "/batteryreport", "/xml", "/output", REPORT_PATH],
            check=True,
            capture_output=True,
        )

        tree = ET.parse(REPORT_PATH)
        root = tree.getroot()
        ns = _get_namespace(root)

        battery_node = root.find(".//ns:Battery", ns) if ns else root.find(".//Battery")

        if battery_node is None:
            result["notes"].append("No Battery node found in report")
            return result

        design = _find(battery_node, "DesignCapacity", ns)
        full = _find(battery_node, "FullChargeCapacity", ns)
        cycles = _find(battery_node, "CycleCount", ns)

        if design is None or full is None:
            result["notes"].append("Battery report did not contain capacity data")
            return result

        design_val = int(design.text)
        full_val = int(full.text)
        raw_health = round((full_val / design_val) * 100, 1)
        health = min(raw_health, 100.0)

        result["data"]["design_mwh"] = design_val
        result["data"]["full_charge_mwh"] = full_val
        result["data"]["health_pct"] = health
        result["data"]["raw_health_pct"] = raw_health

        if cycles is not None:
            result["data"]["cycle_count"] = int(cycles.text)

        if health >= 80:
            result["status"] = "ok"
            result["notes"].append(f"Battery health is good at {health}%")
        elif health >= 60:
            result["status"] = "warning"
            result["notes"].append(f"Battery degraded at {health}% - consider replacement soon")
        else:
            result["status"] = "fail"
            result["notes"].append(f"Battery critically degraded at {health}% - replace before resale")

    except Exception as e:
        result["notes"].append(f"Battery report parsing failed: {str(e)}")

    finally:
        if os.path.exists(REPORT_PATH):
            os.remove(REPORT_PATH)

    return result
