
import matplotlib.pyplot as plt
import os

# Create output folder automatically
os.makedirs("output", exist_ok=True)

# Project analysis results
night_orders = 29343
day_orders = 144383

night_aov = 475.08
day_aov = 575.30

night_ontime = 80.31
day_ontime = 66.58

city_names = ["Hyderabad", "Gurugram", "Mumbai", "Bengaluru"]
city_margin = [-52.14, -50.65, -9.41, -1.77]

night_refund = 2.73
day_refund = 1.83

control_orders = 0.6501
free_delivery_orders = 0.7467

# Common chart settings
plt.rcParams["figure.figsize"] = (9, 5)
plt.rcParams["font.size"] = 11


# GRAPH 1: Night vs Day Orders
plt.figure()
bars = plt.bar(
    ["Night Orders", "Day Orders"],
    [night_orders, day_orders]
)

plt.title("Night vs Day Order Comparison")
plt.ylabel("Number of Orders")
plt.bar_label(bars, fmt="%.0f", padding=3)
plt.tight_layout()
plt.savefig("output/graph1_order_comparison.png", dpi=300)
plt.show()


# GRAPH 2: Night vs Day Average Order Value
plt.figure()
bars = plt.bar(
    ["Night AOV", "Day AOV"],
    [night_aov, day_aov]
)

plt.title("Night vs Day Average Order Value")
plt.ylabel("Average Order Value (INR)")
plt.bar_label(bars, fmt="₹%.2f", padding=3)
plt.tight_layout()
plt.savefig("output/graph2_aov_comparison.png", dpi=300)
plt.show()


# GRAPH 3: On-Time Delivery Percentage
plt.figure()
bars = plt.bar(
    ["Night", "Day"],
    [night_ontime, day_ontime]
)

plt.title("Night vs Day On-Time Delivery")
plt.ylabel("On-Time Delivery (%)")
plt.ylim(0, 100)
plt.bar_label(bars, fmt="%.2f%%", padding=3)
plt.tight_layout()
plt.savefig("output/graph3_ontime_delivery.png", dpi=300)
plt.show()


# GRAPH 4: City-Wise Night Contribution Margin
plt.figure()
bars = plt.bar(city_names, city_margin)

plt.title("City-Wise Night Contribution Margin")
plt.ylabel("Contribution Margin per Order (INR)")
plt.axhline(y=0, linewidth=1)
plt.bar_label(bars, fmt="₹%.2f", padding=3)
plt.tight_layout()
plt.savefig("output/graph4_city_contribution_margin.png", dpi=300)
plt.show()


# GRAPH 5: Night vs Day Refund Rate
plt.figure()
bars = plt.bar(
    ["Night Refund Rate", "Day Refund Rate"],
    [night_refund, day_refund]
)

plt.title("Night vs Day Refund Rate")
plt.ylabel("Refund Rate (%)")
plt.bar_label(bars, fmt="%.2f%%", padding=3)
plt.tight_layout()
plt.savefig("output/graph5_refund_rate.png", dpi=300)
plt.show()


# GRAPH 6: Free Delivery Experiment
plt.figure()
bars = plt.bar(
    ["Control Group", "Free Delivery Group"],
    [control_orders, free_delivery_orders]
)

plt.title("Free Delivery Experiment Results")
plt.ylabel("Night Orders per Assigned User")
plt.bar_label(bars, fmt="%.4f", padding=3)
plt.tight_layout()
plt.savefig("output/graph6_experiment_results.png", dpi=300)
plt.show()


print("\n====================================")
print("ALL 6 GRAPHS CREATED SUCCESSFULLY")
print("Check the output folder.")
print("====================================")
