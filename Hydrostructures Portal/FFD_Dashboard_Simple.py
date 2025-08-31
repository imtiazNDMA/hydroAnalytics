#!/usr/bin/env python
# coding: utf-8

# In[ ]:


#set required functions
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, State
import dash_bootstrap_components as dbc


# In[ ]:


#load flood thresholds CSV
flood_levels = pd.read_csv(r"C:\Users\Admin\Desktop\FFD FLood Data\flood_thresholds.csv")


# In[ ]:


#function for loading FFD data
def load_data():
    df = pd.read_csv(r"C:\Users\Admin\Desktop\FFD FLood Data\pm_dashboard_data.csv")

    df = df.melt(id_vars=['Date', 'Name of Structure', 'River'],
                 value_vars=['Inflow_Discharge', 'Outflow_Discharge'],
                 var_name='Flow Type', value_name='Cusecs')

    # Strip all spaces and weird characters in date column
    df['Date'] = df['Date'].astype(str).str.strip().str.replace(u'\xa0', '', regex=False)
    df['Date'] = pd.to_datetime(df['Date'], dayfirst=True, errors='coerce')

    # Clean inflow/outflow values
    df['Cusecs'] = df['Cusecs'].astype(str).str.replace(',', '', regex=False)
    df['Cusecs'] = df['Cusecs'].str.replace(u'\xa0', '', regex=False)  # remove non-breaking space
    df['Cusecs'] = pd.to_numeric(df['Cusecs'], errors='coerce')

    return df


# In[ ]:


#build app (Dash)
app = Dash(__name__, external_stylesheets=[dbc.themes.CYBORG])
app.title = "Hydrological Dashboard"

app.layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H2("Hydrological Structure Dashboard", style={"textAlign": "center", "color": "white", "marginBottom": "20px"}), width=12)
    ]),

    dbc.Row([
        dbc.Col([
            html.Label("Select River:", style={"color": "white"}),
            dcc.Dropdown(id='river-dropdown', placeholder="Select River")
        ], md=4),

        dbc.Col([
            html.Label("Select Structure:", style={"color": "white"}),
            dcc.Dropdown(id='structure-dropdown', placeholder="Select Structure")
        ], md=4),

        dbc.Col([
            html.Label("Select Date Range:", style={"color": "white"}),
            dcc.DatePickerRange(
                id='date-picker',
                display_format='DD MMM YYYY'
            )
        ], md=4),
    ], className='mb-4'),

    dbc.Row([
        dbc.Col([
            dbc.Checklist(
                options=[
                    {"label": " Show All Flood Limits", "value": "flood"},
                    {"label": " Show Peak Annotations", "value": "peaks"}
                ],
                #value=["flood", "peaks"], #select this line if you want the toggles to start in ON position
                value=[], #so by default both toggles start in OFF position
                id="toggle-options",
                switch=True,
                style={"color": "white"}
            )
        ], width=12)
    ]),

    dcc.Loading(
        id="loading-output",
        type="circle",
        fullscreen=False,
        children=[
            dcc.Graph(id='time-series-plot')
        ]
    )
], fluid=True)

# Populate dropdowns and date range on app load or river change
@app.callback(
    Output('structure-dropdown', 'options'),
    Output('date-picker', 'start_date'),
    Output('date-picker', 'end_date'),
    Output('river-dropdown', 'options'),
    Input('river-dropdown', 'value')
)


# In[ ]:


def update_dropdowns(river):
    df = load_data()
    river_options = [{'label': r, 'value': r} for r in sorted(df['River'].dropna().unique())]

    if river:
        structures = df[df['River'] == river]['Name of Structure'].dropna().unique()
    else:
        structures = df['Name of Structure'].dropna().unique()

    structure_options = [{'label': s, 'value': s} for s in sorted(structures)]
    return structure_options, df['Date'].min(), df['Date'].max(), river_options

# Update plot based on filters
@app.callback(
    Output('time-series-plot', 'figure'),
    Input('river-dropdown', 'value'),
    Input('structure-dropdown', 'value'),
    Input('date-picker', 'start_date'),
    Input('date-picker', 'end_date'),
    Input('toggle-options', 'value')
)


# In[ ]:


