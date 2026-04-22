import streamlit as st
import math
import ezdxf
import io
import plotly.graph_objects as go
import pandas as pd

# --- Konfigurasi Page ---
st.set_page_config(page_title="Traverse Master Pro", layout="wide")

# --- Initialize Session State ---
if 'traverse_data' not in st.session_state:
    st.session_state.traverse_data = []

# --- Fungsi Helper ---
def parse_dms(dms_str):
    try:
        dms_str = str(dms_str).lower().replace('"', '').replace("'", 'd').split('d')
        if len(dms_str) == 1: return float(dms_str[0])
        deg = float(dms_str[0])
        min_val = float(dms_str[1]) if len(dms_str) > 1 and dms_str[1] != "" else 0
        sec_val = float(dms_str[2]) if len(dms_str) > 2 and dms_str[2] != "" else 0
        return deg + (min_val / 60.0) + (sec_val / 3600.0)
    except:
        return 0

# --- Sidebar Menu ---
menu = st.sidebar.selectbox("Menu", ["Coordinate Calculation", "Angular Adjustment", "Misclosure", "Visual Plotter"])

# --- MODUL 1: COORDINATE CALCULATION ---
if menu == "Coordinate Calculation":
    st.title("Coordinate Calculation")
    x = st.number_input("Start Easting (X):", value=0.0)
    y = st.number_input("Start Northing (Y):", value=0.0)
    dist = st.number_input("Distance (m):", value=0.0)
    bearing = st.text_input("Bearing (DMS):", "0d0'0\"")
    
    if st.button("Calculate"):
        b_deg = parse_dms(bearing)
        b_rad = math.radians(b_deg)
        lat = dist * math.cos(b_rad)
        dep = dist * math.sin(b_rad)
        st.success(f"Lat (ΔY): {round(lat,4)} | Dep (ΔX): {round(dep,4)}")
        st.write(f"New X: {round(x+dep,3)} | New Y: {round(y+lat,3)}")

# --- MODUL 2: ANGULAR ADJUSTMENT ---
elif menu == "Angular Adjustment":
    st.title("Angular Adjustment")
    obs = st.text_input("Sum of Observed Angles (DMS):")
    n = st.number_input("Number of Sides (n):", min_value=3, step=1)
    
    if st.button("Adjust"):
        s = parse_dms(obs)
        theory = (n - 2) * 180
        err = s - theory
        st.write(f"Theoretical Sum: {theory}°")
        st.write(f"Total Error: {err}°")
        st.write(f"Adjustment per Angle: {round(-err/n, 6)}°")

# --- MODUL 3: MISCLOSURE ---
elif menu == "Misclosure":
    st.title("Bowditch Misclosure")
    dx = st.number_input("Total Dep Error (ΣΔX):")
    dy = st.number_input("Total Lat Error (ΣΔY):")
    p = st.number_input("Total Perimeter (m):")
    
    if st.button("Calculate Accuracy"):
        linear_err = math.sqrt(dx**2 + dy**2)
        acc = p / linear_err if linear_err != 0 else 0
        st.metric("Linear Error", f"{round(linear_err, 4)}m")
        st.metric("Accuracy", f"1 in {int(acc)}")

# --- MODUL 4: VISUAL PLOTTER ---
elif menu == "Visual Plotter":
    st.title("Visual Traverse Plotter")
    
    col1, col2 = st.columns(2)
    with col1:
        brg_input = st.text_input("Brg (e.g. 90d0'0\")")
        dist_input = st.number_input("Dist", value=0.0)
        if st.button("Add Point"):
            st.session_state.traverse_data.append({'brg': parse_dms(brg_input), 'dist': dist_input})
            st.rerun()
    
    if st.session_state.traverse_data:
        # Plotting Logic
        df = pd.DataFrame(st.session_state.traverse_data)
        x_coords, y_coords = [0], [0]
        curr_x, curr_y = 0, 0
        for _, row in df.iterrows():
            r = math.radians(row['brg'])
            curr_x += row['dist'] * math.sin(r)
            curr_y += row['dist'] * math.cos(r)
            x_coords.append(curr_x)
            y_coords.append(curr_y)
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=x_coords, y=y_coords, mode='lines+markers+text', text=[f"Stn {i+1}" for i in range(len(x_coords))]))
        st.plotly_chart(fig)
        
        # Export DXF
        if st.button("Export to DXF"):
            doc = ezdxf.new('R2010')
            msp = doc.modelspace()
            # Logic untuk lukis line di DXF (sama seperti Tkinter)
            cx, cy = 0, 0
            for item in st.session_state.traverse_data:
                rad = math.radians(item['brg'])
                nx, ny = cx + (item['dist'] * math.sin(rad)), cy + (item['dist'] * math.cos(rad))
                msp.add_line((cx, cy), (nx, ny))
                cx, cy = nx, ny
            
            buffer = io.BytesIO()
            doc.write(buffer)
            st.download_button("Download DXF", buffer.getvalue(), "traverse.dxf", "application/dxf")