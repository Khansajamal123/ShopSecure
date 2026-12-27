# ShopSecure: DDoS pattern discovery with K-Means

A demo online shop watched by a simulated security operations centre.

> **Academic simulation only.** No network attack traffic is sent. All traffic records, sources,
> server load and errors are synthetic. Results on synthetic data do not prove real-world
> detection performance.

![Shop](docs/screenshots/shop.png)
![Command Center](docs/screenshots/command.png)

## Run it (Windows)

Needs Python 3.11 or newer.

```
py -m pip install -r requirements.txt
py -m streamlit run streamlit_app.py
```

Or double-click `run_windows.bat`. On macOS/Linux: `sh run_mac_linux.sh`.
The older Flask version: `py app.py`, then open http://127.0.0.1:5000.

## Pages

| Page | What it does |
|---|---|
| Shop website | Separate storefront: search, filters, bag, demo checkout, simulated outage |
| Command Center | Attacks, attack map, live traffic, defences, DoS/DDoS, guided demo, siren |
| Incidents | Severity, states, notes, time to detect/recover, CSV and PDF reports |
| Cluster Explorer | PCA view, live records, per-cluster averages and label mix |
| Model Evaluation | Elbow, silhouette, ARI, NMI, heatmap, four-model comparison, robustness |
| Data Mining Lab | Data understanding, preprocessing, correlation, association rules, decision tree, drift |
| Analyse CSV | Cluster your own file (memory only) |
| Learn | One card per attack |

## Data-mining concepts used

Data cleaning and understanding, log transform, encoding, scaling, correlation analysis,
clustering (K-Means, Gaussian Mixture, DBSCAN), choosing k, dimensionality reduction (PCA),
anomaly detection (centroid distance, Isolation Forest), association rule mining,
classification (decision tree), evaluation (ARI, NMI, precision, recall, F1, false positive rate),
stream processing with sliding windows, and drift monitoring (PSI).

## Architecture

```mermaid
flowchart LR
  CSV[(Synthetic CSV)] --> ENG[core/engine: preprocess + K-Means]
  GEN[core/generator] --> SOC[core/soc: windows, alerts, incidents]
  CSV --> GEN
  ENG --> SOC
  ENG --> MIN[core/mining]
  SOC --> ST[Streamlit: views + ui]
  MIN --> ST
  SOC --> REP[core/reports: CSV, PDF]
  CSV --> FL[Flask app.py]
```

`core/` imports neither Flask nor Streamlit. Each Streamlit browser session has its own state.
Model details and limitations: [docs/MODEL_CARD.md](docs/MODEL_CARD.md).

## Develop

```
py -m pip install -r requirements-dev.txt
py -m pytest
py -m ruff check .
py scripts/train_model.py
```

Docker (Flask version): `docker build -t shopsecure . && docker run -p 5000:5000 shopsecure`

## Put it on GitHub

Create an empty repository on github.com, then in this folder:

```
git remote remove origin
git remote add origin https://github.com/YOUR-USERNAME/shopsecure.git
git branch -M main
git push -u origin main
```

(If `remove origin` says there is no such remote, carry on.)

## Deploy on Streamlit Community Cloud

1. Sign in at share.streamlit.io with GitHub.
2. **Create app**, pick the repository, branch `main`, main file `streamlit_app.py`.
3. In Advanced settings choose Python 3.12, then **Deploy**.

The hosted app is public. It runs the same simulation and sends no traffic to any target.
Do not upload sensitive files to the Analyse CSV page. The Flask version keeps one shared
in-memory state and is meant for local use.

## Third-party assets

three.js (MIT), Inter / Space Grotesk fonts (OFL), Permanent Marker (Apache 2.0),
line icons in Lucide style (ISC). The siren sound was supplied by the project owner
(freesound_community, via Pixabay).
