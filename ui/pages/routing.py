import plotly.graph_objects as go
import streamlit as st

from core.styles import COLORS, PLOTLY_THEME, PRIORITY_COLOR
from ui.components import page_header, section, panel_open, panel_close, stop_card, kpi_grid


def render(frames):
    routes = frames["routes"]

    page_header(
        "Resource Allocation",
        "🚔 Smart Patrol Route Optimization",
        "Nearest-neighbor TSP heuristic over top-priority hotspot centroids generates ready-to-dispatch "
        "patrol routes, balancing zone priority against travel distance.",
    )

    total_stops = sum(len(r["stops"]) for r in routes)
    total_km = sum(r["total_distance_km"] for r in routes)
    kpi_grid([
        {"icon": "🚓", "value": str(len(routes)), "label": "Patrol Units Recommended", "glow": COLORS["accent"]},
        {"icon": "📍", "value": str(total_stops), "label": "Total Enforcement Stops", "glow": COLORS["blue"]},
        {"icon": "🛣️", "value": f"{total_km:.1f} km", "label": "Combined Route Distance", "glow": COLORS["green"]},
        {"icon": "⏱️", "value": f"{sum(r['est_minutes'] for r in routes):.0f} min", "label": "Combined Est. Duration", "glow": COLORS["accent2"]},
    ])

    cols = st.columns(len(routes))
    for col, route in zip(cols, routes):
        with col:
            section(f"Patrol Unit {route['route_id']}")
            panel_open()
            st.markdown(
                f'<div class="muted" style="font-size:0.78rem;margin-bottom:8px">'
                f'{route["total_distance_km"]} km · ~{route["est_minutes"]:.0f} min · {len(route["stops"])} stops</div>',
                unsafe_allow_html=True,
            )
            for stop in route["stops"]:
                stop_card(stop["stop_order"], stop["location"], stop["police_station"],
                           int(stop["volume"]), stop["risk_score"], stop["priority"])
            panel_close()

    section("Route Map")
    panel_open()
    fig = go.Figure()
    route_colors = [COLORS["accent"], COLORS["blue"], COLORS["green"], COLORS["yellow"]]
    for i, route in enumerate(routes):
        lats = [st_["lat"] for st_ in route["stops"]]
        lons = [st_["lon"] for st_ in route["stops"]]
        fig.add_trace(go.Scattermapbox(
            lat=lats, lon=lons, mode="markers+lines",
            line=dict(width=2.5, color=route_colors[i % len(route_colors)]),
            marker=dict(size=11, color=[PRIORITY_COLOR[s["priority"]] for s in route["stops"]]),
            text=[f"Stop {s['stop_order']}: {s['location'].split(',')[0]}" for s in route["stops"]],
            hoverinfo="text", name=f"Unit {route['route_id']}",
        ))
    fig.update_layout(
        **PLOTLY_THEME, height=520,
        mapbox=dict(style="carto-darkmatter", center=dict(lat=12.97, lon=77.59), zoom=10.3),
        legend=dict(orientation="h", y=1.05),
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    panel_close()

    st.markdown(
        '<div class="muted" style="font-size:0.78rem">'
        '<b>Production upgrade path:</b> routes currently use haversine (straight-line) distance for the TSP heuristic. '
        'Swapping in a road-network distance matrix (OSMnx / OSRM) would respect one-way streets and actual turn '
        'restrictions, and a live dashboard would support dynamic re-routing when a new Critical alert fires mid-patrol.'
        '</div>', unsafe_allow_html=True,
    )
