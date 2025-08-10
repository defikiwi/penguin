# Leigh Penguin Project — Trapping Data Workbench

A lightweight, **Streamlit** workbench to explore trapping data for the Leigh Penguin Project.  
Runs in **GitHub Codespaces** (or locally) and supports:
- Map of traps with species filters (e.g., stoats, weasels, rats)
- Date range filter + seasonal view
- Monthly trend and cumulative totals
- Legend and color by species
- Load data from a **Google Sheets CSV URL** or upload a local CSV

## Quick start (Codespaces)

1. Click **Use this template** → **Create new repository** in GitHub and push these files.
2. Open the repo in **Codespaces**.
3. The dev container will auto-install deps. When ready, run:
   ```bash
   streamlit run app.py --server.port 7860 --server.address 0.0.0.0
   ```
4. In the Streamlit sidebar, either paste your **Google Sheets CSV URL** (see below) or upload a CSV.

> If the app doesn't auto-expose a port, use the **Ports** tab to mark port 7860 as public and click the URL to open.

## Data input options

### Option A — Google Sheets (recommended)
1. In Google Sheets: **File → Share → Publish to the web → Link → CSV** (or use **File → Download → Comma‑separated values** to test locally).
2. Copy the published CSV URL and paste it into the sidebar **CSV URL** box.

### Option B — Upload CSV
- Click **Upload CSV** in the sidebar and select your file.

### Expected columns (case-insensitive)
Minimal required:
- `Latitude`, `Longitude`
- `Date` (any standard date like `2024-06-13` or `13/6/2024`)
- `Species`

Useful/optional:
- `Area`, `Line`, `TrapName`, `TrapType`, `TrapChecked`, `Triggered`, `Set`, `Bait`, `Comments`, `TimeTaken`, `Username`

> If your sheet uses different column names, use the **Column Mapper** in the sidebar to map them.

## Seasons (NZ)
- **Summer**: Dec–Feb
- **Autumn**: Mar–May
- **Winter**: Jun–Aug
- **Spring**: Sep–Nov

## Local run
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## License
MIT
