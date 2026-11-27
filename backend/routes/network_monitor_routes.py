"""Local-only network discovery for the StegoChain Network Monitor.

This module reads the Windows neighbour cache and adapter status, and optionally
performs a short Bluetooth Low Energy advertisement scan when bleak is installed.
It does not scan arbitrary IP ranges or attempt to connect to discovered devices.
"""
from __future__ import annotations

import asyncio
import shutil
import json
import math
import os
import platform
import re
import socket
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from flask import Blueprint, jsonify, request

network_bp = Blueprint("network_monitor", __name__, url_prefix="/api/network")
BACKEND_DIR = Path(__file__).resolve().parents[1]
REGISTRY_FILE = BACKEND_DIR / "network_registry.json"


def _is_local_request() -> bool:
    host = (request.remote_addr or "").lower()
    return host in {"127.0.0.1", "::1", "::ffff:127.0.0.1"}


@network_bp.before_request
def restrict_to_local_machine():
    # Network inventory is private to the computer running StegoChain.
    if not _is_local_request():
        return jsonify({"success": False, "error": "Network Monitor API is available only from this computer."}), 403
    return None



def _run_powershell(script: str, timeout: int = 5):
    """Run a PowerShell query and log failures for debugging."""
    if platform.system() != "Windows":
        return None

    marker = "__STEGOCHAIN_JSON_END__"
    wrapped_script = (
        "$ProgressPreference='SilentlyContinue'; "
        "$WarningPreference='SilentlyContinue'; "
        f"{script}; Write-Output '{marker}'"
    )

    try:
        executable = (
            shutil.which("powershell.exe")
            or shutil.which("powershell")
            or "powershell.exe"
        )

        result = subprocess.run(
            [
                executable, "-NoLogo", "-NoProfile",
                "-NonInteractive", "-ExecutionPolicy", "Bypass",
                "-Command", wrapped_script,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

        stdout = (result.stdout or "").lstrip("\ufeff").strip()
        stderr = (result.stderr or "").strip()

        if result.returncode != 0 or marker not in stdout:
            print(
                "[NetworkMonitor] PowerShell failed:",
                "exit_code=", result.returncode,
                "stderr=", stderr[:1000],
                "stdout=", stdout[:1000],
            )
            return None

        payload = stdout.rsplit(marker, 1)[0].strip()

        if not payload:
            return []

        try:
            return json.loads(payload)
        except json.JSONDecodeError as exc:
            print(
                "[NetworkMonitor] JSON parsing failed:",
                str(exc),
                "output=", payload[:1000],
            )
            return None

    except (OSError, subprocess.SubprocessError) as exc:
        print(
            "[NetworkMonitor] Process execution failed:",
            repr(exc),
        )
        return None



def _local_addresses() -> set[str]:
    addresses = {"127.0.0.1"}
    try:
        for item in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = item[4][0]
            if not ip.startswith("127."):
                addresses.add(ip)
    except OSError:
        pass
    return addresses


def _read_registry() -> dict:
    try:
        data = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _write_registry(registry: dict) -> None:
    REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix="network-registry-", suffix=".json", dir=str(REGISTRY_FILE.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(registry, handle, indent=2)
        os.replace(temp_name, REGISTRY_FILE)
    finally:
        try:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
        except OSError:
            pass


def _safe_device_id(source: str, value: str) -> str:
    return f"{source}:{value.strip().lower()}"


def _parse_windows_network() -> tuple[list[dict], dict, list[str]]:
    warnings: list[str] = []
    devices: list[dict] = []
    adapters = _run_powershell(
        "Get-NetAdapter -ErrorAction SilentlyContinue | Select-Object Name,Status,InterfaceDescription,MacAddress,LinkSpeed | ConvertTo-Json -Compress"
    )
    if isinstance(adapters, dict):
        adapters = [adapters]
    if not isinstance(adapters, list):
        adapters = []
        warnings.append("Could not read Windows adapter details; showing available neighbour-cache data.")

    def adapter_label(adapter):
        return f"{adapter.get('Name') or ''} {adapter.get('InterfaceDescription') or ''}"

    wifi_up = any(str(a.get("Status") or "").lower() == "up" and re.search(r"wi.?fi|wlan", adapter_label(a), re.I) for a in adapters)
    hotspot_up = any(str(a.get("Status") or "").lower() == "up" and re.search(r"wi.?fi direct|hosted network|mobile hotspot", adapter_label(a), re.I) for a in adapters)
    bluetooth_adapter_up = any(str(a.get("Status") or "").lower() == "up" and "bluetooth" in adapter_label(a).lower() for a in adapters)
    interfaces = [{
        "name": str(a.get("Name") or "Network adapter"),
        "status": str(a.get("Status") or "Unknown"),
        "description": str(a.get("InterfaceDescription") or ""),
        "mac_address": str(a.get("MacAddress") or ""),
        "link_speed": str(a.get("LinkSpeed") or ""),
    } for a in adapters]

    neighbors = _run_powershell(
        "Get-NetNeighbor -AddressFamily IPv4 -ErrorAction SilentlyContinue | "
        "Where-Object { $_.IPAddress -and $_.LinkLayerAddress -and $_.State -notin @('Incomplete','Unreachable') } | "
        "Select-Object IPAddress,LinkLayerAddress,InterfaceAlias,State | ConvertTo-Json -Compress"
    )
    if isinstance(neighbors, dict):
        neighbors = [neighbors]
    local_ips = _local_addresses()
    if isinstance(neighbors, list):
        for n in neighbors:
            ip = str(n.get("IPAddress") or "").strip()
            mac = str(n.get("LinkLayerAddress") or "").strip().lower()
            iface = str(n.get("InterfaceAlias") or "Local network")
            if not ip or ip in local_ips or not mac or mac in {"ff-ff-ff-ff-ff-ff", "00-00-00-00-00-00"}:
                continue
            if re.search(r"wi.?fi direct|hosted network|local area connection", iface, re.I):
                source = "hotspot"
                connection_type = "Wi-Fi Hotspot (interface)"
            elif re.search(r"wi.?fi|wlan", iface, re.I):
                source = "wifi"
                connection_type = "Wi-Fi"
            else:
                source = "lan"
                connection_type = "Local network"
            devices.append({
                "id": _safe_device_id(source, mac), "device_id": _safe_device_id(source, mac),
                "name": "Network device", "ip_address": ip, "mac_address": mac,
                "connection_type": connection_type,
                "source": source, "interface": iface, "discovery_method": "Windows neighbour cache",
                "last_seen": datetime.now(timezone.utc).isoformat(), "rssi_dbm": None,
                "distance_estimate_m": None, "distance_label": "Not available",
            })
    else:
        warnings.append("Windows neighbour cache was unavailable. Devices may appear only after normal local-network traffic.")

    return devices, {
        "wifi_connected": wifi_up,
        "hotspot_adapter_detected": hotspot_up,
        "bluetooth_adapter_detected": bluetooth_adapter_up,
        "interfaces": interfaces,
    }, warnings


def _parse_arp_fallback() -> list[dict]:
    devices: list[dict] = []
    try:
        result = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=3, check=False)
        for line in result.stdout.splitlines():
            match = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})\s+([0-9a-fA-F-]{17})\s+(dynamic|static)", line, re.I)
            if not match or match.group(1) in _local_addresses():
                continue
            mac = match.group(2).lower()
            devices.append({
                "id": _safe_device_id("lan", mac), "device_id": _safe_device_id("lan", mac),
                "name": "Network device", "ip_address": match.group(1), "mac_address": mac,
                "connection_type": "Local network", "source": "lan", "interface": "ARP cache",
                "discovery_method": "ARP cache", "last_seen": datetime.now(timezone.utc).isoformat(),
                "rssi_dbm": None, "distance_estimate_m": None, "distance_label": "Not available",
            })
    except (OSError, subprocess.SubprocessError):
        pass
    return devices


