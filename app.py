# 3.1 Import libraries
import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px

# 3.2 page configuration
st.set_page_config(
    page_title="US Population Dashboard",
    page_icon="🏂",
    layout="wide",
    initial_sidebar_state="expanded",
)

#  dark theme to match the app
alt.themes.enable("dark")

# temporary title 
st.title(" US Population Dashboard")
st.write("Step 1 complete: imports + page config loaded.")

# 3.3 Load data
# 3.3 Load data
from pathlib import Path

DATA_PATH = "data/us-population-2010-2019-reshaped.csv"

if not Path(DATA_PATH).exists():
    st.error("CSV not found at 'data/us-population-2010-2019-reshaped.csv'. Create the 'data' folder and add the file.")
    st.stop()

@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["year"] = df["year"].astype(int)
    df["population"] = df["population"].astype(int)
    return df

df_reshaped = load_data(DATA_PATH)
st.caption(f"Loaded {len(df_reshaped):,} rows • Years {df_reshaped['year'].min()}–{df_reshaped['year'].max()} • "
           f"States {df_reshaped['states'].nunique()}")


# 3.4 Sidebar: app title, year picker, and color theme
with st.sidebar:
    st.title("🏂 US Population Dashboard")

    # Most recent year first (like the blog)
    year_list = list(df_reshaped["year"].unique())[::-1]

    # Default to the last item so 2010 shows (matching the blog);
    # change index=0 if you prefer the most recent year by default.
    selected_year = st.selectbox("Select a year", year_list, index=len(year_list)-1)

    color_theme_list = [
        "blues", "cividis", "greens", "inferno", "magma",
        "plasma", "reds", "rainbow", "turbo", "viridis"
    ]
    selected_color_theme = st.selectbox("Select a color theme", color_theme_list)

# Filter the dataframe for the chosen year (and a sorted copy for the Top States table later)
df_selected_year = df_reshaped[df_reshaped["year"] == selected_year]
df_selected_year_sorted = df_selected_year.sort_values(by="population", ascending=False)

#  preview 
st.caption(f"Showing data for **{selected_year}** • Color theme: **{selected_color_theme}**")
st.dataframe(df_selected_year_sorted.head(10))

# 3.5 Plot + chart helper functions

def make_heatmap(input_df, input_y, input_x, input_color, input_color_theme):
    heatmap = alt.Chart(input_df).mark_rect().encode(
        y=alt.Y(f"{input_y}:O",
                axis=alt.Axis(title="Year", titleFontSize=18, titlePadding=15,
                              titleFontWeight=900, labelAngle=0)),
        x=alt.X(f"{input_x}:O",
                axis=alt.Axis(title="", titleFontSize=18, titlePadding=15,
                              titleFontWeight=900)),
        color=alt.Color(f"max({input_color}):Q",
                        legend=None,
                        scale=alt.Scale(scheme=input_color_theme)),
        stroke=alt.value("black"),
        strokeWidth=alt.value(0.25),
    ).properties(width=900).configure_axis(labelFontSize=12, titleFontSize=12)
    return heatmap


def make_choropleth(input_df, input_id, input_column, input_color_theme):
    fig = px.choropleth(
        input_df,
        locations=input_id,
        color=input_column,
        locationmode="USA-states",
        color_continuous_scale=input_color_theme,
        range_color=(0, max(df_selected_year.population)),  # uses current-year data
        scope="usa",
        labels={"population": "Population"},
    )
    fig.update_layout(
        template="plotly_dark",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        paper_bgcolor="rgba(0, 0, 0, 0)",
        margin=dict(l=0, r=0, t=0, b=0),
        height=350,
    )
    return fig


def calculate_population_difference(input_df, input_year):
    selected_year_data = input_df[input_df["year"] == input_year].reset_index(drop=True)
    previous_year_data = input_df[input_df["year"] == input_year - 1].reset_index(drop=True)
    selected_year_data["population_difference"] = selected_year_data.population.sub(
        previous_year_data.population, fill_value=0
    )
    return pd.concat(
        [
            selected_year_data.states,
            selected_year_data.id,
            selected_year_data.population,
            selected_year_data.population_difference,
        ],
        axis=1,
    ).sort_values(by="population_difference", ascending=False)


