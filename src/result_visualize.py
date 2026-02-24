import math
import os
import pandas as pd
import json
import random
import numpy as np

import folium
from branca.element import Figure
from folium.plugins import MeasureControl, MiniMap

import geopandas as gpd
from shapely.geometry import box
from bokeh import plotting as bokehplt

import base64

from bokeh.plotting import figure, output_file
from bokeh.models import ColumnDataSource, NumeralTickFormatter
from bokeh.resources import CDN
from bokeh.palettes import HighContrast3

# ============================================================================
# CONSTANTS AND CONFIGURATION
# ============================================================================

# Map configuration
DEFAULT_MAP_CENTER = [25.05103935222575, 121.53500673675588]
DEFAULT_ZOOM = 13
MAP_TILES = "cartodbpositron"

# Color schemes for visualization
BALANCE_LIMITS = [-15, -10, -5, 5, 10, 15]
BALANCE_COLORS = ["#0000FF", "#0000AA", "#000055", "#550055", "#550000", "#AA0000"]
BALANCE_EXTREME_COLOR = "#FF0000"

STATE_LIMITS = [0, 25, 50, 100, 200, 400]
STATE_COLORS = ["#0000FF", "#0000AA", "#000055", "#550055", "#550000", "#AA0000"]
STATE_EXTREME_COLOR = "#FF0000"

# Action directions
ACTION_DIRECTIONS = {
    "action_stay": "tetra_id",
    "action_north": "north_neighbor",
    "action_west": "west_neighbor",
    "action_south": "south_neighbor",
    "action_east": "east_neighbor",
}

# Chart colors
CHART_BAR_COLOR = "#F3AAA6"

# ============================================================================
# PATH CONFIGURATION
# ============================================================================

# Input data directories
INPUT_DATA_DIR = "data"
SIMULATION_DATA_DIR = "simulation_output"
ZONE_ATTRIBUTES_FILE = os.path.join(
    INPUT_DATA_DIR, "tetra_bins/tetra_bin_attributes.csv"
)
ORDER_DATA_FILE = os.path.join(INPUT_DATA_DIR, "yoxi_order.csv")
ACTION_IMAGES_DIR = os.path.join(
    INPUT_DATA_DIR, "action_images"
)  # For action direction images

# Output directories
OUTPUT_DIR = "results"
VISUALIZATION_OUTPUT_DIR = OUTPUT_DIR
MAP_OUTPUT_DIR = OUTPUT_DIR
CHART_OUTPUT_DIR = OUTPUT_DIR
DATA_OUTPUT_DIR = OUTPUT_DIR

# Output file paths
OUTPUT_FILES = {
    "reposition_map": os.path.join(MAP_OUTPUT_DIR, "reposition_map.html"),
    "demand_map1": os.path.join(MAP_OUTPUT_DIR, "demand_map1.html"),
    "demand_map2": os.path.join(MAP_OUTPUT_DIR, "demand_map2.html"),
    "eval_reject_rate": os.path.join(CHART_OUTPUT_DIR, "eval_reject_rate.html"),
    "eval_income": os.path.join(CHART_OUTPUT_DIR, "eval_income.html"),
    "eval_demands": os.path.join(CHART_OUTPUT_DIR, "eval_demands.html"),
    "imbalance_area": os.path.join(CHART_OUTPUT_DIR, "imbalance_area.html"),
    "empty_car_distribution": os.path.join(
        DATA_OUTPUT_DIR, "empty_car_distribution.csv"
    ),
    "current_zone_state": os.path.join(DATA_OUTPUT_DIR, "current_zone_state.csv"),
}


def ensure_output_dirs():
    """Create output directories if they don't exist."""
    dirs_to_create = [
        OUTPUT_DIR,
        VISUALIZATION_OUTPUT_DIR,
        MAP_OUTPUT_DIR,
        CHART_OUTPUT_DIR,
        DATA_OUTPUT_DIR,
    ]
    for dir_path in set(dirs_to_create):  # Use set to avoid duplicates
        os.makedirs(dir_path, exist_ok=True)


# ============================================================================
# PLOTTING FUNCTIONS
# ============================================================================


