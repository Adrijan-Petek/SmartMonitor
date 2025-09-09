import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import time
from pathlib import Path
import ttkbootstrap as tb
from monitor import sample, write_csv, write_jsonl, bytes_to_human
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

class SmartMonitorApp(tb.Window):
    def __init__(self):
        super().__init__(themename="cyborg")
        self.title("📊 Smart System Monitor")
        self.geometry("900x650")

        # Top controls
        controls = ttk.Frame(self, padding=10)
        controls.pack(fill="x")

        ttk.Label(controls, text="Interval (s):").pack(side="left")
        self.interval_var = tk.DoubleVar(value=1.0)
        ttk.Entry(controls, textvariable=self.interval_var, width=6).pack(side="left", padx=5)

        ttk.Button(controls, text="Start", command=self.start).pack(side="left", padx=5)
        ttk.Button(controls, text="Stop", command=self.stop).pack(side="left", padx=5)
        ttk.Button(controls, text="Export...", command=self.choose_log).pack(side="left", padx=5)

        self.log_path: Path | None = None

        # Stats panel
        self.stats = ttk.LabelFrame(self, text="Current Stats", padding=10)
        self.stats.pack(fill="x", padx=10, pady=(0,10))

        self.var_cpu = tk.StringVar()
        self.var_mem = tk.StringVar()
        self.var_disk = tk.StringVar()
        self.var_net = tk.StringVar()

        ttk.Label(self.stats, textvariable=self.var_cpu).pack(anchor="w")
        ttk.Label(self.stats, textvariable=self.var_mem).pack(anchor="w")
        ttk.Label(self.stats, textvariable=self.var_disk).pack(anchor="w")
        ttk.Label(self.stats, textvariable=self.var_net).pack(anchor="w")

        # Charts
        charts = ttk.Frame(self)
        charts.pack(fill="both", expand=True, padx=10, pady=10)

        self.fig_cpu = Figure(figsize=(4,3), dpi=100)
        self.ax_cpu = self.fig_cpu.add_subplot(111)
        self.ax_cpu.set_title("CPU %")
        self.ax_cpu.set_ylim(0, 100)
        self.line_cpu, = self.ax_cpu.plot([], [])

        self.fig_mem = Figure(figsize=(4,3), dpi=100)
        self.ax_mem = self.fig_mem.add_subplot(111)
        self.ax_mem.set_title("RAM %")
        self.ax_mem.set_ylim(0, 100)
        self.line_mem, = self.ax_mem.plot([], [])

        self.fig_net = Figure(figsize=(4,3), dpi=100)
        self.ax_net = self.fig_net.add_subplot(111)
        self.ax_net.set_title("Network Bytes (Δ)")
        self.line_net_send, = self.ax_net.plot([], [])
        self.line_net_recv, = self.ax_net.plot([], [])

        self.canvas_cpu = FigureCanvasTkAgg(self.fig_cpu, master=charts)
        self.canvas_mem = FigureCanvasTkAgg(self.fig_mem, master=charts)
        self.canvas_net = FigureCanvasTkAgg(self.fig_net, master=charts)

        self.canvas_cpu.get_tk_widget().grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.canvas_mem.get_tk_widget().grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        self.canvas_net.get_tk_widget().grid(row=1, column=0, columnspan=2, sticky="nsew", padx=5, pady=5)

        charts.grid_columnconfigure(0, weight=1)
        charts.grid_columnconfigure(1, weight=1)
        charts.grid_rowconfigure(0, weight=1)
        charts.grid_rowconfigure(1, weight=1)

        # Data buffers
        self.x = []
        self.cpu_vals = []
        self.mem_vals = []
        self.last_net = None
        self.net_send = []
        self.net_recv = []

        self.running = False

    def choose_log(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv"),("JSON Lines","*.jsonl")])
        if path:
            self.log_path = Path(path)
            messagebox.showinfo("Logging Enabled", f"Logging to: {self.log_path}")

    def start(self):
        if self.running:
            return
        self.running = True
        threading.Thread(target=self.loop, daemon=True).start()

    def stop(self):
        self.running = False

    def loop(self):
        t0 = time.time()
        while self.running:
            rec = sample()

            # Update labels
            cpu = rec["cpu"]
            mem = rec["memory"]
            disks = rec["disks"]
            net = rec["network"]
            disk_txt = ""
            if disks["partitions"]:
                for mp, u in list(sorted(disks["partitions"].items()))[:3]:
                    disk_txt += f'{mp}: {u["percent"]:.1f}%  '
            self.var_cpu.set(f'CPU: {cpu["percent_total"]:.1f}%  |  {cpu["cores_physical"]} phys / {cpu["cores_logical"]} log  |  {cpu["freq_mhz"]:.0f} MHz' if cpu["freq_mhz"] else f'CPU: {cpu["percent_total"]:.1f}%')
            self.var_mem.set(f'RAM: {mem["ram_percent"]:.1f}%  ({bytes_to_human(mem["ram_used"])}/{bytes_to_human(mem["ram_total"])})')
            self.var_disk.set(f'Disks: {disk_txt.strip()}')
            self.var_net.set(f'Net total: Sent {bytes_to_human(net["bytes_sent"])} | Recv {bytes_to_human(net["bytes_recv"])}')

            # Append chart data
            t = time.time() - t0
            self.x.append(t)
            self.cpu_vals.append(cpu["percent_total"])
            self.mem_vals.append(mem["ram_percent"])
            if self.last_net is None:
                self.last_net = (net["bytes_sent"], net["bytes_recv"])
                delta_send = 0
                delta_recv = 0
            else:
                delta_send = max(0, net["bytes_sent"] - self.last_net[0])
                delta_recv = max(0, net["bytes_recv"] - self.last_net[1])
                self.last_net = (net["bytes_sent"], net["bytes_recv"])
            self.net_send.append(delta_send)
            self.net_recv.append(delta_recv)

            # Trim buffers (last 120 points)
            for arr in (self.x, self.cpu_vals, self.mem_vals, self.net_send, self.net_recv):
                if len(arr) > 120:
                    del arr[0:len(arr)-120]

            # Update plots
            self.line_cpu.set_data(self.x, self.cpu_vals)
            self.ax_cpu.set_xlim(max(0, t-120), t+1)
            self.canvas_cpu.draw()

            self.line_mem.set_data(self.x, self.mem_vals)
            self.ax_mem.set_xlim(max(0, t-120), t+1)
            self.canvas_mem.draw()

            self.line_net_send.set_data(self.x, self.net_send)
            self.line_net_recv.set_data(self.x, self.net_recv)
            # Auto-scale Y to recent data
            ymax = max(1, max(self.net_send[-30:] + self.net_recv[-30:] or [1]))
            self.ax_net.set_ylim(0, ymax * 1.2)
            self.ax_net.set_xlim(max(0, t-120), t+1)
            self.canvas_net.draw()

            # Logging
            if self.log_path:
                if self.log_path.suffix.lower() == ".csv":
                    write_csv(self.log_path, rec)
                else:
                    write_jsonl(self.log_path, rec)

            time.sleep(max(0.1, float(self.interval_var.get())))

if __name__ == "__main__":
    app = SmartMonitorApp()
    app.mainloop()
