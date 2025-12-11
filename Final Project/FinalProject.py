"""
Name: Riya Bonde
Section: CS230 - 3
Date: December 10, 2025

Final – Meteorite Analysis Project
This app explores meteorite landing data.
"""

import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import pydeck as pdk     # used in class for mapping

DATA_FILE = "Meteorite_Landings.csv"

# Load and clean the dataset
def load_and_clean(path=DATA_FILE):
    df = pd.read_csv(path)

    # Convert mass to number values
    df["mass_g"] = pd.to_numeric(df["mass (g)"], errors="coerce")
    df["mass_g"] = df["mass_g"] / 1000

    # Clean year column
    df["year_int"] = pd.to_numeric(df["year"], errors="coerce")
    df = df.dropna(subset=["year_int"])
    df["year_int"] = df["year_int"].astype(int)

    # Keep only real years within dataset range
    min_valid_year = df["year_int"].min()
    max_valid_year = df["year_int"].max()
    df = df[(df["year_int"] >= min_valid_year) & (df["year_int"] <= max_valid_year)]

    # Create decade column
    df["decade"] = (df["year_int"] // 10) * 10

    # Clean coordinates
    df = df.dropna(subset=["reclat", "reclong"])
    df = df[(df["reclat"].between(-90, 90)) & (df["reclong"].between(-180, 180))]

    return df


# Filter dataset based on sidebar inputs
def filter_data(df, min_mass=0, year_range=None, fall_types=None):
    filtered = df.copy()

    if min_mass > 0:
        filtered = filtered[filtered["mass_g"] >= min_mass]

    if year_range is not None:
        start, end = year_range
        filtered = filtered[(filtered["year_int"] >= start) &
                            (filtered["year_int"] <= end)]

    if fall_types:
        filtered = filtered[filtered["fall"].isin(fall_types)]

    return filtered


# Mass statistics
def get_mass_stats(df):
    max_m = df["mass_g"].max()
    min_m = df["mass_g"].min()
    avg_m = df["mass_g"].mean()
    return max_m, min_m, avg_m


# Pivot table by decade
def get_decade_pivot(df):
    pivot = pd.pivot_table(
        df,
        index="decade",
        columns="fall",
        values="name",
        aggfunc="count",
        fill_value=0
    ).reset_index()
    return pivot


# Summary values
def summary_dict(df):
    return {
        "Total Meteorites": len(df),
        "Fell (Observed)": int((df["fall"] == "Fell").sum()),
        "Found (Later Discovery)": int((df["fall"] == "Found").sum())
    }


# Main Streamlit Application
def main():

    st.title("Explore Meteorite Discoveries!")

    df = load_and_clean()

    # -------------------------------------------------------------
    # Keep button results on the screen (IMPORTANT FIX)
    # -------------------------------------------------------------
    if "show_heaviest" not in st.session_state:
        st.session_state.show_heaviest = False

    if "show_oldest" not in st.session_state:
        st.session_state.show_oldest = False

    # Interactive Buttons
    st.header("Choose from the options below:")

    # Button 1: Heaviest meteorite
    if st.button("Show Heaviest Meteorite"):
        st.session_state.show_heaviest = True
        st.session_state.show_oldest = False

    # Button 2: Oldest meteorite
    if st.button("Show Oldest Meteorite"):
        st.session_state.show_oldest = True
        st.session_state.show_heaviest = False

    # Display results when buttons are active
    if st.session_state.show_heaviest:
        heaviest = df.loc[df["mass_g"].idxmax()]
        st.write("**Heaviest Meteorite:**")
        st.write(heaviest)

    if st.session_state.show_oldest:
        oldest = df.loc[df["year_int"].idxmin()]
        st.write("**Oldest Meteorite:**")
        st.write(oldest)

    # Sidebar filtering
    st.sidebar.header("Filters")

    min_year = int(df["year_int"].min())
    max_year = int(df["year_int"].max())

    mass_slider = st.sidebar.slider(
        "Minimum Mass (g)",
        0.0,
        float(df["mass_g"].max()),
        1.0,
    )

    year_range = st.sidebar.slider(
        "Select Year Range",
        min_value=min_year,
        max_value=max_year,
        value=(min_year, max_year)
    )

    fall_types = list(df["fall"].unique())
    fall_selected = st.sidebar.multiselect(
        "Fall Type",
        fall_types,
        default=fall_types
    )

    filtered = filter_data(df, mass_slider, year_range, fall_selected)

    # Summary Section
    st.header("Summary")

    stats = summary_dict(filtered)
    for key, value in stats.items():
        st.write(key + ":", value)

    mmax, mmin, mavg = get_mass_stats(filtered)
    st.write("Max Mass:", mmax, "g")
    st.write("Min Mass:", mmin, "g")
    st.write("Average Mass:", round(mavg, 2), "g")

    # Chart 1: Meteorites per decade
    st.header("Meteorites per decade")

    decade_counts = (
        filtered.groupby("decade")["name"].count()
        .reset_index(name="COUNT")
    ).sort_values("decade")

    fig1, ax1 = plt.subplots()
    ax1.plot(decade_counts["decade"], decade_counts["COUNT"], marker="o")
    ax1.set_xlabel("DECADE")
    ax1.set_ylabel("NUMBER OF METEORITES")
    ax1.set_title("METEORITES PER DECADE")
    ax1.grid(True)

    st.pyplot(fig1)

    # Chart 2: Mass Histogram
    st.header("Mass Distribution")

    fig2, ax2 = plt.subplots()
    ax2.hist(filtered["mass_g"], bins=30)
    ax2.set_xlabel("MASS (G)")
    ax2.set_ylabel("FREQUENCY")
    ax2.set_title("DISTRIBUTION OF METEORITE MASSES")
    ax2.grid(True)

    st.pyplot(fig2)

    # Top 10 table
    st.header("Top 10 Heaviest Meteorites")

    top10 = filtered.sort_values("mass_g", ascending=False).head(10)

    top10_display = top10.rename(columns={
        "name": "Name",
        "year_int": "Year",
        "mass_g": "Mass (g)",
        "recclass": "Reclass",
        "fall": "Fall"
    })

    st.dataframe(top10_display[["Name", "Year", "Mass (g)", "Fall", "Reclass"]])

    # Pivot table
    st.header("Meteorite Counts By Decade & Fall Type")

    pivot = get_decade_pivot(filtered).rename(columns={"decade": "Decade"})
    st.dataframe(pivot)

    # Map
    st.header("Meteorite Landing Map")

    map_df = filtered[["name", "mass_g", "year_int", "reclat", "reclong"]].copy()
    map_df = map_df.rename(columns={"reclat": "lat", "reclong": "lon"})

    map_df["radius"] = (map_df["mass_g"].fillna(0) ** 0.5) * 3000

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_df,
        get_position=["lon", "lat"],
        get_radius="radius",
        get_fill_color=[255, 100, 0],
        pickable=True,
    )

    view_state = pdk.ViewState(latitude=0, longitude=0, zoom=1)

    deck = pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        tooltip={"text": "{name}\nYEAR: {year_int}\nMASS: {mass_g} g"},
    )

    st.pydeck_chart(deck)


# ============================================================
if __name__ == "__main__":
    main()