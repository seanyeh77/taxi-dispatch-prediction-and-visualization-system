# MaaS Vehicle Repositioning System

This project implements a reinforcement learning-based vehicle repositioning optimization system for Mobility as a Service (MaaS) platforms. Using the MAPPO (Multi-Agent Proximal Policy Optimization) algorithm, it optimizes fleet redistribution strategies to improve service quality and reduce rejection rates.

## Overview

The system addresses the vehicle repositioning problem in ride-hailing services (such as Yoxi) by analyzing historical order data and real-time demand patterns. Through multi-agent reinforcement learning, it optimizes idle vehicle relocation strategies to:

- Predict regional ride demand
- Optimize empty vehicle distribution to minimize passenger wait times
- Reduce order rejection rates
- Improve overall operational revenue
- Provide interactive visualizations for decision analysis

## Features

- **MAPPO-based Training**: Multi-agent reinforcement learning with customizable hyperparameters
- **Spatial Analysis**: Regional demand prediction using Tetra Bins spatial partitioning
- **Interactive Visualizations**: HTML-based maps and charts for analyzing repositioning decisions
- **Performance Metrics**: Comprehensive tracking of rejection rates, income, idle time, and demand
- **Automated Workflow**: Batch processing from training to visualization with minimal configuration

## Get Started

### Prerequisites

