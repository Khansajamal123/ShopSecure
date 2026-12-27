SHOPSECURE – DDoS PATTERN DISCOVERY USING K-MEANS
================================================

WHAT THIS IS
A localhost-only academic demonstration with a normal sample storefront and an in-page
security monitor:
1. The storefront opens first. If left open, a random simulated incident begins after
   about 12–20 seconds. “Preview security demo”, “Run a safe demo”, or the member-offer
   demo trigger can start one sooner.
2. Adding an item to the bag works normally unless a simulated incident is active.
   During an incident, the bag action shows an illustrative request error.
3. An incident displays a warning on the storefront and plays an emergency-style browser
   alarm. “Open security monitor” switches views without reloading the page.
4. The monitor shows moving illustrative charts, generated flow counts, simulated errors,
   normal-vs-alert totals, scenario count, K-Means clusters, reserved example source
   addresses, and a session event timeline.
5. While an incident is active, the local app generates more synthetic flow records and
   updates its sample metrics. This is not live or external network telemetry.
6. The monitor includes scenario selection, an automatic-incident toggle and interval,
   alarm controls, recovery, session reset, and CSV report export.

TRIGGER VS SIMULATION
The demo button and automatic event are local simulation triggers. They do not cause a
real DDoS attack.
The local Python app responds by generating artificial network-flow records that resemble
one of the supported patterns. Random selections rotate through shuffled scenarios
(SYN, UDP, HTTP, ICMP, DNS Amplification) without immediate repetition.
The warning sound is generated in the browser and can be muted on either view.

SAFETY
This project DOES NOT send network packets, flood a server, or attack any website.
The displayed charts, server load, and customer errors are teaching indicators only; the
storefront is not actually made unavailable. No external ad or suspicious website is opened.
Flask binds to 127.0.0.1 only. Do not expose it to the public internet.

RUN ON WINDOWS
1. Install Python 3.10 or newer from https://www.python.org/downloads/
   During installation, tick “Add Python to PATH”.
2. Extract the ZIP to a normal folder, e.g. Desktop\ShopSecure_DDoS_Project.
3. Open the extracted ShopSecure_DDoS_Project folder.
4. Double-click run_windows.bat.
   OR open Command Prompt in this folder and run:
       python -m pip install -r requirements.txt
       python app.py
5. Open http://127.0.0.1:5000 in Chrome or Edge.
6. On the storefront, click “Enable alarm sound” once if you want to hear the later
   automatic alarm. Browsers block sound until a user interaction.
7. Leave the storefront open for about 12–20 seconds for the automatic simulation, or
   click “Preview security demo”, “Run a safe demo”, or “Reveal offer” to start one now.
8. The storefront displays an alert. Click “Open security monitor” to view the incident;
   the alarm continues while switching views.
9. In the monitor, choose a scenario (or Random different scenario) and click
   “Start simulation” to run another one. Click “Recover / normal” to clear the alert and
   restore normal status. Use the alarm toggle on either view to mute or enable the siren.
10. Turn off Automatic incident mode to prevent the next incident from starting
    automatically. Click Reset session to clear counters and the event timeline.
11. Use Export report in the monitor to save a CSV summary of this session. Stop the
    server with Ctrl+C in its terminal window.

BROWSER SOUND NOTE
Browsers may require a user interaction before audio is allowed. The alarm starts after
you click a demo trigger. If blocked, check the browser tab/site sound permission and
trigger the simulation again.

DATASET AND K-MEANS
The original data/ddos_synthetic_dataset.csv is preserved. It contains 6,300 synthetic
records and 13 numeric features plus a label. K-Means is trained on the 13 numeric features;
the label column is not used as an input. Labels are only for post-clustering interpretation.
Cluster IDs are arbitrary and do not permanently map to attack names.

FILES
app.py                 Flask website, K-Means model, and local simulation API
traffic_generator.py   Synthetic local traffic-record generator
data/ddos_synthetic_dataset.csv   Original synthetic teaching dataset (preserved)
templates/index.html   Storefront and in-page security dashboard
static/style.css       Storefront and dashboard styling, alerts, and charts
static/app.js          Demo triggers, alarm sound, view switching, and dashboard updates
requirements.txt       Python dependencies
run_windows.bat        Windows launcher
run_mac_linux.sh       macOS/Linux launcher

ACADEMIC LIMITATION
Synthetic data has simplified, deliberately distinguishable profiles. Results on this
 dataset do not prove real-world DDoS detection performance. State this limitation in your report.
