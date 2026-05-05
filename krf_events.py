import dash
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output, State
import plotly.graph_objects as go
from skyfield.api import load, wgs84, Star
import numpy as np
from datetime import datetime, timedelta, timezone
from skyfield.framelib import true_equator_and_equinox_of_date

# ==========================================
# 1. تهيئة المحرك والبيانات
# ==========================================
print("جاري تحميل محرك الظواهر الكوني الشامل (V15)...")
eph = load('de421.bsp')
ts = load.timescale()
earth = eph['earth']

CELESTIAL_TARGETS = {
    'sun': eph['sun'], 'moon': eph['moon'], 'mercury': eph['mercury barycenter'],
    'venus': eph['venus barycenter'], 'mars': eph['mars barycenter'],
    'jupiter': eph['jupiter barycenter'], 'saturn': eph['saturn barycenter'],
    'polaris': Star(ra_hours=(2, 31, 49.09), dec_degrees=(89, 15, 50.8))
}

KAABA_LAT, KAABA_LON = 21.4225, 39.8262
kaaba = earth + wgs84.latlon(KAABA_LAT, KAABA_LON)

# ==========================================
# 2. الواجهة التفاعلية (Universal UI)
# ==========================================
app = dash.Dash(__name__)
app.title = "KRF Universal Event Engine"

app.layout = html.Div(style={'backgroundColor': '#050510', 'color': 'white', 'direction': 'rtl', 'padding': '20px', 'fontFamily': 'Tajawal, Arial'}, children=[
    html.H2("🌍 محرك الظواهر الكونية الشامل (KRF Event Radar)", style={'textAlign': 'center', 'color': '#00ffcc'}),
    html.P("رصد وتحليل أماكن تعامد الأجرام على الأرض ومواعيد الظواهر الفلكية", style={'textAlign': 'center', 'color': 'gray'}),
    
    html.Div(style={'backgroundColor': '#111', 'padding': '20px', 'borderRadius': '10px', 'display': 'flex', 'gap': '15px', 'justifyContent': 'center', 'flexWrap': 'wrap', 'marginBottom': '20px'}, children=[
        dcc.Dropdown(id='event-body', options=[
            {'label': 'الشمس ☀️', 'value': 'sun'}, {'label': 'القمر 🌙', 'value': 'moon'},
            {'label': 'المشتري 🪐', 'value': 'jupiter'}, {'label': 'المريخ 🔴', 'value': 'mars'},
            {'label': 'الزهرة ☄️', 'value': 'venus'}, {'label': 'نجم القطب 🌟', 'value': 'polaris'}
        ], value='sun', clearable=False, style={'width': '200px', 'color': 'black'}),
        dcc.DatePickerRange(id='date-range', start_date=datetime.now().date(), end_date=(datetime.now() + timedelta(days=365)).date()),
        html.Button("🚀 ابحث عن الظواهر", id='btn-find', n_clicks=0, style={'backgroundColor': '#00cc66', 'color': 'white', 'fontWeight': 'bold', 'padding': '10px 20px', 'borderRadius': '5px', 'cursor': 'pointer'})
    ]),

    # رسم خريطة الأرض لتوضيح مكان التعامد
    dcc.Graph(id='earth-map', style={'height': '50vh', 'marginBottom': '20px'}),

    html.Div(id='results-container', children=[
        html.H4("الظواهر المرصودة وتفسيرها:", style={'color': 'gold'}),
        dash_table.DataTable(id='events-table', columns=[
            {"name": "التاريخ والوقت (UTC)", "id": "time"},
            {"name": "اسم الظاهرة", "id": "type"},
            {"name": "موقع التعامد على الأرض", "id": "location"},
            {"name": "الارتفاع (KRF)", "id": "alt"},
            {"name": "الشرح الفيزيائي / الكينماتيكي", "id": "desc"}
        ], style_header={'backgroundColor': '#111', 'color': 'gold', 'fontWeight': 'bold'}, 
           style_cell={'backgroundColor': '#050510', 'color': 'white', 'textAlign': 'right', 'padding': '10px', 'whiteSpace': 'normal'},
           page_size=15)
    ])
])

