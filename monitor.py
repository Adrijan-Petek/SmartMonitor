from __future__ import annotations
import time
import json
import csv
from datetime import datetime
from pathlib import Path
import psutil

def now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"

def get_cpu() -> dict:
    return {
        "percent_total": psutil.cpu_percent(interval=None),
        "percent_per_core": psutil.cpu_percent(interval=None, percpu=True),
        "freq_mhz": getattr(psutil.cpu_freq(), "current", None),
        "cores_logical": psutil.cpu_count(logical=True),
        "cores_physical": psutil.cpu_count(logical=False),
    }

def get_memory() -> dict:
    v = psutil.virtual_memory()
    s = psutil.swap_memory()
    return {
        "ram_total": v.total,
        "ram_used": v.used,
        "ram_percent": v.percent,
        "swap_total": s.total,
        "swap_used": s.used,
        "swap_percent": s.percent,
    }

def get_disks() -> dict:
    usage = {}
    for part in psutil.disk_partitions(all=False):
        try:
            u = psutil.disk_usage(part.mountpoint)
            usage[part.mountpoint] = {
                "total": u.total,
                "used": u.used,
                "percent": u.percent,
            }
        except PermissionError:
            continue
    io = psutil.disk_io_counters(perdisk=False)
    return {
        "partitions": usage,
        "read_bytes": getattr(io, "read_bytes", None),
        "write_bytes": getattr(io, "write_bytes", None),
    }

def get_network() -> dict:
    io = psutil.net_io_counters(pernic=False)
    return {
        "bytes_sent": getattr(io, "bytes_sent", 0),
        "bytes_recv": getattr(io, "bytes_recv", 0),
        "packets_sent": getattr(io, "packets_sent", 0),
        "packets_recv": getattr(io, "packets_recv", 0),
    }

def sample() -> dict:
    return {
        "timestamp": now_iso(),
        "cpu": get_cpu(),
        "memory": get_memory(),
        "disks": get_disks(),
        "network": get_network(),
        "boot_time": psutil.boot_time(),
        "load_avg": psutil.getloadavg() if hasattr(psutil, "getloadavg") else None,
        "battery_percent": getattr(psutil.sensors_battery(), "percent", None) if hasattr(psutil, "sensors_battery") else None,
    }

def bytes_to_human(n: int) -> str:
    symbols = ('B','KB','MB','GB','TB','PB')
    i = 0
    while n >= 1024 and i < len(symbols) - 1:
        n /= 1024.0
        i += 1
    return f"{n:.1f} {symbols[i]}"

def write_jsonl(path: Path, record: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

def write_csv(path: Path, record: dict, fieldnames=None) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    flat = flatten_record(record)
    exists = path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames or list(flat.keys()))
        if not exists:
            writer.writeheader()
        writer.writerow(flat)

def flatten_record(rec: dict) -> dict:
    flat = {
        "timestamp": rec["timestamp"],
        "cpu_percent_total": rec["cpu"]["percent_total"],
        "ram_percent": rec["memory"]["ram_percent"],
        "ram_used": rec["memory"]["ram_used"],
        "ram_total": rec["memory"]["ram_total"],
        "disk_read_bytes": rec["disks"]["read_bytes"],
        "disk_write_bytes": rec["disks"]["write_bytes"],
        "net_bytes_sent": rec["network"]["bytes_sent"],
        "net_bytes_recv": rec["network"]["bytes_recv"],
    }
    # Add first partition percent if exists
    parts = rec["disks"]["partitions"]
    if parts:
        first_mp = sorted(parts.keys())[0]
        flat["disk_root_percent"] = parts[first_mp]["percent"]
    else:
        flat["disk_root_percent"] = None
    return flat