async def _scan_ble() -> tuple[list[dict], list[str]]:
    try:
        from bleak import BleakScanner
    except ImportError:
        return [], ["Bluetooth scan unavailable: install optional dependency with `python -m pip install bleak`."]
    try:
        discovered = await BleakScanner.discover(timeout=4.0, return_adv=True)
        values = discovered.values() if isinstance(discovered, dict) else []
        devices = []
        for item in values:
            try:
                device, advertisement = item
                address = str(getattr(device, "address", "") or "").strip()
                if not address:
                    continue
                rssi = getattr(advertisement, "rssi", None)
                if rssi is None:
                    rssi = getattr(device, "rssi", None)
                tx_power = getattr(advertisement, "tx_power", None)
                distance = None
                label = "Signal only"
                if isinstance(rssi, (int, float)):
                    # Rough free-space/path-loss estimate only; indoor readings vary widely.
                    tx = float(tx_power) if isinstance(tx_power, (int, float)) else -59.0
                    distance = round(max(0.5, min(30.0, 10 ** ((tx - float(rssi)) / (10 * 2.2)))), 1)
                    label = f"~{distance} m (rough)"
                name = str(getattr(device, "name", None) or getattr(advertisement, "local_name", None) or "Bluetooth device")
                device_id = _safe_device_id("bluetooth", address)
                devices.append({
                    "id": device_id, "device_id": device_id, "name": name,
                    "ip_address": None, "mac_address": None, "bluetooth_id": address,
                    "connection_type": "Bluetooth (nearby)", "source": "bluetooth", "interface": "Bluetooth LE",
                    "discovery_method": "Bluetooth LE advertisement scan", "last_seen": datetime.now(timezone.utc).isoformat(),
                    "rssi_dbm": rssi if isinstance(rssi, (int, float)) else None,
                    "distance_estimate_m": distance, "distance_label": label,
                })
            except (TypeError, ValueError):
                continue
        return devices, []
    except Exception as exc:  # Bluetooth support differs across Windows adapters and permissions.
        return [], [f"Bluetooth scan did not complete: {type(exc).__name__}. Check adapter status and Windows permissions."]