# ==========================================
# 3. محرك البحث والتحليل المصفوفي (Vectorized Engine)
# ==========================================
@app.callback(
    [Output('events-table', 'data'), Output('earth-map', 'figure')],
    Input('btn-find', 'n_clicks'),
    [State('event-body', 'value'), State('date-range', 'start_date'), State('date-range', 'end_date')]
)
def find_events(n_clicks, body_name, start_d, end_d):
    target = CELESTIAL_TARGETS[body_name]
    start_dt = datetime.fromisoformat(start_d).replace(tzinfo=timezone.utc)
    end_dt = datetime.fromisoformat(end_d).replace(tzinfo=timezone.utc)
    
    # توليد مصفوفة زمنية (نقطة كل ساعة لتغطية سريعة وشاملة)
    total_hours = int((end_dt - start_dt).total_seconds() // 3600)
    times_dt = [start_dt + timedelta(hours=h) for h in range(total_hours)]
    t_array = ts.from_datetimes(times_dt)
    
    # حساب الإحداثيات بالنسبة لمركز الأرض لتحديد النقطة الجغرافية
    apparent = earth.at(t_array).observe(target).apparent()
    subpoint = wgs84.subpoint(apparent)
    lats = subpoint.latitude.degrees
    lons = subpoint.longitude.degrees
    distances = apparent.distance().au
    
    # حساب الارتفاع بالنسبة للكعبة (KRF)
    target_vec = apparent.frame_xyz(true_equator_and_equinox_of_date).au
    kaaba_vec = earth.at(t_array).observe(kaaba).frame_xyz(true_equator_and_equinox_of_date).au
    rel_vec = target_vec - kaaba_vec
    X, Y, Z = rel_vec[0], rel_vec[1], rel_vec[2]
    lst_rad = t_array.gast * (np.pi / 12.0) + np.radians(KAABA_LON)
    z_up = X * np.cos(np.radians(KAABA_LAT)) * np.cos(lst_rad) + Y * np.cos(np.radians(KAABA_LAT)) * np.sin(lst_rad) + Z * np.sin(np.radians(KAABA_LAT))
    alt_krf = np.degrees(np.arcsin(np.clip(z_up / np.sqrt(X**2 + Y**2 + Z**2), -1.0, 1.0)))

    events_list = []
    map_lats, map_lons, map_texts = [], [], []

    # 1. رصد الحضيض (أقرب مسافة) والأوج (أبعد مسافة)
    dist_diff = np.diff(distances)
    for i in range(1, len(dist_diff)):
        if dist_diff[i-1] < 0 and dist_diff[i] > 0: # الحضيض
            events_list.append((i, "الحضيض (Perigee/Perihelion)", "يصل الجرم لأقرب نقطة له من الأرض، ويبدو بحجم ظاهري أكبر. في إطار KRF، هذا يؤثر على المعيار المتجهي للمسافة."))
        elif dist_diff[i-1] > 0 and dist_diff[i] < 0: # الأوج
            events_list.append((i, "الأوج (Apogee/Aphelion)", "يصل الجرم لأبعد نقطة له، وهو ما يشرح كينماتيكياً التغير في السرعة الزاوية الظاهرية."))

    # 2. رصد عبور خط الاستواء (الاعتدالين)
    lat_diff = np.diff(np.sign(lats))
    for i in np.where(lat_diff != 0)[0]:
        events_list.append((i, "عبور استوائي (Equator Crossing)", "الجرم يتعامد تماماً على خط الاستواء الأرضي. بالنسبة للشمس، هذا هو يوم الاعتدال (الربيعي أو الخريفي)."))

    # 3. رصد الانقلابات (أقصى ميل شمالي أو جنوبي)
    for i in range(1, len(lats)-1):
        if lats[i] > lats[i-1] and lats[i] > lats[i+1] and lats[i] > 20:
            events_list.append((i, "أقصى ميل شمالي (Northern Peak)", "يتعامد الجرم على مدار السرطان (أو ما يعادله). الشمس هنا في الانقلاب الصيفي."))
        elif lats[i] < lats[i-1] and lats[i] < lats[i+1] and lats[i] < -20:
            events_list.append((i, "أقصى ميل جنوبي (Southern Peak)", "يتعامد الجرم على مدار الجدي. بالنسبة للشمس، هذا هو الانقلاب الشتوي."))

    # 4. رصد التعامد على مكة (الظاهرة الأهم لـ KRF)
    for i in range(1, len(alt_krf)-1):
        if alt_krf[i] > 89.0 and alt_krf[i] > alt_krf[i-1] and alt_krf[i] > alt_krf[i+1]:
            events_list.append((i, "التعامد الكعبوي (Kaaba Zenith)", "لحظة التطابق المحوري المطلق. الجرم يمر عبر المحور الرأسي (Z-axis) للإطار الكعبوي، وينعدم ظله في مكة."))

    # تصفية وترتيب الأحداث زمنياً
    events_list.sort(key=lambda x: x[0])
    table_data = []
    
    # لتجنب تكرار نفس الحدث في نفس اليوم (Debouncing)
    last_event_day = {}
    
    for idx, event_name, desc in events_list:
        dt = times_dt[idx]
        day_key = f"{dt.date()}_{event_name}"
        if day_key in last_event_day: continue
        last_event_day[day_key] = True
        
        lat, lon = lats[idx], lons[idx]
        map_lats.append(lat); map_lons.append(lon)
        map_texts.append(f"{event_name}<br>{dt.strftime('%Y-%m-%d %H:%M')}")
        
        table_data.append({
            "time": dt.strftime('%Y-%m-%d %H:%M'),
            "type": event_name,
            "location": f"خط عرض: {lat:.2f}° | خط طول: {lon:.2f}°",
            "alt": f"{alt_krf[idx]:.2f}°",
            "desc": desc
        })

    # رسم الخريطة الأرضية
    fig_map = go.Figure(go.Scattergeo(
        lon=map_lons, lat=map_lats, text=map_texts, mode='markers',
        marker=dict(size=10, color='gold', symbol='star', line=dict(width=1, color='red'))
    ))
    # إضافة موقع الكعبة كنقطة مرجعية
    fig_map.add_trace(go.Scattergeo(
        lon=[KAABA_LON], lat=[KAABA_LAT], text=["الكعبة المشرفة (KRF Origin)"], mode='markers',
        marker=dict(size=12, color='cyan', symbol='circle')
    ))
    fig_map.update_layout(
        title=f"خريطة تعامد {body_name.capitalize()} للظواهر المرصودة",
        geo=dict(projection_type="orthographic", showocean=True, oceancolor="#001122", showland=True, landcolor="#113322", showcountries=True, bgcolor="#050510"),
        template='plotly_dark', paper_bgcolor='#050510', margin=dict(t=40, b=0, l=0, r=0)
    )

    return table_data, fig_map

if __name__ == '__main__':
    print("🚀 تم تشغيل الرادار العالمي (V15) بنجاح!")
    app.run(debug=True, host='127.0.0.1', port=8050)