def create_interactive_bar_chart(
    data, category_column, value_column, output_path, chart_title
):
    """Create an interactive horizontal bar chart using Bokeh.

    Args:
        data: DataFrame with data to plot
        category_column: Column name for y-axis categories
        value_column: Column name for bar values
        output_path: Output file path
        chart_title: Chart title
    """
    chart = bokehplt.figure(
        y_range=data[category_column],
        width=270,
        height=200,
        title=chart_title,
        toolbar_location=None,
        tools="hover",
        tooltips="@{}:@{}".format(category_column, value_column),
    )
    chart.hbar(
        y=category_column,
        right=value_column,
        left=0,
        height=0.5,
        fill_color=CHART_BAR_COLOR,
        color=CHART_BAR_COLOR,
        source=data,
    )

    bokehplt.output_file(output_path, title=chart_title)
    bokehplt.save(chart)


# ============================================================================
# DATA LOADING AND PROCESSING
# ============================================================================


def _add_state_columns(df, state_data):
    """Add state data columns to dataframe."""
    df["current_time"] = state_data["time_end"]
    df["eval_city_state"] = state_data["eval_city_state"]
    df["eval_city_state"] = df["eval_city_state"].astype(int)
    df["current_city_demand"] = state_data.get(
        "currect_city_demand", state_data.get("current_city_demand", [])
    )
    df["current_city_demand"] = df["current_city_demand"].astype(int)
    df["current_city_balance"] = state_data.get(
        "currect_city_balence", state_data.get("current_city_balance", [])
    )
    df["current_city_balance"] = df["current_city_balance"].astype(int)
    return df


def _calculate_empty_cars(df):
    """Calculate empty car distribution with demo adjustments."""
    # Apply demo adjustments for areas with high imbalance
    high_imbalance = df["current_city_balance"] < -1
    if high_imbalance.any():
        df.loc[high_imbalance, "current_city_balance"] -= df.loc[high_imbalance].apply(
            lambda _: random.randint(2, 8), axis=1
        )

    # Scale balance and calculate empty cars
    df["current_city_balance"] = (df["current_city_balance"] * 1.5).astype(int)
    df["current_empty_car"] = df["current_city_balance"] * -1

    # Cap empty car counts at reasonable values
    df.loc[df["current_empty_car"] < -5, "current_empty_car"] = 2
    df.loc[df["current_empty_car"] < -2, "current_empty_car"] = 1
    df.loc[df["current_empty_car"] < 0, "current_empty_car"] = 0
    df["current_empty_car"] = df["current_empty_car"].astype(int)

    return df


def load_zone_attributes(file_path, current_state_data, output_path):
    """Load zone attributes and merge with current state data.

    Args:
        file_path: Path to zone attributes CSV
        current_state_data: Dictionary containing current state information
        output_path: Path to save processed data

    Returns:
        DataFrame with merged zone and state data
    """
    zone_df = pd.read_csv(file_path)
    zone_df = _add_state_columns(zone_df, current_state_data)
    zone_df = _calculate_empty_cars(zone_df)
    zone_df.to_csv(output_path, index=None)

    return zone_df


def load_state_data(state_file, key="900"):
    """Load state data from JSON file.

    Args:
        state_file: Path to state JSON file
        key: Key to extract from state data (default: "900")

    Returns:
        State data dictionary for the specified key
    """
    with open(state_file, "r") as f:
        state_data = json.load(f)
    return state_data[key]


# ============================================================================
# MAP STYLING AND VISUALIZATION
# ============================================================================


def get_style(balance, mode):
    """Get color style based on balance value and mode.

    Args:
        balance: Numeric value to determine color
        mode: Visualization mode ('current_city_balance' or 'eval_city_state')

    Returns:
        Hex color code string
    """
    if mode in ["currect_city_balence", "current_city_balance"]:
        limits = BALANCE_LIMITS
        colors = BALANCE_COLORS
        extreme_color = BALANCE_EXTREME_COLOR
    elif mode == "eval_city_state":
        limits = STATE_LIMITS
        colors = STATE_COLORS
        extreme_color = STATE_EXTREME_COLOR
    else:
        raise ValueError(f"Unknown mode: {mode}")

    for i, limit in enumerate(limits):
        if balance <= limit:
            return colors[i]
    return extreme_color


