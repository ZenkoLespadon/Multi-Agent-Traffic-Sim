# Multi-Agent Traffic Simulation

Multi-agent urban traffic simulation with cars, pedestrians, traffic rules, collision tracking, and an interactive Streamlit visualization.

The project loads an OpenStreetMap extract, builds road and sidewalk graphs, spawns moving agents, applies traffic rules at every simulation step, and renders the result in a browser.

## Features

- Interactive Streamlit dashboard.
- Cars and pedestrians moving on an OSM-based urban map.
- Multiple car behaviors: responsible, hurried, and distracted drivers.
- Traffic lights with separate car and pedestrian states.
- Pedestrian crossings and yield-rule handling.
- Safety-distance rules between vehicles.
- Collision detection and cumulative collision chart.
- Trip statistics: completed trips and average trip time.

## Project Structure

```text
.
|-- agents/          # Car and pedestrian agent definitions
|-- analysis/        # Collision detection and analysis helpers
|-- app/             # Streamlit entry point
|-- data/            # OSM map data used by the simulation
|-- mapping/         # OSM parsing, graph building, and map rendering
|-- model/           # Mesa model and traffic-rule engine
|-- rendering/       # Drawing logic for cars, pedestrians, and signals
|-- schemes/         # Additional project assets or scenarios
|-- setup.py         # Editable package installation
`-- READMECOMMIT.md  # Commit message convention
```

Main entry point:

```text
app/main.py
```

Default map:

```text
data/craiova_electroputere.osm
```

## Requirements

- Python 3.11 or newer
- pip
- A terminal such as PowerShell or Git Bash

Python dependencies:

```text
streamlit
numpy
mesa
networkx
pillow
matplotlib
```

## Installation

Clone the repository:

```bash
git clone <repository-url>
cd <repository-folder>
```

Create a virtual environment:

```bash
py -m venv .venv
```

Activate it with PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or activate it with Git Bash:

```bash
source .venv/Scripts/activate
```

Install the project in editable mode:

```bash
python -m pip install -e .
```

Install runtime dependencies:

```bash
python -m pip install streamlit numpy mesa networkx pillow matplotlib
```

If you do not activate the virtual environment, use `py -m pip` instead of `python -m pip`.

## Running the Application

From the project root:

```bash
python -m streamlit run app/main.py
```

If you are not using an activated virtual environment:

```bash
py -m streamlit run app/main.py
```

Streamlit will start a local server and print URLs similar to:

```text
Local URL: http://localhost:8501
Network URL: http://<your-local-ip>:8501
```

Open the local URL in your browser.

## How the Simulation Works

1. `app/main.py` starts the Streamlit interface.
2. `MapLoader` reads the OSM file from `data/`.
3. The map loader extracts roads, sidewalks, crossings, traffic signals, and yield signs.
4. `TrafficModel` initializes the Mesa simulation.
5. Pedestrian and car agents are spawned on valid graph edges.
6. At each simulation step, traffic lights are updated and agents decide how far they can move.
7. The rule engine applies traffic rules such as red lights, crossings, safety distance, and yield behavior.
8. The renderer draws the updated state as an image and Streamlit displays it.
9. Sidebar metrics show completed trips and average trip time.
10. When the simulation stops, a cumulative collision chart is displayed.

## Streamlit Controls

The interface includes:

- `Stop`: stops the simulation loop and displays final statistics.
- `Restart`: resets the simulation state.
- Sidebar metrics for completed trips and average trip time.
- Collision count chart after stopping.

## Configuration

The main simulation parameters are defined in `app/main.py`:

```python
OSM_FILE = "data/craiova_electroputere.osm"
DT = 0.1
```

The default simulation setup is created in `init_sim()`:

```python
TrafficModel(
    osm_file=OSM_FILE,
    num_peds=20,
    num_cars=50,
    min_car_gap=20,
    dt=DT,
    scenario="default",
)
```

You can adjust:

- `num_peds`: number of pedestrians.
- `num_cars`: number of cars.
- `min_car_gap`: minimum spawn distance between cars.
- `dt`: simulated time per frame.
- `scenario`: scenario name used by the model.

## Useful Development Commands

Check that the application imports correctly:

```bash
python -c "import app.main; print('import ok')"
```

Check that the model can initialize:

```bash
python -c "from model.traffic_model import TrafficModel; m=TrafficModel('data/craiova_electroputere.osm', num_peds=1, num_cars=1); print('model ok', len(m.agents))"
```

Check Git status:

```bash
git status
```

## Troubleshooting

### `python` does not work on Windows

On some Windows installations, `python` points to the Microsoft Store launcher. Use:

```bash
py --version
py -m streamlit run app/main.py
```

### Git Bash virtual environment activation fails

This PowerShell command does not work in Git Bash:

```powershell
.\.venv\Scripts\Activate.ps1
```

Use this instead:

```bash
source .venv/Scripts/activate
```

### Missing dependency

If an import fails, install the dependencies again:

```bash
python -m pip install streamlit numpy mesa networkx pillow matplotlib
```

### Streamlit server is already running

Stop the current server with `Ctrl+C`, then relaunch:

```bash
python -m streamlit run app/main.py
```

## Commit Convention

This repository uses short conventional commit prefixes. See `READMECOMMIT.md` for details.

Examples:

```text
feat: add new traffic scenario
fix: resolve streamlit startup issues
misc: remove obsolete file
```
