# laptop-diagnostics

Automated hardware diagnostic tool for laptop refurbishment — battery, storage, CPU, RAM, and connectivity tests with a PDF condition report.

Built for grading used laptops before resale: run it, get a letter grade and a clean report you can hand to a buyer or keep for inventory records.

## What it checks

- **Battery** — health percentage (via Windows battery report XML), cycle count, charge state
- **Storage** — SMART status via `smartctl`, reallocated/pending sector counts, sequential read/write speed
- **CPU** — model info, core count, clock speed drop under a short load test (thermal throttle check)
- **RAM** — capacity, usage, a pattern-based stress test across a sample memory region
- **Connectivity** — active network interfaces, Bluetooth radio presence (Windows)
- **Display** — resolution detection, plus an interactive fullscreen color sweep for dead pixel / backlight bleed checks (run separately, needs a human looking at the screen)

## Setup

```bash
git clone https://github.com/YOUR_USERNAME/laptop-diagnostics.git
cd laptop-diagnostics
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

You'll also need [smartmontools](https://www.smartmontools.org/wiki/Download) installed separately for the storage test (`smartctl` must be on your PATH).

## Usage

Run the full automated suite:

```bash
python main.py
```

This prints a live summary to the terminal and saves `diagnostic-report.pdf` with an overall letter grade and per-component breakdown.

For the interactive display check (run separately since it needs visual confirmation):

```bash
python -m tests.display
```
Press space to advance through each color, Esc to exit early.

## Platform notes

Battery and Bluetooth checks rely on Windows-specific tools (`powercfg`, WMI) and are skipped gracefully on other platforms. Storage, CPU, RAM, and network checks are cross-platform.

## Grading

Overall grade is driven by the worst status found across all components:

| Grade | Meaning |
|---|---|
| A | Everything passed |
| B | At least one warning, no failures |
| D | One component failed |
| F | Multiple components failed |

## Roadmap

- [ ] C-based CPU thermal stress module for more accurate throttle detection
- [ ] Condition grading tuned against real resale outcomes
- [ ] Cross-platform battery health (currently Windows-only)