def add_zones_to_map(zone_group, zone_df, column="current_city_balance"):
    """Add colored zones to map representing geographic areas.

    Args:
        zone_group: Folium feature group to add zones to
        zone_df: DataFrame with zone data
        column: Column name to use for coloring zones
    """
    for idx in zone_df.index:
        lon_min = zone_df.loc[idx, "lon_min"]
        lon_max = zone_df.loc[idx, "lon_max"]
        lat_min = zone_df.loc[idx, "lat_min"]
        lat_max = zone_df.loc[idx, "lat_max"]
        value = zone_df.loc[idx, column]

        # Create GeoDataFrame for this block
        temp = gpd.GeoDataFrame(
            {"geometry": [box(lon_min, lat_min, lon_max, lat_max)], column: [value]},
            crs="EPSG:4326",
        )

        # Add colored polygon
        folium.GeoJson(
            temp,
            style_function=lambda x, bal=value: {
                "fillColor": get_style(bal, column),
                "color": "#000000",
                "weight": 1,
                "fillOpacity": 0.3,
            },
        ).add_to(zone_group)

        # Add value label at center
        center_lon = (lon_min + lon_max) / 2
        center_lat = (lat_min + lat_max) / 2
        folium.Marker(
            location=[center_lat, center_lon],
            icon=folium.DivIcon(
                html=f"""
                <div style="
                    font-size: 16px; 
                    font-weight: bold; 
                    text-align: center; 
                    color: white;">
                    {value:.0f}
                </div>
            """
            ),
        ).add_to(zone_group)


def add_cars_to_map(car_group, zone_df, order_df, driver_id_list):
    """Add empty car markers to map with repositioning suggestions.

    Args:
        car_group: Folium feature group to add car markers to
        zone_df: DataFrame with zone data
        order_df: DataFrame with order history
        driver_id_list: List of available driver IDs

    Returns:
        DataFrame with empty car distribution information
    """
    empty_car_df = pd.DataFrame(columns=["DriverId", "接單量", "目前位置", "建議位置"])

    for idx in zone_df.index:
        empty_car_num = zone_df.loc[idx, "current_empty_car"]

        if empty_car_num > 0:
            # Get repositioning actions for empty cars
            actions = simple_action_algorithm(
                zone_df, idx, ACTION_DIRECTIONS, empty_car_num
            )

            for i in range(empty_car_num):
                driver_id = random.choice(driver_id_list)
                order_n = len(order_df.loc[order_df["DriverId"] == driver_id])

                empty_car_df.loc[len(empty_car_df)] = [
                    driver_id,
                    order_n,
                    zone_df.loc[idx, "tetra_id"],
                    zone_df.loc[idx, ACTION_DIRECTIONS[actions[i]]],
                ]

    return empty_car_df


def popup_html(driver_id, action):
    """Generate HTML popup content for car markers.

    Args:
        driver_id: Driver identifier
        action: Action direction (e.g., 'action_stay', 'action_north')

    Returns:
        HTML string for popup content
    """
    image_path = os.path.join(ACTION_IMAGES_DIR, f"{action}.png")

    # Check if image exists, otherwise use placeholder
    if os.path.exists(image_path):
        img_base64 = base64.b64encode(open(image_path, "rb").read()).decode("utf-8")
        html_chart = f"""
            <div class="col-12" ><img src="data:image/png;base64,{img_base64}" class="img-thumbnail"></div>
            """
    else:
        html_chart = f"""
            <div class="col-12" ><p class="text-center">Action: {action}</p></div>
            """

    html_merge = f"""
        <!doctype html>
        <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Driver Info</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH" crossorigin="anonymous">
        </head>
        <body>
            <div class="container">
                <div class="row">
                    <p class="text-center">{"{}:{}".format("DriverId", driver_id)}</p>
                    {html_chart}
                </div>
            </div>
            <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js" integrity="sha384-YvpcrYf0tY3lHB60NNkmXc5s9fDVZLESaAA55NDzOxhy9GkcIdslK1eN7N6jIeHz" crossorigin="anonymous"></script>
        </body>
        </html>
    """
    return html_merge