def make_donut(input_response, input_text, input_color):
    if input_color == "blue":
        chart_color = ["#29b5e8", "#155F7A"]
    if input_color == "green":
        chart_color = ["#27AE60", "#12783D"]
    if input_color == "orange":
        chart_color = ["#F39C12", "#875A12"]
    if input_color == "red":
        chart_color = ["#E74C3C", "#781F16"]

    source = pd.DataFrame({"Topic": ["", input_text], "% value": [100 - input_response, input_response]})
    source_bg = pd.DataFrame({"Topic": ["", input_text], "% value": [100, 0]})

    plot = alt.Chart(source).mark_arc(innerRadius=45, cornerRadius=25).encode(
        theta="% value",
        color=alt.Color("Topic:N",
                        scale=alt.Scale(domain=[input_text, ""], range=chart_color),
                        legend=None),
    ).properties(width=130, height=130)

    text = plot.mark_text(
        align="center", color="#29b5e8", font="Lato", fontSize=32, fontWeight=700, fontStyle="italic"
    ).encode(text=alt.value(f"{input_response} %"))

    plot_bg = alt.Chart(source_bg).mark_arc(innerRadius=45, cornerRadius=20).encode(
        theta="% value",
        color=alt.Color("Topic:N",
                        scale=alt.Scale(domain=[input_text, ""], range=chart_color),
                        legend=None),
    ).properties(width=130, height=130)

    return plot_bg + plot + text


def format_number(num: int) -> str:
    if num > 1_000_000:
        if not num % 1_000_000:
            return f"{num // 1_000_000} M"
        return f"{round(num / 1_000_000, 1)} M"
    return f"{num // 1_000} K"

# 3.6 Layout and visuals
col = st.columns((1.5, 4.5, 2), gap="medium")

# ----- Column 1: metrics + donut charts -----
with col[0]:
    st.markdown("#### Gains/Losses")

    df_population_difference_sorted = calculate_population_difference(df_reshaped, selected_year)

    min_year = int(df_reshaped["year"].min())
    if selected_year > min_year:
        first_state_name = df_population_difference_sorted.states.iloc[0]
        first_state_population = format_number(int(df_population_difference_sorted.population.iloc[0]))
        first_state_delta = format_number(int(df_population_difference_sorted.population_difference.iloc[0]))
    else:
        first_state_name, first_state_population, first_state_delta = "-", "-", ""
    st.metric(label=first_state_name, value=first_state_population, delta=first_state_delta)

    if selected_year > min_year:
        last_state_name = df_population_difference_sorted.states.iloc[-1]
        last_state_population = format_number(int(df_population_difference_sorted.population.iloc[-1]))
        last_state_delta = format_number(int(df_population_difference_sorted.population_difference.iloc[-1]))
    else:
        last_state_name, last_state_population, last_state_delta = "-", "-", ""
    st.metric(label=last_state_name, value=last_state_population, delta=last_state_delta)

    st.markdown("#### States Migration")
    if selected_year > min_year:
        df_greater_50000 = df_population_difference_sorted[
            df_population_difference_sorted.population_difference > 50_000
        ]
        df_less_50000 = df_population_difference_sorted[
            df_population_difference_sorted.population_difference < -50_000
        ]
        states_migration_greater = round(
            (len(df_greater_50000) / df_population_difference_sorted.states.nunique()) * 100
        )
        states_migration_less = round(
            (len(df_less_50000) / df_population_difference_sorted.states.nunique()) * 100
        )
    else:
        states_migration_greater = states_migration_less = 0

    donut_chart_greater = make_donut(states_migration_greater, "Inbound Migration", "green")
    donut_chart_less = make_donut(states_migration_less, "Outbound Migration", "red")

    mcol = st.columns((0.2, 1, 0.2))
    with mcol[1]:
        st.write("Inbound")
        st.altair_chart(donut_chart_greater)
        st.write("Outbound")
        st.altair_chart(donut_chart_less)

# ----- Column 2: choropleth + heatmap -----
with col[1]:
    st.markdown("#### Total Population")

    choropleth = make_choropleth(df_selected_year, "states_code", "population", selected_color_theme)
    st.plotly_chart(choropleth, use_container_width=True)

    heatmap = make_heatmap(df_reshaped, "year", "states", "population", selected_color_theme)
    st.altair_chart(heatmap, use_container_width=True)

# ----- Column 3: Top States table + About -----
with col[2]:
    st.markdown("#### Top States")
    st.dataframe(
        df_selected_year_sorted,
        column_order=("states", "population"),
        hide_index=True,
        use_container_width=True,
        column_config={
            "states": st.column_config.TextColumn("States"),
            "population": st.column_config.ProgressColumn(
                "Population",
                format="%d",
                min_value=0,
                max_value=int(df_selected_year_sorted["population"].max()),
            ),
        },
    )

    with st.expander("About", expanded=True):
        st.write(
            """
            - Data: [U.S. Census Bureau](https://www.census.gov/data/datasets/time-series/demo/popest/2010s-state-total.html)
            - :orange[**Gains/Losses**]: states with high inbound/outbound migration for selected year
            - :orange[**States Migration**]: percentage of states with annual inbound/outbound migration > 50,000
            """
        )