def _get_host_device(registry: dict) -> dict:
    hostname = socket.gethostname()
    ips = sorted(_local_addresses() - {"127.0.0.1"})
    device_id = f"self:{hostname.lower()}"
    return {
        "id": device_id, "device_id": device_id, "name": f"This PC ({hostname})",
        "ip_address": ips[0] if ips else None, "mac_address": None,
        "connection_type": "This computer", "source": "self", "interface": "Local machine",
        "discovery_method": "Local host", "last_seen": datetime.now(timezone.utc).isoformat(),
        "rssi_dbm": None, "distance_estimate_m": 0, "distance_label": "This device",
        "registered": True, "registered_name": "This PC",
    }


@network_bp.get("/scan")
def scan_network():
    include_bluetooth = request.args.get("bluetooth", "0").lower() in {"1", "true", "yes"}
    warnings: list[str] = []
    if platform.system() == "Windows":
        devices, connection_status, warnings = _parse_windows_network()
    else:
        devices = _parse_arp_fallback()
        connection_status = {"wifi_connected": False, "hotspot_adapter_detected": False, "bluetooth_adapter_detected": False, "interfaces": []}
        warnings.append("Full adapter status is currently implemented for Windows; local neighbour-cache results are shown where available.")

    if not devices and platform.system() == "Windows":
        devices = _parse_arp_fallback()

    if include_bluetooth:
        try:
            bt_devices, bt_warnings = asyncio.run(_scan_ble())
        except RuntimeError:
            bt_devices, bt_warnings = [], ["Bluetooth scan could not start in this runtime. Try again from the local dashboard."]
        devices.extend(bt_devices)
        warnings.extend(bt_warnings)

    registry = _read_registry()
    host = _get_host_device(registry)
    unique = {}
    for device in [host, *devices]:
        key = device["id"]
        # Keep one observation per stable source identifier.
        unique[key] = device
    devices = list(unique.values())
    for device in devices:
        entry = registry.get(device["id"])
        device["registered"] = bool(device.get("source") == "self" or entry)
        device["registered_name"] = entry.get("label") if isinstance(entry, dict) else ("This PC" if device.get("source") == "self" else None)
        device["status"] = "Registered" if device["registered"] else "Unregistered"

    counts = {
        "total": len(devices),
        "registered": sum(1 for d in devices if d["registered"]),
        "unregistered": sum(1 for d in devices if not d["registered"]),
        "wifi": sum(1 for d in devices if d["source"] == "wifi"),
        "hotspot": sum(1 for d in devices if d["source"] == "hotspot"),
        "lan": sum(1 for d in devices if d["source"] == "lan"),
        "bluetooth": sum(1 for d in devices if d["source"] == "bluetooth"),
    }
    return jsonify({
        "success": True, "timestamp": datetime.now(timezone.utc).isoformat(),
        "platform": platform.system(), "devices": devices, "counts": counts,
        "connections": connection_status, "bluetooth_scanned": include_bluetooth,
        "warnings": warnings,
        "disclaimer": "Unknown means not registered in this app, not necessarily malicious. LAN devices come from the OS neighbour cache; Bluetooth distance is a rough RSSI estimate, not precise ranging.",
    })


