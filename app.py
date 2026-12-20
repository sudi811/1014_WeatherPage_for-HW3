import html
import logging
from pathlib import Path
import sqlite3

import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

from validator import validate_forecast_record

logger = logging.getLogger(__name__)

# 設定網頁標題與寬版排版
st.set_page_config(layout="wide", page_title="台灣區域天氣預報")

# 美化樣式 CSS
st.markdown("""<style>
.stApp {
    background-color: #FCFBF4;
    font-family: 'Helvetica Neue', Arial, 'Noto Sans TC', sans-serif;
}
.main-title {
    background-color: #E3F2FD;
    padding: 20px;
    border-radius: 15px;
    border-left: 8px solid #78A1BB;
    margin-bottom: 25px;
    box-shadow: 0 4px 6px rgba(0,0,0,0.05);
}
.main-title h1 {
    color: #2C5E7A !important;
    margin: 0;
    font-size: 28px;
}
.main-title p {
    color: #5A7E95;
    margin: 5px 0 0 0;
    font-size: 14px;
}
.card {
    background-color: #FFFFFF;
    padding: 20px;
    border-radius: 15px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.04);
    margin-bottom: 20px;
    border: 1px solid #F0EAD6;
}
.section-title {
    color: #3B6E8C;
    font-weight: bold;
    border-bottom: 2px solid #E3F2FD;
    padding-bottom: 8px;
    margin-bottom: 15px;
}
</style>""", unsafe_allow_html=True)

st.markdown("""
    <div class='main-title'>
        <h1>🗺️ 台灣區域天氣預報互動式地圖</h1>
        <p>提供您全台六大地區及離島的最新一週氣溫趨勢查詢</p>
    </div>
""", unsafe_allow_html=True)

@st.cache_data(ttl=600, show_spinner=False)
def load_validated_forecasts(db_path: str = "data.db") -> pd.DataFrame:
    """以 SQLite URI 唯讀最小權限讀取預報資料，並依資料契約過濾異常紀錄。"""
    target = Path(db_path)
    if not target.is_file():
        logger.error("ERR-DB-001: Database file missing at %s", target.name)
        st.error("系統暫時無法載入氣象預報資料，請稍後再試（事件代碼：ERR-DB-001）。")
        st.stop()

    conn = None
    try:
        db_uri = f"{target.resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(db_uri, uri=True)
        query_all = "SELECT regionName, dataDate, MinT, MaxT FROM TemperatureForecasts"
        raw_df = pd.read_sql_query(query_all, conn)
    except (sqlite3.Error, pd.errors.DatabaseError) as exc:
        logger.error("ERR-DB-002: Database query failed (%s)", type(exc).__name__)
        st.error("氣象資料讀取異常，請稍後再試（事件代碼：ERR-DB-002）。")
        st.stop()
    finally:
        if conn is not None:
            conn.close()

    valid_rows = []
    for idx, record in enumerate(raw_df.to_dict(orient="records")):
        is_valid, reason = validate_forecast_record(record)
        if is_valid:
            valid_rows.append(record)
        else:
            logger.warning("ERR-DATA-001: Row %d rejected (%s)", idx, reason)

    if not valid_rows:
        st.error("目前無通過完整性驗證的氣象預報資料（事件代碼：ERR-DATA-002）。")
        st.stop()

    return pd.DataFrame(valid_rows)


df_all = load_validated_forecasts("data.db")
region_names = df_all["regionName"].unique()

region_coords = {
    "北部地區": [24.9, 121.3],
    "中部地區": [23.8, 120.8],
    "南部地區": [22.7, 120.4],
    "東北部地區": [24.6, 121.7],
    "東部地區": [23.9, 121.5],
    "東南部地區": [22.7, 121.0],
    "澎湖地區": [23.57, 119.58],
    "金門地區": [24.44, 118.37],
    "馬祖地區": [26.15, 119.95]
}

col1, col2 = st.columns([1.1, 1])

with col2:
    st.markdown("<div class='card'><h3 class='section-title'>🎯 快速選擇地區</h3>", unsafe_allow_html=True)
    selected_region = st.selectbox("請選擇欲查詢的地理區：", region_names)
    st.markdown("</div>", unsafe_allow_html=True)

with col1:
    st.markdown("<div class='card'><h3 class='section-title'>🗺️ 台灣地圖 (點擊圓圈直接切換地區)</h3>", unsafe_allow_html=True)
    m = folium.Map(location=[23.7, 121.0], zoom_start=7, tiles="OpenStreetMap")
    for region, coords in region_coords.items():
        region_latest = df_all[df_all["regionName"] == region]
        if not region_latest.empty:
            latest_row = region_latest.iloc[0]
            min_t = latest_row["MinT"]
            max_t = latest_row["MaxT"]
            safe_region = html.escape(str(region))
            safe_date = html.escape(str(latest_row["dataDate"]))
            safe_min_t = html.escape(str(min_t))
            safe_max_t = html.escape(str(max_t))
            popup_html = f"""
            <div style='font-family: sans-serif; font-size: 13px; line-height: 1.5;'>
                <b style='color:#2C5E7A;'>{safe_region}</b><br>
                預報日期: {safe_date}<br>
                <span style='color: #4A90E2;'>❄️ 最低溫: {safe_min_t}°C</span><br>
                <span style='color: #E25C5C;'>🔥 最高溫: {safe_max_t}°C</span>
            </div>
            """
            tooltip_text = f"{safe_region}: {safe_min_t}°C ~ {safe_max_t}°C"
            is_selected = (region == selected_region)
            folium.CircleMarker(
                location=coords,
                radius=14 if is_selected else 10,
                color="#78A1BB" if not is_selected else "#99C24D",
                fill=True,
                fill_color="#B5D6EB" if not is_selected else "#C5E1A5",
                fill_opacity=0.85,
                weight=3 if is_selected else 1.5,
                popup=folium.Popup(popup_html, max_width=180),
                tooltip=tooltip_text
            ).add_to(m)
    st_map = st_folium(m, height=450, width=580)
    st.markdown("</div>", unsafe_allow_html=True)

if st_map and st_map.get("last_object_clicked"):
    clicked_coords = [st_map["last_object_clicked"]["lat"], st_map["last_object_clicked"]["lng"]]
    for region, coords in region_coords.items():
        if abs(coords[0] - clicked_coords[0]) < 0.15 and abs(coords[1] - clicked_coords[1]) < 0.15:
            selected_region = region
            break

df_selected = df_all[df_all["regionName"] == selected_region].sort_values("dataDate")

with col2:
    st.markdown("<div class='card'><h3 class='section-title'>📈 氣溫變化趨勢</h3>", unsafe_allow_html=True)
    fig = px.line(
        df_selected,
        x="dataDate",
        y=["MinT", "MaxT"],
        labels={"value": "溫度 (°C)", "dataDate": "預報日期", "variable": "指標"},
        markers=True,
        color_discrete_map={"MinT": "#78A1BB", "MaxT": "#FF8C42"}
    )
    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=10, b=20),
        hovermode="x unified",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)"
    )
    fig.update_xaxes(showgrid=True, gridcolor="#E3F2FD")
    fig.update_yaxes(showgrid=True, gridcolor="#E3F2FD")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

safe_selected_region = html.escape(str(selected_region))
st.markdown(f"<div class='card'><h3 class='section-title'>📊 {safe_selected_region} 一週預報詳細數據表</h3></div>", unsafe_allow_html=True)
st.dataframe(df_selected, use_container_width=True)