Before you begin, ensure you have [uv](https://docs.astral.sh/uv/getting-started/installation/) installed on your system. uv is an extremely fast Python package installer and resolver.

### Installation

1. Clone the project:
```bash
git clone <repository-url>
cd maas-reposition
```

2. Navigate to the project directory and set up the environment:
```bash
uv sync
```

This will automatically create a virtual environment and install all required dependencies.

### Quick Start

After installation, you can immediately run the visualization tool:

```bash
uv run python result_visualize.py
```

This will generate interactive HTML reports in the `results/` directory.

## Architecture

The project follows a functional architecture optimized for data processing and visualization:

- **`main.py`**: Entry point (placeholder for training orchestration)
- **`result_visualize.py`**: Complete visualization pipeline with modular functions
  - **Data Loading**: Load zone attributes, simulation states, and order history
  - **Spatial Analysis**: Calculate supply-demand balance and empty vehicle distribution
  - **Map Generation**: Create interactive Folium maps with zone coloring and car markers
  - **Chart Generation**: Bokeh-based time series comparisons and performance charts
  - **Repositioning Algorithm**: Weighted random action selection based on regional imbalance

**Design Principles:**
- Functional separation of concerns within a single visualization module
- Configurable constants for easy customization
- Comprehensive error handling and validation
- Clear data flow from simulation outputs to visual reports

## Configuration

### Visualization Modes

The visualization system supports two operational modes configured in `result_visualize.py`:

**1. Balance Mode** (`current_city_balance`)
- Visualizes supply-demand imbalance across zones
- Shows empty vehicle locations and repositioning decisions
- Generates: `reposition_map.html`, `imbalance_area.html`, `empty_car_distribution.csv`

**2. Evaluation Mode** (`eval_city_state`)
- Focuses on demand patterns and performance metrics
- Compares before/after optimization results
- Generates: `demand_map1.html`, `demand_map2.html`, `eval_reject_rate.html`, `eval_income.html`, `eval_demands.html`

### Key Constants

Edit `result_visualize.py` to customize:

```python
# Map Configuration
DEFAULT_MAP_CENTER = [25.05103935222575, 121.53500673675588]  # Taipei
DEFAULT_ZOOM = 13
MAP_TILES = "cartodbpositron"

# Color Schemes
BALANCE_LIMITS = [-15, -10, -5, 5, 10, 15]
BALANCE_COLORS = ["#0000FF", "#0000AA", "#000055", "#550055", "#550000", "#AA0000"]

# Visualization Mode
MODE = "current_city_balance"  # or "eval_city_state"
```

## Usage

Run the visualization pipeline using one of the following methods:

**Method 1: Using uv (recommended)**
```bash
uv run python result_visualize.py
```

**Method 2: Direct Python execution**
```bash
python result_visualize.py
```

**Method 3: Running the main entry point**
```bash
uv run python main.py
```

### Workflow

The visualization pipeline performs the following steps:

1. **Load Data**: Read zone attributes, simulation states, and order history
2. **Process States**: Calculate supply-demand balance and vehicle distributions
3. **Generate Maps**: Create interactive zone-based maps with color coding
4. **Create Charts**: Generate time series comparisons for key metrics
5. **Export Results**: Save HTML reports and CSV data files to `results/`

### Viewing Results

After execution, open the HTML files in `results/` with a web browser:
- **Interactive Maps**: Zoom, pan, and click zones for detailed information
- **Time Series Charts**: Hover over data points to see exact values
- **Layer Controls**: Toggle between different map layers

## Input Data Format

### Zone Attributes CSV
Located at `data/tetra_bins/tetra_bin_attributes.csv`:

```csv
tetra_id,north_neighbor,south_neighbor,east_neighbor,west_neighbor,latitude,longitude,...
1,2,-1,5,-1,25.051,121.535,...
2,3,1,6,4,25.052,121.536,...
...
```

**Key Fields:**
- `tetra_id`: Unique zone identifier
- `*_neighbor`: Adjacent zone IDs for movement actions (-1 if no neighbor)
- `latitude`, `longitude`: Zone centroid coordinates

### Order Data CSV
Located at `data/yoxi_order.csv`:

```csv
DriverId,OrderTime,PickupLat,PickupLon,...
D001,2024-01-01 08:00:00,25.051,121.535,...
D002,2024-01-01 08:05:00,25.052,121.536,...
...
```

### Simulation State JSON
Located at `simulation_output/MyEnv/MyEnv/mappo/simu_para/run1/states/*.json`:

```json
{
  "900": {
    "time_end": "2024-01-01 15:00:00",
    "eval_city_state": [0, 25, 50, 100, ...],
    "current_city_demand": [5, 10, 8, 12, ...],
    "current_city_balance": [-3, 5, -8, 2, ...]
  }
}
```

## Output

### Visualization Reports

**Balance Mode Outputs:**
- `reposition_map.html`: Interactive map showing repositioning decisions with directional arrows
- `imbalance_area.html`: Time series chart of regional imbalance metrics
- `empty_car_distribution.csv`: Detailed empty vehicle distribution by zone

**Evaluation Mode Outputs:**
- `demand_map1.html`, `demand_map2.html`: Demand heatmaps for different time periods
- `eval_reject_rate.html`: Rejection rate comparison (before/after optimization)
- `eval_income.html`: Revenue performance comparison
- `eval_demands.html`: Total demand trends over time

### Data Files

- `current_zone_state.csv`: Complete zone state snapshot with demand, balance, and vehicle counts
- `empty_car_distribution.csv`: Empty vehicle locations mapped to zones

All CSV files can be imported into data analysis tools or used for custom reporting.

## Training Monitoring

Training metrics are logged in TensorBoard format in `simulation_output/`:

**Key Metrics:**
- `average_episode_rewards`: Mean reward per episode
- `eval_reject_rate`: Order rejection rate during evaluation
- `eval_income`: Revenue during evaluation periods
- `eval_idle_time`: Average vehicle idle time
- `policy_loss`: Policy network loss
- `value_loss`: Value network loss
- `dist_entropy`: Action distribution entropy

**Launch TensorBoard:**
```bash
tensorboard --logdir simulation_output/MyEnv/MyEnv/mappo/simu_para/run1/logs
```

## Development Tools

### Running Tests
```bash
uv run pytest
```

### Code Linting
```bash
uv run ruff check .
```

### Type Checking
```bash
uv run mypy .
```

### Code Formatting
```bash
uv run ruff format .
```

## Project Structure

```
maas-reposition/
├── README.md                    # Project documentation
├── pyproject.toml              # Python dependencies and project metadata
├── uv.lock                     # Dependency lock file
├── .gitignore                  # Git ignore rules
├── .python-version             # Python version specification
│
├── main.py                     # Main entry point (minimal)
├── result_visualize.py         # Complete visualization pipeline
│
├── data/                       # Input data directory
│   ├── yoxi_order.csv         # Historical order records
│   └── tetra_bins/            # Spatial zone definitions
│       ├── tetra_bin_attributes.csv  # Zone properties and neighbors
│       └── tetra_distances.csv       # Inter-zone distances
│
├── results/                    # Generated output directory
│   ├── reposition_map.html    # Repositioning decision map
│   ├── demand_map1.html       # Demand heatmap (time period 1)
│   ├── demand_map2.html       # Demand heatmap (time period 2)
│   ├── eval_reject_rate.html  # Rejection rate comparison chart
│   ├── eval_income.html       # Income comparison chart
│   ├── eval_demands.html      # Demand trends chart
│   ├── imbalance_area.html    # Regional imbalance chart
│   ├── empty_car_distribution.csv    # Empty vehicle distribution
│   └── current_zone_state.csv        # Zone state snapshot
│
└── simulation_output/          # Training output directory
    └── MyEnv/                 # Environment-specific results
        └── MyEnv/
            └── mappo/         # MAPPO algorithm outputs
                └── simu_para/ # Simulation parameters
                    └── run1/  # Training run 1
                        ├── logs/      # TensorBoard event files
                        │   └── */     # Metric-specific logs
                        ├── states/    # State snapshots (JSON)
                        └── txts/      # Training reports
```

## Dependencies

- **Data Processing**: `pandas` (3.0.1+), `numpy` (2.4.2+)
- **Geospatial Analysis**: `geopandas` (1.1.2+), `shapely`
- **Visualization**: `folium` (0.20.0+), `bokeh` (3.8.2+), `matplotlib` (3.10.8+)
- **Development Tools**: `pytest` (9.0.2+), `mypy` (1.19.1+), `ruff` (0.15.2+)

See `pyproject.toml` for the complete dependency list.

## Algorithm Workflow

1. **State Loading**: Read current zone states and simulation results from JSON
2. **Balance Calculation**: Compute supply-demand imbalance for each zone
3. **Action Selection**: Use weighted random selection based on neighbor balance differences
4. **Visualization**: Generate color-coded maps and directional markers
5. **Metric Aggregation**: Create time series charts comparing optimization performance
6. **Export**: Save all visualizations and data files to `results/`

## License

Please refer to the project's license file.

## Contributing

Contributions are welcome! Please submit issues or pull requests to improve the project.

## Contact

For questions or suggestions, please use the issue tracking system.