@network_bp.post("/register")
def register_device():
    payload = request.get_json(silent=True) or {}
    device_id = str(payload.get("device_id") or "").strip()
    label = str(payload.get("label") or payload.get("name") or "Trusted device").strip()[:80]
    if not device_id or len(device_id) > 240 or not re.fullmatch(r"[a-zA-Z0-9:_ .-]+", device_id):
        return jsonify({"success": False, "error": "A valid discovered device identifier is required."}), 400
    if device_id.startswith("self:"):
        return jsonify({"success": False, "error": "This computer is already registered."}), 400
    registry = _read_registry()
    registry[device_id] = {"label": label or "Trusted device", "registered_at": datetime.now(timezone.utc).isoformat()}
    _write_registry(registry)
    return jsonify({"success": True, "device_id": device_id, "label": registry[device_id]["label"]})


# ---------------------------------------------------------------------------
# Flask server observation + educational CAP theorem simulator
# ---------------------------------------------------------------------------
import threading
from collections import deque

_SERVER_DEVICES: dict[str, dict] = {}
_SERVER_EVENTS = deque(maxlen=200)
_SERVER_LOCK = threading.RLock()
_CAP_STATE = {
    "partitioned": False,
    "policy": "CP",
    "replicas": {
        "A": {"available": True, "version": 1, "registry": {}},
        "B": {"available": True, "version": 1, "registry": {}},
    },
    "last_decision": "NORMAL",
}


def record_server_request(remote_addr: str, method: str, path: str, user_agent: str = "") -> None:
    """Record a minimal observation when a remote device contacts Flask.

    No request bodies, credentials, cookies, query strings, or full user-agent
    strings are retained. Local loopback traffic is excluded.
    """
    ip = (remote_addr or "").split("%", 1)[0]
    if not ip or ip in {"127.0.0.1", "::1", "::ffff:127.0.0.1"}:
        return
    # Ignore monitor polling to avoid the dashboard creating its own noise.
    if path.startswith("/api/network/"):
        return
    now = datetime.now(timezone.utc).isoformat()
    key = f"server:{ip}"
    with _SERVER_LOCK:
        item = _SERVER_DEVICES.setdefault(key, {
            "id": key, "device_id": key, "name": "Server client",
            "ip_address": ip, "mac_address": None, "source": "flask",
            "connection_type": "Flask server client",
            "discovery_method": "Incoming Flask HTTP request",
            "first_seen": now, "request_count": 0,
        })
        item["last_seen"] = now
        item["last_endpoint"] = path[:120]
        item["last_method"] = method[:10]
        item["request_count"] += 1
        # Keep only a coarse client hint; do not persist raw user-agent strings.
        ua = (user_agent or "").lower()
        item["client_hint"] = "Mobile browser" if any(x in ua for x in ("android", "iphone", "mobile")) else "Web client"
        _SERVER_EVENTS.appendleft({
            "timestamp": now, "ip_address": ip, "method": method[:10],
            "endpoint": path[:120], "event": "HTTP request received"
        })


def _server_device_snapshot() -> list[dict]:
    with _SERVER_LOCK:
        values = [dict(v) for v in _SERVER_DEVICES.values()]
    registry = _read_registry()
    for device in values:
        entry = registry.get(device["id"])
        device["registered"] = bool(entry)
        device["registered_name"] = entry.get("label") if isinstance(entry, dict) else None
        device["status"] = "Registered" if entry else "Unregistered"
    return sorted(values, key=lambda x: x.get("last_seen", ""), reverse=True)


@network_bp.get("/server-devices")
def server_devices():
    devices = _server_device_snapshot()
    return jsonify({
        "success": True, "source": "Flask HTTP request observations",
        "devices": devices,
        "counts": {
            "total": len(devices),
            "registered": sum(bool(d["registered"]) for d in devices),
            "unregistered": sum(not d["registered"] for d in devices),
        },
        "note": "Only devices that have sent an HTTP request to this Flask server appear. This is not a complete Wi-Fi client list."
    })


