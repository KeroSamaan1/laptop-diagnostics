"""
Connectivity test.

Reports network interfaces detected by psutil (Wi-Fi/Ethernet adapters)
and their link status. Bluetooth and detailed USB enumeration require
Windows-specific calls (WMI / SetupAPI) since there's no good
cross-platform library for it - that part is marked Windows-only.
"""

import platform

import psutil

try:
    import wmi
    WMI_AVAILABLE = True
except ImportError:
    WMI_AVAILABLE = False


def _get_network_interfaces():
    """List network interfaces and whether they're currently up."""
    interfaces = []
    stats = psutil.net_if_stats()
    addrs = psutil.net_if_addrs()

    for name, stat in stats.items():
        entry = {
            "name": name,
            "is_up": stat.isup,
            "speed_mbps": stat.speed if stat.speed > 0 else None,
        }
        if name in addrs:
            entry["has_address"] = len(addrs[name]) > 0
        interfaces.append(entry)

    return interfaces


def _get_bluetooth_windows():
    """Query WMI for Bluetooth radio presence (Windows only)."""
    if not WMI_AVAILABLE:
        return None

    try:
        w = wmi.WMI()
        radios = [d.Name for d in w.Win32_PnPEntity() if d.Name and "bluetooth" in d.Name.lower()]
        return radios
    except Exception:
        return None


def run():
    result = {
        "name": "Connectivity",
        "status": "ok",
        "data": {},
        "notes": [],
    }

    try:
        interfaces = _get_network_interfaces()
        result["data"]["network_interfaces"] = interfaces

        active = [i for i in interfaces if i["is_up"]]
        if not active:
            result["status"] = "warning"
            result["notes"].append("No active network interfaces detected")
        else:
            result["notes"].append(f"{len(active)} active network interface(s) found")

    except Exception as e:
        result["notes"].append(f"Network interface check failed: {str(e)}")
        result["status"] = "warning"

    if platform.system() == "Windows":
        bt = _get_bluetooth_windows()
        if bt:
            result["data"]["bluetooth_devices"] = bt
            result["notes"].append(f"Bluetooth radio detected: {bt[0]}")
        elif bt is None:
            result["notes"].append("Could not query Bluetooth status (WMI unavailable or query failed)")
        else:
            result["notes"].append("No Bluetooth radio detected")
    else:
        result["notes"].append("Bluetooth check skipped - Windows-only in this version")

    return result