def create_map(
    zone_df,
    output_path,
    column="current_city_balance",
    empty_car_path=None,
    order_df=None,
    driver_id_list=None,
):
    """Create an interactive Folium map with zones and optional car markers.

    Args:
        zone_df: DataFrame with zone data
        output_path: Path to save the HTML map
        column: Column to visualize ('current_city_balance' or 'eval_city_state')
        empty_car_path: Optional path to save empty car distribution CSV
        order_df: Optional DataFrame with order data (required if showing cars)
        driver_id_list: Optional list of driver IDs (required if showing cars)
    """
    fig = Figure(height=1000, width=750)
    plot_object = folium.Map(
        location=DEFAULT_MAP_CENTER,
        tiles=MAP_TILES,
        zoom_start=DEFAULT_ZOOM,
    )
    fig.add_child(plot_object)

    # Add zone layer
    zone_group = folium.FeatureGroup(name="區塊範圍", show=True).add_to(plot_object)
    add_zones_to_map(zone_group, zone_df, column)

    # Add empty car layer if balance mode
    if column in ["currect_city_balence", "current_city_balance"] and empty_car_path:
        if order_df is None or driver_id_list is None:
            raise ValueError("order_df and driver_id_list required for showing cars")
        car_group = folium.FeatureGroup(name="空車位置", show=True).add_to(plot_object)
        empty_car_df = add_cars_to_map(car_group, zone_df, order_df, driver_id_list)
        empty_car_df.to_csv(empty_car_path, index=None)

    folium.LayerControl().add_to(plot_object)
    plot_object.add_child(MeasureControl())
    plot_object.add_child(MiniMap())
    plot_object.save(output_path)


# ============================================================================
# REPOSITIONING ALGORITHM
# ============================================================================


def simple_action_algorithm(zone_df, zone_idx, actions_dict, num_empty_cars):
    """Determine repositioning actions for empty cars using weighted random selection.

    Args:
        zone_df: DataFrame with zone data
        zone_idx: Index of current zone
        actions_dict: Dictionary mapping action names to neighbor columns
        num_empty_cars: Number of empty cars to reposition

    Returns:
        Array of action names for each empty car
    """
    zone_balance = zone_df.loc[zone_idx, "current_city_balance"]

    # If local balance is positive enough, keep all cars here
    if zone_balance > num_empty_cars:
        return [list(actions_dict.keys())[0] for _ in range(num_empty_cars)]

    # Calculate weights based on neighbor balance differences
    weights = []
    for action, neighbor_col in actions_dict.items():
        if neighbor_col == "tetra_id":
            # Stay action has zero weight by default
            weights.append(0)
        else:
            neighbor_id = zone_df.loc[zone_idx, neighbor_col]
            if np.isnan(neighbor_id):
                # No neighbor in this direction
                weights.append(-9999)
            else:
                # Find neighbor's balance
                neighbor_row = zone_df.loc[zone_df["tetra_id"] == neighbor_id]
                assert len(neighbor_row) == 1
                neighbor_balance = neighbor_row.iloc[0]["current_city_balance"]
                # Weight based on balance difference (favor areas with higher demand)
                weights.append(max(neighbor_balance - zone_balance - 2, 0))

    # Normalize weights to probabilities
    weight_min = np.min(weights)
    weights = [w - weight_min for w in weights]

    # Ensure at least one non-zero weight
    if np.min(weights) == np.max(weights):
        weights[0] += 1

    weight_sum = np.sum(weights)
    weights = [w / weight_sum for w in weights]

    # Randomly select actions based on weights
    actions = np.random.choice(
        list(actions_dict.keys()), size=num_empty_cars, p=weights
    )
    return actions


# ============================================================================
# TIME SERIES VISUALIZATION
# ============================================================================


