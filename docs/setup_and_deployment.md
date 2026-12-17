# Local setup

The verified workstation used Windows build 26200, PowerShell 7.6.9 and Python 3.10.10. The repository uses Flask, pandas, NumPy, scikit-learn, XGBoost and local JavaScript. The [baseline](baseline-03515bd.json) records installed versions. Requirements are ranges.

Use the existing `venv` when available. Only for a new environment with approved package and browser access, prepare it before going offline.

```powershell
py -3.10 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m playwright install chromium
```

Restore [local assets](reproducibility.md). From the repository root, run the following with the prepared environment.

```powershell
.\venv\Scripts\Activate.ps1
python -m pytest tests -q
python app.py
```

Activation is optional if using the full interpreter path in the [README](../ReadMe.md). Browse to `http://127.0.0.1:5000/`. The server binds to loopback. No external API, Ollama process, credentials or network connection is required for the prepared demo. Ctrl+C stops the development server. Production operation and fresh-clone acceptance remain unverified.

For the P0-B integration tests restore the [raw input inventory](reproducibility.md) as well as the Phase I processed files. The test suite builds an isolated temporary audit and needs writable temporary storage. The permanent local review audit is separate. No new packages are required.

## P0-C dependencies

The batch geography checks require Shapely ≥2 and <3 for topology, containment, geometry comparisons and distances. They require pyproj ≥3.6 and <4 for explicit transformations and WKT checks. Both were absent from the original virtual environment and are now in `requirements.txt`. The verified versions are Shapely 2.1.2 with GEOS 3.13.1 and pyproj 3.7.1 with PROJ 9.5.1. The existing environment also installed certifi 2026.11.20 as a transitive dependency. The workstation's Poppler utilities were used for manual cartographic inspection only. The batch checks need no PDF renderer, GeoPandas or live GIS service.

P0-C was evaluated on Python 3.10.10, NumPy 2.2.6, pandas 2.3.3, scikit-learn 1.7.2 and XGBoost 3.2.0. The [local workflow](reproducibility.md) lists required audit and research inputs. Keep `Datasets/research/` and `artifacts/generated/` private. No environment variables or Flask settings were added.
