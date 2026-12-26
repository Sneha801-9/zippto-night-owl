import pandas as pd
import json
from pathlib import Path

# ============================================================
# ZIPTO NIGHT OWL - COMPLETE ANALYSIS (ALL 12 QUESTIONS)
# ============================================================

BASE_DIR = Path(__file__).resolve().parent


# -------------------- HELPER FUNCTIONS --------------------

def read_csv_file(filename):
    path = BASE_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Missing file: {filename}. "
            "Keep all CSV and JSON files in the project folder."
        )

    return pd.read_csv(path)


def clean_text(series):
    return series.astype("string").str.strip()


def normalize_city(series):

    city_map = {
        "bangalore": "Bengaluru",
        "bengaluru": "Bengaluru",
        "blr": "Bengaluru",
        "bombay": "Mumbai",
        "mumbai": "Mumbai",
        "gurgaon": "Gurugram",
        "gurugram": "Gurugram",
        "hyd": "Hyderabad",
        "hyderabad": "Hyderabad"
    }

    return clean_text(series).str.lower().map(city_map)


def parse_timestamp_as_ist(value):

    if pd.isna(value):
        return pd.NaT

    ts = pd.Timestamp(value)

    if ts.tzinfo is None:
        return ts.tz_localize("Asia/Kolkata")

    return ts.tz_convert("Asia/Kolkata")


def original_id_from_refund(series):

    return (
        series.astype(str)
        .str.strip()
        .str.replace(r"-R$", "", regex=True)
    )


# -------------------- LOAD DATA --------------------

orders = read_csv_file("orders.csv")
stores = read_csv_file("stores.csv")
rider_cost = read_csv_file("cost_rider_by_hour.csv")
experiment = read_csv_file("experiment_assignment.csv")