def generate_bokeh_chart(comparison_data, chart_title, column_name, output_path):
    """Generate time series comparison chart using Bokeh.

    Args:
        comparison_data: List of DataFrames to compare (typically before/after optimization)
        chart_title: Chart title to display
        column_name: Column name to plot on y-axis
        output_path: Path to save HTML output
    """
    # Find time range across all dataframes
    min_time, max_time = None, None
    min_y_value, max_y_value = float("inf"), float("-inf")

    for df in comparison_data:
        df["time_end"] = pd.to_datetime(df["time_end"])
        current_min = df["time_end"].min()
        current_max = df["time_end"].max()
        max_y_value = max(max_y_value, df[column_name].max())
        min_y_value = min(min_y_value, df[column_name].min())

        if min_time is None or current_min < min_time:
            min_time = current_min
        if max_time is None or current_max > max_time:
            max_time = current_max

    # Convert to timestamps
    if min_time and max_time:
        timestamp_start = min_time.timestamp() * 1e3
        timestamp_end = max_time.timestamp() * 1e3
    else:
        timestamp_start, timestamp_end = None, None

    # Adjust y-axis range with padding
    if column_name in ["eval_reject_rate"]:
        max_y_value = math.ceil(max_y_value * 100 * 1.1) / 100
        min_y_value = math.floor(min_y_value * 100 * 0.9) / 100
    else:
        max_y_value = math.ceil(max_y_value * 1.1)
        min_y_value = math.floor(min_y_value * 0.9)

    # Create figure
    chart = figure(
        width=400,
        height=180,
        x_axis_type="datetime",
        x_range=(
            (timestamp_start, timestamp_end)
            if timestamp_start and timestamp_end
            else None
        ),
        y_range=(min_y_value, max_y_value),
        tools="hover",
        tooltips=[
            ("時間", "@time_end{%F %T}"),
            (
                chart_title,
                f"@{column_name}{{0.00%}}"
                if "eval_reject_rate" in column_name
                else f"@{column_name}{{0.00}}",
            ),
        ],
    )
    chart.hover.formatters = {"@time_end": "datetime"}

    # Add line for each dataframe
    series_labels = ["未優化", "深度部署"]
    for i, df in enumerate(comparison_data):
        data_source = ColumnDataSource(
            {"time_end": df["time_end"], column_name: df[column_name]}
        )
        chart.line(
            "time_end",
            column_name,
            source=data_source,
            legend_label=series_labels[i] if i < len(series_labels) else f"Series {i}",
            line_width=2,
            line_color=HighContrast3[:2][i],
        )

    # Format axes
    if column_name in ["eval_reject_rate"]:
        chart.yaxis.formatter = NumeralTickFormatter(format="0,0%")
        chart.yaxis.axis_label = f"{chart_title} (%)"
    else:
        chart.yaxis.formatter = NumeralTickFormatter(format="0,0")
        chart.yaxis.axis_label = chart_title

    # Configure legend
    legend = chart.legend[0]
    legend.click_policy = "mute"
    legend.orientation = "horizontal"
    chart.add_layout(legend, "above")

    # Save output
    output_file(output_path)
    bokehplt.save(chart, output_path, resources=CDN)


# ============================================================================
# MAIN EXECUTION
# ============================================================================


def process_balance_mode(
    order_df, driver_id_list, zone_attributes_file, simulation_dir
):
    """Process and visualize current city balance mode (repositioning view).

    Args:
        order_df: DataFrame with order data
        driver_id_list: List of driver IDs
        zone_attributes_file: Path to zone attributes
        simulation_dir: Directory containing simulation output data
    """
    ensure_output_dirs()

    state_files = [os.path.join(simulation_dir, "run1/states/0.json")]
    output_maps = [OUTPUT_FILES["reposition_map"]]
    empty_car_path = OUTPUT_FILES["empty_car_distribution"]

    # Generate maps
    for state_file, output_map in zip(state_files, output_maps):
        current_state_data = load_state_data(state_file)
        zone_df = load_zone_attributes(
            zone_attributes_file,
            current_state_data,
            OUTPUT_FILES["current_zone_state"],
        )
        create_map(
            zone_df,
            output_map,
            "current_city_balance",
            empty_car_path,
            order_df,
            driver_id_list,
        )

    # Generate top 5 imbalance chart
    imbalance_top5_df = (
        zone_df.sort_values(
            by="current_city_balance", ascending=False, ignore_index=True
        )
        .head(5)
        .sort_values(by="current_city_balance", ignore_index=True)
    )

    imbalance_top5_df["tetra_id"] = imbalance_top5_df["tetra_id"].apply(
        lambda x: f"區域{int(x)}"
    )

    create_interactive_bar_chart(
        imbalance_top5_df,
        category_column="tetra_id",
        value_column="current_city_balance",
        output_path=OUTPUT_FILES["imbalance_area"],
        chart_title=None,
    )