def update_plot(river, structure, start_date, end_date, toggles):
    df = load_data()

    filtered_df = df.copy()
    if river:
        filtered_df = filtered_df[filtered_df['River'] == river]
    if structure:
        filtered_df = filtered_df[filtered_df['Name of Structure'] == structure]
    if start_date and end_date:
        filtered_df = filtered_df[(filtered_df['Date'] >= start_date) & (filtered_df['Date'] <= end_date)]

    if filtered_df.empty:
        return go.Figure().update_layout(
            title="No data available for selected options",
            template='plotly_dark',
            height=400
        )

    if not toggles:
        toggles = []

    # Initialize y_axis_range as None for all chart types
    y_axis_range = None

    if not river and not structure:
        agg_df = df.groupby(['Name of Structure', 'Flow Type'])['Cusecs'].max().reset_index()
        fig = px.bar(
            agg_df, x='Name of Structure', y='Cusecs', color='Flow Type',
            title="Maximum Inflows and Outflows by Structure"
        )
    elif river and not structure:
        agg_df = filtered_df.groupby(['Name of Structure', 'Flow Type'])['Cusecs'].max().reset_index()
        fig = px.bar(
            agg_df, x='Name of Structure', y='Cusecs', color='Flow Type',
            title=f"Maximum Inflows and Outflows in {river}"
        )
    else:
        # Line chart case - this is where we need the y-axis calculation
        fig = px.line(
            filtered_df, x='Date', y='Cusecs', color='Flow Type',
            title=f"{structure} Inflows & Outflows"
        )
        # Custom hover templates for each flow type
        fig.update_traces(
            hoverinfo='none',
            hovertemplate="<b>" + structure + "</b><br>" +
                          "Date: %{x|%d %B %Y at %I:%M %p}<br>" +
                          "Inflow: %{y:,.0f} cusecs<br>" +
                          "<extra></extra>",
            selector=dict(name="Inflow_Discharge")
        )
    
        fig.update_traces(
            hoverinfo='none',
            hovertemplate="Date: %{x|%d %B %Y at %I:%M %p}<br>" +
                          "Outflow: %{y:,.0f} cusecs<br>" +
                          "<extra></extra>",
            selector=dict(name="Outflow_Discharge")
        )
        
        # Calculate y-axis range based on flood limits (ONLY for line charts with structure)
        if structure:
            # Get flood thresholds for this structure
            thresholds = flood_levels[flood_levels['Name of Structure'] == structure]
            if not thresholds.empty:
                # Get all flood levels for this structure
                flood_vals = []
                levels = ['Low', 'Medium', 'High', 'Very High']
                for level in levels:
                    val = thresholds.iloc[0].get(level)
                    if pd.notna(val):
                        flood_vals.append(val)
                
                if flood_vals:
                    # Get max value in the current data
                    data_max = filtered_df['Cusecs'].max() if not filtered_df.empty else 0
                    
                    # Find highest flood limit that data has crossed
                    crossed_limits = [limit for limit in flood_vals if data_max >= limit]
                    
                    if crossed_limits:
                        # Start with the highest crossed limit
                        y_max = max(crossed_limits) * 1.2  # Add 20% buffer
                    else:
                        # Never crossed any limit, start with lowest flood limit
                        y_max = min(flood_vals) * 1.2  # Add 20% buffer
                    
                    # Ensure we show the actual data if it's higher
                    y_max = max(y_max, data_max * 1.1)
                    
                    y_axis_range = [0, y_max]

    # Extract the current title string from the figure (titles are different in each of the above 3 cases)
    current_title = fig.layout.title.text
    
    fig.update_layout(
        template='plotly_dark',
        autosize=True,
        xaxis_title="Date/Time",
        yaxis_title="Flow (Cusecs)",
        height=600,
        hovermode='x unified',
        yaxis=dict(range=y_axis_range) if y_axis_range else dict(autorange=True),
        title=dict(
            text=current_title,
            x=0.027,         # adjust this between 0 (left) and 1 (right)
            xanchor='left',
            yanchor='top',
            y=0.95    
        ),
        legend=dict(
            orientation='v',  # vertical orientation
            yanchor='top',
            y=1.16,            # position below top (adjust as needed)
            xanchor='left',
            x=0.9,           # to the right of the plot (adjust if needed)
            title_text=None  # set title for the legend
        ),
        #hoverlabel=dict(
         #   bgcolor="rgba(50,50,50,0.9)",
          #  bordercolor="white",
           # font_size=12
        #),
        # This removes the x-axis info from hover
       # xaxis=dict(showspikes=False, spikemode='across')
    )
    
    # Always show relevant flood limits when structure is selected (independent of toggle)
    # BUT only if the flood toggle is OFF to avoid duplicates
    if structure and 'flood' not in toggles:
        thresholds = flood_levels[flood_levels['Name of Structure'] == structure]
        if not thresholds.empty and not filtered_df.empty:
            levels_order = ['Low', 'Medium', 'High', 'Very High']
            levels = {
                'Low': ('Low', 'orange'),
                'Medium': ('Medium', 'yellow'), 
                'High': ('High', 'red'),
                'Very High': ('Very High', 'purple')
            }
            
            # Get max value in the current data
            data_max = filtered_df['Cusecs'].max()
            
            # Get all flood values in order
            flood_values = []
            for level in levels_order:
                val = thresholds.iloc[0].get(level)
                if pd.notna(val):
                    flood_values.append((level, val, levels[level][1]))
            
            if flood_values:
                # Find which range the data falls into
                limits_to_show = []
                
                # Check if data hasn't crossed even the lowest limit
                if data_max < flood_values[0][1]:
                    # Show only the Low flood limit
                    limits_to_show.append(flood_values[0])
                else:
                    # Find the highest crossed limit and next uncrossed limit
                    highest_crossed = None
                    next_uncrossed = None
                    
                    for i, (level, val, color) in enumerate(flood_values):
                        if data_max >= val:
                            highest_crossed = (level, val, color)
                        else:
                            if next_uncrossed is None:
                                next_uncrossed = (level, val, color)
                            break
                    
                    # Add the crossed limit
                    if highest_crossed:
                        limits_to_show.append(highest_crossed)
                    
                    # Add the next uncrossed limit (if exists)
                    if next_uncrossed:
                        limits_to_show.append(next_uncrossed)
                
                # Draw the relevant flood limits
                for level, val, color in limits_to_show:
                    if data_max >= val:
                        annotation = f"{level} Flood ({int(val):,})"
                        line_width = 0.8
                    else:
                        annotation = f"{level} Flood ({int(val):,})"
                        line_width = 0.6
                    
                    fig.add_hline(
                        y=val, line_dash="dot", line_color=color, line_width=line_width,
                        annotation_text=annotation,
                        annotation_position="top left"
                    )
                
    # Flood thresholds - show ALL levels when toggle is on
    if 'flood' in toggles and structure:
        thresholds = flood_levels[flood_levels['Name of Structure'] == structure]
        if not thresholds.empty:
            levels = {
                'Low': ('Low', 'orange'),
                'Medium': ('Medium', 'yellow'), 
                'High': ('High', 'red'),
                'Very High': ('Very High', 'purple')
            }
            
            # Get max value to identify crossed limits
            data_max = filtered_df['Cusecs'].max() if not filtered_df.empty else 0
            
            # Always show ALL flood levels when toggle is on
            for level, (col, color) in levels.items():
                val = thresholds.iloc[0].get(col)
                if pd.notna(val):
                    # Mark crossed limits differently
                    if data_max >= val:
                        annotation_text = f"{level} Flood ({int(val):,})"
                        line_width = 0.8
                    else:
                        annotation_text = f"{level} Flood ({int(val):,})"
                        line_width = 0.6
                        
                    fig.add_hline(
                        y=val, line_dash="dot", line_color=color, line_width=line_width,
                        annotation_text=annotation_text,
                        annotation_position="top left"
                    )

    # Peak annotations
    if 'peaks' in toggles and structure:
        peaks_df = filtered_df[filtered_df['Flow Type'] == 'Inflow_Discharge'].nlargest(2, 'Cusecs')
        y_max = filtered_df['Cusecs'].max()
        for i, row in peaks_df.iterrows():
            if pd.notna(row['Cusecs']) and pd.notna(row['Date']):
                fig.add_annotation(
                    x=row['Date'],
                    y=row['Cusecs'],
                    text=f"Peak Inflow<br>{row['Date'].strftime('%d %B %Y')}<br>{int(row['Cusecs']):,} cusecs",
                    showarrow=True,
                    arrowhead=2,
                    ax=0,
                    ay=-45,
                    bgcolor="cyan",
                    font=dict(color="white"),
                    bordercolor="red",
                    borderwidth=1,
                    borderpad=4,
                    align="left"
                )

    return fig


# In[ ]:


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