with open(BASE_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
    cost_sheet = json.load(f)


# -------------------- CHECK REQUIRED COLUMNS --------------------

required_order_columns = {
    "order_id", "customer_id", "store_id", "city",
    "created_at", "status", "gmv", "discount",
    "delivery_fee", "promised_minutes",
    "delivered_minutes", "is_test"
}

missing = required_order_columns - set(orders.columns)

if missing:
    raise ValueError(
        f"orders.csv is missing columns: {sorted(missing)}"
    )


required_store_columns = {
    "store_id", "city", "night_enabled"
}

missing_store = required_store_columns - set(stores.columns)

if missing_store:
    raise ValueError(
        f"stores.csv is missing columns: {sorted(missing_store)}"
    )


required_rider_columns = {
    "hour", "rider_cost_per_order"
}

missing_rider = required_rider_columns - set(rider_cost.columns)

if missing_rider:
    raise ValueError(
        f"cost_rider_by_hour.csv is missing columns: "
        f"{sorted(missing_rider)}"
    )


# Convert rider cost columns to numeric values.

rider_cost["hour"] = pd.to_numeric(
    rider_cost["hour"], errors="coerce"
)

rider_cost["rider_cost_per_order"] = pd.to_numeric(
    rider_cost["rider_cost_per_order"], errors="coerce"
)


# -------------------- CLEAN ORDER DATA --------------------

orders["order_id"] = clean_text(orders["order_id"])

orders["status_clean"] = (
    clean_text(orders["status"]).str.upper()
)

orders["is_test"] = (
    orders["is_test"]
    .astype(str)
    .str.strip()
    .str.lower()
    .map({
        "true": True,
        "false": False,
        "1": True,
        "0": False
    })
)

numeric_columns = [
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes"
]

for col in numeric_columns:
    orders[col] = pd.to_numeric(
        orders[col], errors="coerce"
    )


orders["created_at_ist"] = (
    orders["created_at"].apply(parse_timestamp_as_ist)
)

orders["city_clean"] = normalize_city(orders["city"])


LAUNCH_DATE = pd.Timestamp(
    "2026-09-28 00:00:00",
    tz="Asia/Kolkata"
)


# -------------------- REMOVE DUPLICATES --------------------

raw_exact_duplicates = int(
    orders.duplicated().sum()
)

orders_no_exact_duplicates = (
    orders.drop_duplicates().copy()
)


# Remove test orders.

valid_non_test = orders_no_exact_duplicates[
    orders_no_exact_duplicates["is_test"].eq(False)
].copy()


# Select delivered orders only.

delivered_all = valid_non_test[
    valid_non_test["status_clean"].eq("DELIVERED")
].copy()


# Keep only one delivered record per order ID.

delivered_all = (
    delivered_all
    .sort_values(
        ["order_id", "created_at_ist"],
        na_position="last"
    )
    .drop_duplicates(
        subset=["order_id"],
        keep="first"
    )
)


# IMPORTANT:
# Create hour, date and period BEFORE refund matching.

delivered_all["hour"] = (
    delivered_all["created_at_ist"].dt.hour
)

delivered_all["order_date"] = (
    delivered_all["created_at_ist"].dt.date
)

delivered_all["period"] = delivered_all["hour"].apply(
    lambda h: "Night"
    if pd.notna(h) and 0 <= h < 4
    else "Day"
)


# -------------------- FILTER SINCE LAUNCH --------------------

delivered_since_launch = delivered_all[
    delivered_all["created_at_ist"].ge(LAUNCH_DATE)
].copy()


delivered_since_launch["hour"] = (
    delivered_since_launch["created_at_ist"].dt.hour
)

delivered_since_launch["order_date"] = (
    delivered_since_launch["created_at_ist"].dt.date
)

delivered_since_launch["period"] = (
    delivered_since_launch["hour"].apply(
        lambda h: "Night" if 0 <= h < 4 else "Day"
    )
)


# -------------------- MATCH REFUND RECORDS --------------------

refunds = orders_no_exact_duplicates[
    orders_no_exact_duplicates["is_test"].eq(False)
    & orders_no_exact_duplicates["status_clean"].eq("REFUNDED")
].copy()


refunds["original_order_id"] = (
    original_id_from_refund(refunds["order_id"])
)


# Original delivered-order lookup.

original_lookup = delivered_all[
    [
        "order_id",
        "city_clean",
        "created_at_ist",
        "hour",
        "period"
    ]
].drop_duplicates("order_id")


# Select only the required refund columns.

refunds_for_matching = refunds[
    [
        "order_id",
        "original_order_id",
        "gmv"
    ]
].copy()


# Match refund records with original orders.

refunds_linked_all = refunds_for_matching.merge(
    original_lookup,
    left_on="original_order_id",
    right_on="order_id",
    how="inner",
    suffixes=("_refund", "_original")
)


# Keep refunds whose original orders were placed since launch.

refunds_since_launch = refunds_linked_all[
    refunds_linked_all["created_at_ist"].ge(LAUNCH_DATE)
].copy()


print("\n================================================")
print("ZIPTO NIGHT OWL - DATA CHECK")
print("================================================")

print("Raw order rows:", len(orders))

print(
    "Exact duplicate rows:",
    raw_exact_duplicates
)

print(
    "Valid delivered orders:",
    len(delivered_all)
)

print(
    "Delivered orders since launch:",
    len(delivered_since_launch)
)

print(
    "Matched refund records:",
    len(refunds_linked_all)
)


# ============================================================
# QUESTION 1
# ============================================================

q1_duplicate_ids = int(
    valid_non_test[
        valid_non_test["status_clean"].eq("DELIVERED")
    ]["order_id"].duplicated().sum()
)


print("\n========== QUESTION 1 ==========")

print(
    "Duplicate delivered order IDs removed:",
    q1_duplicate_ids
)

print(
    "Total valid delivered orders:",
    len(delivered_all)
)


# ============================================================
# QUESTION 2
# NET GMV BY CITY
# ============================================================

delivered_gmv_city = (
    delivered_since_launch
    .groupby("city_clean")["gmv"]
    .sum()
)

refund_gmv_city = (
    refunds_since_launch
    .groupby("city_clean")["gmv"]
    .sum()
)

net_gmv_city = (
    delivered_gmv_city
    .add(refund_gmv_city, fill_value=0)
    .sort_values(ascending=False)
)


print("\n========== QUESTION 2 ==========")

print("NET GMV BY CITY SINCE LAUNCH")

print(net_gmv_city.round(2))

if not net_gmv_city.empty:
    print(
        "Highest net GMV city:",
        net_gmv_city.index[0]
    )


# ============================================================
# QUESTION 3
# NIGHT ORDER PERCENTAGE
# ============================================================

night_data = delivered_since_launch[
    delivered_since_launch["period"].eq("Night")
]

day_data = delivered_since_launch[
    delivered_since_launch["period"].eq("Day")
]


total_since_launch = len(delivered_since_launch)

night_share = (
    len(night_data) / total_since_launch * 100
    if total_since_launch > 0
    else 0
)


print("\n========== QUESTION 3 ==========")

print(
    "Total delivered orders since launch:",
    total_since_launch
)

print("Night orders:", len(night_data))

print(
    "Night order percentage:",
    round(night_share, 2),
    "%"
)


# ============================================================
# QUESTION 4
# AVERAGE ORDER VALUE
# ============================================================

night_aov = (
    night_data["gmv"].mean()
    if len(night_data) > 0
    else 0
)

day_aov = (
    day_data["gmv"].mean()
    if len(day_data) > 0
    else 0
)


print("\n========== QUESTION 4 ==========")

print("Night orders:", len(night_data))

print("Day orders:", len(day_data))

print(
    "Night AOV: Rs.",
    round(night_aov, 2)
)

print(
    "Day AOV: Rs.",
    round(day_aov, 2)
)


# ============================================================
# QUESTION 5
# ON-TIME DELIVERY PERCENTAGE
# ============================================================

q5_data = delivered_since_launch.copy()


q5_known = q5_data[
    q5_data["delivered_minutes"].notna()
    & q5_data["promised_minutes"].notna()
].copy()


q5_known["on_time"] = (
    q5_known["delivered_minutes"]
    <= q5_known["promised_minutes"]
)


q5_results = (
    q5_known.groupby("period")["on_time"].mean() * 100
)


print("\n========== QUESTION 5 ==========")

for period in ["Night", "Day"]:

    value = q5_results.get(
        period,
        float("nan")
    )

    denominator = int(
        (q5_known["period"] == period).sum()
    )

    print(
        f"{period} on-time percentage: {value:.2f}% "
        f"(valid records: {denominator})"
    )


print(
    "Records excluded due to missing delivery/promised time:",
    len(q5_data) - len(q5_known)
)


# ============================================================
# QUESTION 6
# CONTRIBUTION MARGIN PER ORDER
# ============================================================

gross_margin = float(
    cost_sheet["gross_margin_on_goods"]
)

packaging_cost = float(
    cost_sheet["packaging_cost_per_order"]
)

night_store_cost = float(
    cost_sheet["night_store_cost_per_store_per_night_inr"]
)


# Merge orders with store information.

q6_data = delivered_since_launch.merge(
    stores[
        ["store_id", "night_enabled", "city"]
    ],
    on="store_id",
    how="left",
    suffixes=("", "_store")
)


# Merge rider costs using hour.

q6_data = q6_data.merge(
    rider_cost,
    on="hour",
    how="left"
)


# Check rider cost column.

if "rider_cost_per_order" not in q6_data.columns:

    raise ValueError(
        "rider_cost_per_order column is missing "
        "from cost_rider_by_hour.csv"
    )


# Check for missing rider costs.

if q6_data["rider_cost_per_order"].isna().any():

    missing_hours = sorted(
        q6_data.loc[
            q6_data["rider_cost_per_order"].isna(),
            "hour"
        ].dropna().unique().tolist()
    )

    raise ValueError(
        "Rider cost is missing for some hours. "
        f"Check cost_rider_by_hour.csv. "
        f"Missing hours: {missing_hours}"
    )


# Calculate net revenue.

q6_data["net_revenue"] = (
    gross_margin
    * (
        q6_data["gmv"]
        - q6_data["discount"].fillna(0)
    )
    + q6_data["delivery_fee"].fillna(0)
)


# Calculate variable contribution.

q6_data["variable_contribution"] = (
    q6_data["net_revenue"]
    - q6_data["rider_cost_per_order"]
    - packaging_cost
)


# Convert night_enabled into Boolean values.

q6_data["night_enabled"] = (
    q6_data["night_enabled"]
    .astype(str)
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes"])
)


# Determine calendar dates from launch until last observed date.

if len(delivered_since_launch) > 0:

    last_date = (
        delivered_since_launch["created_at_ist"]
        .max()
        .date()
    )

else:

    last_date = LAUNCH_DATE.date()


all_dates = pd.date_range(
    start=LAUNCH_DATE.date(),
    end=last_date,
    freq="D"
).date


# Get night-enabled stores.

night_enabled_stores = stores[
    stores["night_enabled"]
    .astype(str)
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes"])
][
    ["store_id", "city"]
].drop_duplicates("store_id").copy()


night_enabled_stores["city_clean"] = (
    normalize_city(night_enabled_stores["city"])
)


night_enabled_stores = (
    night_enabled_stores.dropna(subset=["city_clean"])
)


# Create all store-night combinations.
# This includes nights with zero orders.

store_nights = night_enabled_stores.assign(
    _key=1
).merge(
    pd.DataFrame({
        "order_date": list(all_dates),
        "_key": 1
    }),
    on="_key"
).drop(columns="_key")


# Count night orders for each store and date.

night_order_counts = (
    q6_data[
        q6_data["period"].eq("Night")
        & q6_data["night_enabled"]
    ]
    .groupby(["store_id", "order_date"])
    .size()
    .rename("night_orders")
    .reset_index()
)


store_nights = store_nights.merge(
    night_order_counts,
    on=["store_id", "order_date"],
    how="left"
)


store_nights["night_orders"] = (
    store_nights["night_orders"]
    .fillna(0)
    .astype(int)
)


# Fixed cost for every night-enabled store-night.

store_nights["fixed_cost"] = night_store_cost


# Calculate total night variable contribution.

night_order_variable_total = q6_data.loc[
    q6_data["period"].eq("Night"),
    "variable_contribution"
].sum()


# Calculate total fixed night-store cost.

night_fixed_total = store_nights["fixed_cost"].sum()


night_order_count = len(night_data)


# Night contribution margin per order.

night_cm_per_order = (
    (
        night_order_variable_total
        - night_fixed_total
    ) / night_order_count
    if night_order_count > 0
    else 0
)


# Day contribution margin per order.

day_cm_per_order = (
    q6_data.loc[
        q6_data["period"].eq("Day"),
        "variable_contribution"
    ].mean()
    if len(day_data) > 0
    else 0
)


print("\n========== QUESTION 6 ==========")

print(
    "Day contribution margin per order: Rs.",
    round(day_cm_per_order, 2)
)

print(
    "Night contribution margin per order: Rs.",
    round(night_cm_per_order, 2)
)

print(
    "Night-enabled stores:",
    len(night_enabled_stores)
)

print(
    "Calendar nights included:",
    len(all_dates)
)

print(
    "Total night store fixed cost: Rs.",
    round(night_fixed_total, 2)
)

print(
    "Store-nights with zero orders:",
    int((store_nights["night_orders"] == 0).sum())
)


# ============================================================
# QUESTION 7
# CITY WITH MOST NEGATIVE NIGHT CONTRIBUTION
# ============================================================

night_city_variable = (
    q6_data[
        q6_data["period"].eq("Night")
    ]
    .groupby("city_clean")["variable_contribution"]
    .sum()
)


night_city_orders = (
    q6_data[
        q6_data["period"].eq("Night")
    ]
    .groupby("city_clean")["order_id"]
    .nunique()
)


city_fixed_cost = (
    store_nights
    .groupby("city_clean")["fixed_cost"]
    .sum()
)


city_night_cm = (
    (
        night_city_variable - city_fixed_cost
    )
    .div(night_city_orders)
    .dropna()
    .sort_values()
)


print("\n========== QUESTION 7 ==========")

print(
    "CITY-WISE NIGHT CONTRIBUTION MARGIN PER NIGHT ORDER"
)

print(city_night_cm.round(2))


if not city_night_cm.empty:

    print(
        "City with most negative night contribution margin:",
        city_night_cm.index[0]
    )

    print(
        "Lowest night contribution margin: Rs.",
        round(city_night_cm.iloc[0], 2)
    )


# ============================================================
# QUESTION 8
# NIGHT REPEAT RATE
# ============================================================

night_customer_counts = (
    night_data
    .groupby("customer_id")["order_id"]
    .nunique()
)


customers_with_night = len(night_customer_counts)

repeat_night_customers = int(
    (night_customer_counts >= 2).sum()
)


repeat_rate = (
    repeat_night_customers
    / customers_with_night * 100
    if customers_with_night > 0
    else 0
)


print("\n========== QUESTION 8 ==========")

print(
    "Customers with at least one night order:",
    customers_with_night
)

print(
    "Customers with 2 or more night orders:",
    repeat_night_customers
)

print(
    "Night repeat rate:",
    round(repeat_rate, 2),
    "%"
)


# ============================================================
# QUESTION 9
# REFUND RATE
# ============================================================

original_gmv_period = (
    delivered_since_launch
    .groupby("period")["gmv"]
    .sum()
)


refunded_gmv_period = (
    refunds_since_launch
    .groupby("period")["gmv"]
    .sum()
    .abs()
)


refund_rate = (
    refunded_gmv_period
    / original_gmv_period * 100
).replace(
    [float("inf"), -float("inf")],
    pd.NA
)


print("\n========== QUESTION 9 ==========")

print("Original delivered GMV by period:")

print(original_gmv_period.round(2))


print("Refunded GMV by original order period:")

print(refunded_gmv_period.round(2))


print("Refund rate:")

print(
    refund_rate.round(2).astype("string") + " %"
)


# ============================================================
# QUESTION 10
# DUPLICATE ROWS REMOVED
# ============================================================

print("\n========== QUESTION 10 ==========")

print("Original raw rows:", len(orders))

print(
    "Rows after removing exact duplicates:",
    len(orders_no_exact_duplicates)
)

print(
    "Exact duplicate order rows removed:",
    raw_exact_duplicates
)

print(
    "Repeated delivered order IDs removed:",
    q1_duplicate_ids
)


# ============================================================
# QUESTION 11
# UTC TIMESTAMP ROWS
# ============================================================

timestamp_text = clean_text(orders["created_at"])

utc_pattern = r"(Z|[+]00:00|[+]0000)$"

utc_rows = int(
    timestamp_text.str.contains(
        utc_pattern,
        case=False,
        regex=True,
        na=False
    ).sum()
)


print("\n========== QUESTION 11 ==========")

print("Total raw rows:", len(orders))

print(
    "Rows with explicitly UTC-stamped timestamps:",
    utc_rows
)

print(
    "Rows without explicit UTC notation:",
    len(orders) - utc_rows
)


# ============================================================
# QUESTION 12
# EXPERIMENT ANALYSIS
# ============================================================

required_exp_columns = {
    "customer_id",
    "experiment_group",
    "assigned_at"
}


missing_exp = (
    required_exp_columns - set(experiment.columns)
)


if missing_exp:

    raise ValueError(
        "experiment_assignment.csv is missing columns: "
        f"{sorted(missing_exp)}"
    )


experiment["customer_id"] = clean_text(
    experiment["customer_id"]
)


experiment["experiment_group"] = (
    clean_text(experiment["experiment_group"])
    .str.lower()
)


experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"],
    errors="coerce"
)


