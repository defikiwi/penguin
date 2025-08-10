import os
import io
import datetime as dt
from typing import Dict, List

import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium
import folium
import altair as alt

NZ_SEASONS = {
    "Summer (Dec–Feb)": [12,1,2],
    "Autumn (Mar–May)": [3,4,5],
    "Winter (Jun–Aug)": [6,7,8],
    "Spring (Sep–Nov)": [9,10,11],
}

# ---------- Sidebar: Data input ----------
st.set_page_config(page_title="Leigh Penguin Project — Workbench", layout="wide")
st.title("Leigh Penguin Project — Trapping Data Workbench")

st.sidebar.header("Data")
csv_url = st.sidebar.text_input("CSV URL (Google Sheets 'Publish to web' CSV link)")
uploaded = st.sidebar.file_uploader("…or Upload CSV", type=["csv"])

# Column mapping to support different sheet headers
st.sidebar.subheader("Column Mapper")
colmap_defaults = {
    "Latitude": "Latitude",
    "Longitude": "Longitude",
    "Date": "Date",
    "Species": "Species",
}
colmap: Dict[str, str] = {}
for logical, default in colmap_defaults.items():
    colmap[logical] = st.sidebar.text_input(f"{logical} column", value=default)

@st.cache_data
def load_csv_from_url(url: str) -> pd.DataFrame:
    return pd.read_csv(url)

@st.cache_data
def load_csv_bytes(b: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(b))

def standardize_columns(df: pd.DataFrame, colmap: Dict[str,str]) -> pd.DataFrame:
    df = df.copy()
    # Case-insensitive mapping
    lower = {c.lower(): c for c in df.columns}
    for logical, desired in colmap.items():
        if desired not in df.columns:
            # try case-insensitive find
            key = desired.lower()
            if key in lower:
                df.rename(columns={lower[key]: desired}, inplace=True)
    # Final check
    missing = [c for c in colmap.values() if c not in df.columns]
    if missing:
        st.warning(f"Missing columns after mapping: {missing}. Use Column Mapper to match your sheet headers.")
    return df

def parse_dates(df: pd.DataFrame, date_col: str = "Date") -> pd.DataFrame:
    df = df.copy()
    if date_col in df.columns:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce", dayfirst=True)
    return df

def add_month_year_season(df: pd.DataFrame, date_col: str = "Date") -> pd.DataFrame:
    df = df.copy()
    if date_col in df.columns:
        df["Year"] = df[date_col].dt.year
        df["Month"] = df[date_col].dt.month
        df["MonthName"] = df[date_col].dt.strftime("%b %Y")
        # season label
        def season_of(m):
            for label, months in NZ_SEASONS.items():
                if pd.notnull(m) and int(m) in months:
                    return label
            return None
        df["Season"] = df["Month"].apply(season_of)
    return df

# Load data
df: pd.DataFrame | None = None
try:
    if uploaded is not None:
        df = load_csv_bytes(uploaded.read())
    elif csv_url:
        df = load_csv_from_url(csv_url)
except Exception as e:
    st.error(f"Failed to load data: {e}")

if df is None:
    st.info("Provide a CSV URL or upload a CSV to begin.")
    st.stop()

df = standardize_columns(df, colmap)
df = parse_dates(df, colmap["Date"])
df = add_month_year_season(df, colmap["Date"])

# Coerce lat/lon
for c in (colmap["Latitude"], colmap["Longitude"]):
    if c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")

# ---------- Sidebar: Filters ----------
st.sidebar.header("Filters")
species_col = colmap["Species"] if colmap["Species"] in df.columns else None
all_species = sorted([s for s in df[species_col].dropna().astype(str).unique()]) if species_col else []
default_sel = [s for s in all_species if s.lower() in {"stoat","weasel","mustelid","ferret"}] or all_species
sel_species = st.sidebar.multiselect("Species", options=all_species, default=default_sel)

# Date range
if colmap["Date"] in df.columns:
    min_date = pd.to_datetime(df[colmap["Date"]].min())
    max_date = pd.to_datetime(df[colmap["Date"]].max())
    date_range = st.sidebar.date_input("Date range", value=(min_date.date(), max_date.date()))
else:
    date_range = None

