# 📊 Smart System Monitor

A cross-platform Python app that shows **live CPU, RAM, Disk, and Network** usage with both **CLI** and a **beautiful GUI dashboard** (live charts).

---

## ✨ Features
- CLI: real-time table with CPU %, RAM, Disk, Net
- GUI: live charts (CPU %, RAM %, Network I/O delta)
- Logging to **CSV** or **JSONL**
- Lightweight, cross-platform (Windows/macOS/Linux)

---

## 📦 Install
```bash
pip install -r requirements.txt
```

## 🖥️ Run (CLI)
```bash
python cli.py --interval 1 --log system.csv
```
- Use `.csv` or `.jsonl` to select log format.
- Stop with `Ctrl+C`.

## 🪟 Run (GUI)
```bash
python gui.py
```
- Click **Export...** to pick a CSV or JSONL log path.
- Press **Start** to begin sampling and **Stop** to pause.

---

## 📁 Project Structure
```
monitor.py   # data collection + logging helpers
cli.py       # rich live table
gui.py       # ttkbootstrap + matplotlib charts
```

---

## 📜 License
MIT © 2025
