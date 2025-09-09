#!/usr/bin/env python3
import argparse
import time
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.live import Live
from monitor import sample, write_csv, write_jsonl, flatten_record, bytes_to_human

console = Console()

def build_table(rec: dict) -> Table:
    t = Table(title="Smart System Monitor — Live")
    t.add_column("Metric")
    t.add_column("Value")

    cpu = rec["cpu"]
    mem = rec["memory"]
    disks = rec["disks"]
    net = rec["network"]

    t.add_row("Timestamp", rec["timestamp"])
    t.add_row("CPU Total %", f'{cpu["percent_total"]:.1f}%')
    t.add_row("CPU Cores", f'{cpu["cores_physical"]} phys / {cpu["cores_logical"]} log')
    t.add_row("CPU Freq", f'{cpu["freq_mhz"]:.0f} MHz' if cpu["freq_mhz"] else "n/a")

    t.add_row("RAM Used", f'{bytes_to_human(mem["ram_used"])} / {bytes_to_human(mem["ram_total"])} ({mem["ram_percent"]:.1f}%)')
    if disks["partitions"]:
        for mp, u in sorted(disks["partitions"].items())[:3]:
            t.add_row(f"Disk {mp}", f'{bytes_to_human(u["used"])} / {bytes_to_human(u["total"])} ({u["percent"]:.1f}%)')
    t.add_row("Disk R/W", f'Read {bytes_to_human(disks["read_bytes"])}  |  Write {bytes_to_human(disks["write_bytes"])}')
    t.add_row("Net I/O", f'Sent {bytes_to_human(net["bytes_sent"])}  |  Recv {bytes_to_human(net["bytes_recv"])}')
    return t

def main():
    parser = argparse.ArgumentParser(description="📊 Smart System Monitor (CLI)")
    parser.add_argument("--interval", type=float, default=1.0, help="Seconds between updates")
    parser.add_argument("--duration", type=float, default=0, help="Total seconds to run (0 = infinite)")
    parser.add_argument("--log", type=str, default="", help="Path to log file (.csv or .jsonl)")
    args = parser.parse_args()

    end_time = time.time() + args.duration if args.duration > 0 else None

    with Live(refresh_per_second=max(2, int(1/args.interval)) , console=console) as live:
        while True:
            rec = sample()
            live.update(build_table(rec))

            if args.log:
                p = Path(args.log)
                if p.suffix.lower() == ".csv":
                    write_csv(p, rec)
                else:
                    write_jsonl(p if p.suffix else p.with_suffix(".jsonl"), rec)

            if end_time and time.time() >= end_time:
                break
            time.sleep(args.interval)

if __name__ == "__main__":
    main()