@network_bp.get("/server-events")
def server_events():
    with _SERVER_LOCK:
        return jsonify({"success": True, "events": list(_SERVER_EVENTS)})


def _cap_public_state():
    state = _CAP_STATE
    return {
        "partitioned": state["partitioned"],
        "policy": state["policy"],
        "replicas": {
            name: {
                "available": replica["available"],
                "version": replica["version"],
                "registered_devices": len(replica["registry"]),
            } for name, replica in state["replicas"].items()
        },
        "last_decision": state["last_decision"],
        "explanation": (
            "Partition simulated: replicas cannot exchange updates. CP-style rejects "
            "uncertain writes/decisions; AP-style serves the local cached registry and "
            "marks the result potentially stale."
            if state["partitioned"] else
            "Replicas are connected. Registry changes are copied to both demo replicas."
        ),
        "educational_demo": True,
    }


@network_bp.get("/cap/status")
def cap_status():
    return jsonify({"success": True, "cap": _cap_public_state()})


@network_bp.post("/cap/simulate")
def cap_simulate():
    payload = request.get_json(silent=True) or {}
    action = str(payload.get("action") or "").lower()
    policy = str(payload.get("policy") or _CAP_STATE["policy"]).upper()
    if policy not in {"CP", "AP"}:
        return jsonify({"success": False, "error": "Policy must be CP or AP."}), 400
    if action not in {"partition", "heal", "reset", "demo_read", "demo_write"}:
        return jsonify({"success": False, "error": "Unsupported CAP demo action."}), 400

    state = _CAP_STATE
    state["policy"] = policy
    if action == "partition":
        state["partitioned"] = True
        state["replicas"]["B"]["available"] = True
        state["last_decision"] = "PARTITION_ACTIVE"
    elif action in {"heal", "reset"}:
        state["partitioned"] = False
        if action == "reset":
            state["replicas"] = {
                "A": {"available": True, "version": 1, "registry": {}},
                "B": {"available": True, "version": 1, "registry": {}},
            }
        else:
            # On healing, synchronize the newer replica snapshot to both replicas.
            source = max(state["replicas"].values(), key=lambda r: r["version"])
            snapshot = dict(source["registry"])
            version = source["version"]
            for replica in state["replicas"].values():
                replica["registry"] = dict(snapshot)
                replica["version"] = version
                replica["available"] = True
        state["last_decision"] = "PARTITION_HEALED" if action == "heal" else "DEMO_RESET"
    elif action == "demo_read":
        if state["partitioned"] and policy == "CP":
            state["last_decision"] = "READ_REJECTED_FOR_CONSISTENCY"
        else:
            state["last_decision"] = "READ_SERVED_POTENTIALLY_STALE" if state["partitioned"] else "READ_SERVED_CONSISTENT"
    elif action == "demo_write":
        if state["partitioned"] and policy == "CP":
            state["last_decision"] = "WRITE_REJECTED_FOR_CONSISTENCY"
        elif state["partitioned"] and policy == "AP":
            # Write only to replica A, deliberately leaving B stale until healing.
            state["replicas"]["A"]["version"] += 1
            state["replicas"]["A"]["registry"]["cap-demo-device"] = {
                "label": "CAP demo device", "registered_at": datetime.now(timezone.utc).isoformat()
            }
            state["last_decision"] = "WRITE_ACCEPTED_ON_A_POTENTIALLY_STALE"
        else:
            for replica in state["replicas"].values():
                replica["version"] += 1
                replica["registry"]["cap-demo-device"] = {
                    "label": "CAP demo device", "registered_at": datetime.now(timezone.utc).isoformat()
                }
            state["last_decision"] = "WRITE_ACCEPTED_AND_REPLICATED"
    return jsonify({"success": True, "cap": _cap_public_state()})


@network_bp.get("/devices")
def combined_devices():
    """Combined inventory from OS neighbour observations and Flask clients."""
    # Reuse the established local scan; Flask request observations are separate.
    include_bluetooth = request.args.get("bluetooth", "0").lower() in {"1", "true", "yes"}
    # Return server observations here as a separate collection so sources remain clear.
    return jsonify({
        "success": True,
        "wifi_source": "Windows neighbour cache (partial) or authorized router integration",
        "wifi_devices": [],
        "flask_devices": _server_device_snapshot(),
        "note": "Use /scan for local OS neighbour observations. A router client-list integration is needed for complete Wi-Fi association data."
    })