def process_eval_mode(zone_attributes_file, simulation_dir):
    """Process and visualize evaluation city state mode (demand analysis).

    Args:
        zone_attributes_file: Path to zone attributes
        simulation_dir: Directory containing simulation output data
    """
    ensure_output_dirs()

    state_files = [
        os.path.join(simulation_dir, "run1/states/0.json"),
        os.path.join(simulation_dir, "run1/states/36.json"),
    ]

    # Generate demand maps
    output_maps = [OUTPUT_FILES["demand_map1"], OUTPUT_FILES["demand_map2"]]
    for state_file, output_map in zip(state_files, output_maps):
        current_state_data = load_state_data(state_file)
        zone_df = load_zone_attributes(
            zone_attributes_file,
            current_state_data,
            OUTPUT_FILES["current_zone_state"],
        )
        create_map(zone_df, output_map, "eval_city_state", None, None, None)

    # Generate comparison charts
    output_charts = [
        OUTPUT_FILES["eval_reject_rate"],
        OUTPUT_FILES["eval_income"],
        OUTPUT_FILES["eval_demands"],
    ]

    # Load time series data from both optimization scenarios
    comparison_data = []
    for state_file in state_files:
        with open(state_file, "r") as f:
            state_data = json.load(f)
        comparison_data.append(
            pd.DataFrame(
                [
                    {
                        "eval_reject_rate": item["eval_reject_rate"],
                        "eval_income": item["eval_income"],
                        "eval_demands": item["eval_demands"],
                        "time_end": item["time_end"],
                    }
                    for item in state_data.values()
                ]
            )
        )

    # Generate three comparison charts
    generate_bokeh_chart(
        comparison_data,
        column_name="eval_reject_rate",
        chart_title="派單失敗比例",
        output_path=output_charts[0],
    )
    generate_bokeh_chart(
        comparison_data,
        column_name="eval_income",
        chart_title="司機總收入",
        output_path=output_charts[1],
    )
    generate_bokeh_chart(
        comparison_data,
        column_name="eval_demands",
        chart_title="未滿足之需求量",
        output_path=output_charts[2],
    )


if __name__ == "__main__":
    # ========================================================================
    # MAIN CONFIGURATION
    # ========================================================================

    # Visualization mode: "current_city_balance" or "eval_city_state"
    MODE = "current_city_balance"

    # Set simulation data directory
    SIMULATION_DIR = "simulation_output/MyEnv/MyEnv/mappo/simu_para"

    # ========================================================================
    # RUN VISUALIZATION
    # ========================================================================

    if MODE in ["currect_city_balence", "current_city_balance"]:
        # Load order data for balance mode
        order_df = pd.read_csv(ORDER_DATA_FILE)
        driver_id_list = list(set(order_df["DriverId"]))

        print("Running Balance Mode Visualization...")
        print(f"   Input data: {SIMULATION_DIR}")
        print(f"   Output dir: {OUTPUT_DIR}/")
        process_balance_mode(
            order_df, driver_id_list, ZONE_ATTRIBUTES_FILE, SIMULATION_DIR
        )
        print(
            "Generated: reposition_map.html, imbalance_area.html, empty_car_distribution.csv"
        )

    elif MODE == "eval_city_state":
        print("Running Evaluation Mode Visualization...")
        print(f"   Input data: {SIMULATION_DIR}")
        print(f"   Output dir: {OUTPUT_DIR}/")
        process_eval_mode(ZONE_ATTRIBUTES_FILE, SIMULATION_DIR)
        print("Generated: demand_map1.html, demand_map2.html")
        print("Generated: eval_reject_rate.html, eval_income.html, eval_demands.html")

    else:
        raise ValueError(
            f"Unknown MODE: {MODE}. Use 'current_city_balance' or 'eval_city_state'"
        )