experiment = experiment[
    experiment["assigned_at"].ge(
        pd.Timestamp("2026-09-28")
    )
].drop_duplicates(
    subset=["customer_id"],
    keep="first"
).copy()


# Count assigned users in each group.

group_users = (
    experiment
    .groupby("experiment_group")["customer_id"]
    .nunique()
)


# Count night orders per customer.

night_orders_by_customer = (
    night_data
    .groupby("customer_id")["order_id"]
    .nunique()
    .rename("night_orders")
    .reset_index()
)


# Match experiment users with their night orders.

experiment_results = experiment.merge(
    night_orders_by_customer,
    on="customer_id",
    how="left"
)


experiment_results["night_orders"] = (
    experiment_results["night_orders"].fillna(0)
)


# Calculate night orders by experiment group.

group_night_orders = (
    experiment_results
    .groupby("experiment_group")["night_orders"]
    .sum()
)


# Calculate average night orders per assigned user.

orders_per_user = (
    group_night_orders / group_users
)


control_rate = float(
    orders_per_user.get("control", 0)
)


free_delivery_rate = float(
    orders_per_user.get("free_delivery", 0)
)


# Calculate percentage lift.

lift = (
    (
        free_delivery_rate - control_rate
    ) / control_rate * 100
    if control_rate > 0
    else 0
)


print("\n========== QUESTION 12 ==========")

print("Assigned users by group:")

print(group_users)


print("Night orders by group:")

print(group_night_orders)


print("Night orders per assigned user:")

print(orders_per_user.round(4))


print(
    "Free-delivery lift over control:",
    round(lift, 2),
    "%"
)


# ============================================================
# FINAL MESSAGE
# ============================================================

print("\n================================================")

print("ANALYSIS FINISHED")

print("ALL 12 QUESTIONS HAVE BEEN PROCESSED")

print("================================================")