season = st.sidebar.selectbox("Season (NZ)", options=["All"] + list(NZ_SEASONS.keys()))

# Apply filters
mask = pd.Series(True, index=df.index)
if species_col and sel_species:
    mask &= df[species_col].astype(str).isin(sel_species)
if date_range and isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    mask &= df[colmap["Date"]].between(start, end)

if season != "All" and "Season" in df.columns:
    mask &= df["Season"].eq(season)

fdf = df[mask].copy()

# ---------- Layout ----------
left, right = st.columns([1.3, 1])

# Map
with left:
    st.subheader("Map")
    if fdf[[colmap["Latitude"], colmap["Longitude"]]].dropna().empty:
        st.warning("No valid coordinates to map.")
    else:
        # Color by species
        palette = alt.Scale(scheme="tableau10")
        species_colors = {}
        if species_col:
            # Altair palette for legend; map to folium via index
            sp_list = sorted(fdf[species_col].dropna().astype(str).unique())
            for i, sp in enumerate(sp_list):
                # simple color cycle
                colors = ["red","blue","green","purple","orange","darkred","lightred","beige","darkblue","darkgreen","cadetblue","darkpurple","white","pink","lightblue","lightgreen","gray","black","lightgray"]
                species_colors[sp] = colors[i % len(colors)]
        fmap = folium.Map(location=[-36.3, 174.8], zoom_start=11, control_scale=True, tiles="OpenStreetMap")
        for _, row in fdf.dropna(subset=[colmap["Latitude"], colmap["Longitude"]]).iterrows():
            lat, lon = row[colmap["Latitude"]], row[colmap["Longitude"]]
            sp = str(row[species_col]) if species_col in row and pd.notnull(row[species_col]) else "Unknown"
            color = species_colors.get(sp, "blue")
            popup_fields = ["Area","Line","TrapName","TrapType","Bait","Comments"]
            parts = [f"<b>{k}:</b> {row[k]}" for k in popup_fields if k in fdf.columns and pd.notnull(row[k])]
            date_str = row[colmap["Date"]].strftime("%Y-%m-%d") if pd.notnull(row[colmap["Date"]]) else ""
            parts.insert(0, f"<b>Date:</b> {date_str}")
            parts.insert(0, f"<b>Species:</b> {sp}")
            folium.CircleMarker(location=[lat, lon], radius=5, color=color, fill=True, fill_opacity=0.7,
                                popup=folium.Popup("<br>".join(parts), max_width=300)).add_to(fmap)
        st_folium(fmap, width=None, height=600)

# Trends
with right:
    st.subheader("Monthly trend")
    if colmap["Date"] in fdf.columns:
        fdf["YearMonth"] = fdf[colmap["Date"]].dt.to_period("M").dt.to_timestamp()
        trend = fdf.groupby("YearMonth").size().reset_index(name="Count").sort_values("YearMonth")
        if not trend.empty:
            chart = alt.Chart(trend).mark_bar().encode(
                x=alt.X("YearMonth:T", title="Month"),
                y=alt.Y("Count:Q", title="Detections"),
                tooltip=["YearMonth:T","Count:Q"]
            ).properties(height=220)
            st.altair_chart(chart, use_container_width=True)

            # Cumulative
            trend["Cumulative"] = trend["Count"].cumsum()
            cum_chart = alt.Chart(trend).mark_line(point=True).encode(
                x=alt.X("YearMonth:T", title="Month"),
                y=alt.Y("Cumulative:Q", title="Cumulative"),
                tooltip=["YearMonth:T","Cumulative:Q"]
            ).properties(height=220)
            st.subheader("Cumulative total")
            st.altair_chart(cum_chart, use_container_width=True)
        else:
            st.info("No data in the selected range.")
    else:
        st.info("Add/Map a Date column to enable trends.")

# Summary
st.subheader("Summary")
st.write(f"Total records: **{len(df):,}** | After filters: **{len(fdf):,}**")
if species_col:
    by_species = fdf[species_col].value_counts().reset_index()
    by_species.columns = ["Species","Count"]
    st.dataframe(by_species, use_container_width=True)
    
st.caption("Tip: Use the Column Mapper if your sheet headers differ.")

