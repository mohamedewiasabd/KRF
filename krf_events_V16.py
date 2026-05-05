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
print("جاري تحميل محرك KRF الشامل (V16 - ظواهر الكسوف والاقتران)...")
eph = load('de421.bsp')
ts = load.timescale()
earth = eph['earth']
sun = eph['sun']
moon = eph['moon']

CELESTIAL_TARGETS = {
    'sun': sun, 'moon': moon, 'mercury': eph['mercury barycenter'],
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
app.title = "KRF Eclipse & Event Engine"

app.layout = html.Div(style={'backgroundColor': '#050510', 'color': 'white', 'direction': 'rtl', 'padding': '20px', 'fontFamily': 'Tajawal, Arial'}, children=[
    html.H2("🌒 محرك KRF الشامل (رصد الكسوف، الخسوف، والتعامد)", style={'textAlign': 'center', 'color': '#00ffcc'}),
    html.P("رادار كينماتيكي للتنبؤ بالظواهر الكونية العظمى وتحديد أماكنها على الأرض", style={'textAlign': 'center', 'color': 'gray'}),
    
    html.Div(style={'backgroundColor': '#111', 'padding': '20px', 'borderRadius': '10px', 'display': 'flex', 'gap': '15px', 'justifyContent': 'center', 'flexWrap': 'wrap', 'marginBottom': '20px'}, children=[
        dcc.Dropdown(id='event-body', options=[
            {'label': 'الشمس ☀️ (يتضمن كسوف/خسوف)', 'value': 'sun'}, 
            {'label': 'القمر 🌙 (يتضمن كسوف/خسوف)', 'value': 'moon'},
            {'label': 'المشتري 🪐 (تعامد واقتران)', 'value': 'jupiter'}, 
            {'label': 'المريخ 🔴', 'value': 'mars'},
            {'label': 'الزهرة ☄️', 'value': 'venus'}, 
            {'label': 'نجم القطب 🌟', 'value': 'polaris'}
        ], value='sun', clearable=False, style={'width': '250px', 'color': 'black'}),
        dcc.DatePickerRange(id='date-range', start_date=datetime.now().date(), end_date=(datetime.now() + timedelta(days=365)).date()),
        html.Button("🚀 مسح فلكي شامل", id='btn-find', n_clicks=0, style={'backgroundColor': '#00cc66', 'color': 'white', 'fontWeight': 'bold', 'padding': '10px 20px', 'borderRadius': '5px', 'cursor': 'pointer'})
    ]),

    dcc.Graph(id='earth-map', style={'height': '50vh', 'marginBottom': '20px'}),

    html.Div(id='results-container', children=[
        html.H4("الظواهر الفلكية المرصودة (KRF Events):", style={'color': 'gold'}),
        dash_table.DataTable(id='events-table', columns=[
            {"name": "التاريخ والوقت (UTC)", "id": "time"},
            {"name": "اسم الظاهرة", "id": "type"},
            {"name": "مكان الظاهرة على الأرض", "id": "location"},
            {"name": "الارتفاع الكعبوي (KRF)", "id": "alt"},
            {"name": "الوصف الكينماتيكي", "id": "desc"}
        ], style_header={'backgroundColor': '#111', 'color': 'gold', 'fontWeight': 'bold'}, 
           style_cell={'backgroundColor': '#050510', 'color': 'white', 'textAlign': 'right', 'padding': '10px', 'whiteSpace': 'normal'},
           page_size=15)
    ])
])

# ==========================================
# 3. محرك صيد الظواهر (Event Hunter Algorithm)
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
    
    # دقة الفحص: نقطة كل 30 دقيقة لضمان عدم تفويت لحظة الكسوف/التعامد
    total_minutes = int((end_dt - start_dt).total_seconds() // 60)
    times_dt = [start_dt + timedelta(minutes=m) for m in range(0, total_minutes, 30)]
    t_array = ts.from_datetimes(times_dt)
    
    # 1. إحداثيات الجرم المختار بالنسبة للأرض
    apparent = earth.at(t_array).observe(target).apparent()
    subpoint = wgs84.subpoint(apparent)
    lats = subpoint.latitude.degrees
    lons = subpoint.longitude.degrees
    
    # 2. إحداثيات الشمس والقمر الأساسية (لرصد الكسوف والخسوف والاقترانات)
    sun_app = earth.at(t_array).observe(sun).apparent()
    moon_app = earth.at(t_array).observe(moon).apparent()
    
    # الزاوية الفاصلة بين الجرم والشمس (Angular Separation)
    sep_sun_target = apparent.separation_from(sun_app).degrees
    sep_sun_moon = sun_app.separation_from(moon_app).degrees
    
    # 3. حسابات KRF (الارتفاع بالنسبة للكعبة)
    target_vec = apparent.frame_xyz(true_equator_and_equinox_of_date).au
    kaaba_vec = earth.at(t_array).observe(kaaba).frame_xyz(true_equator_and_equinox_of_date).au
    rel_vec = target_vec - kaaba_vec
    X, Y, Z = rel_vec[0], rel_vec[1], rel_vec[2]
    lst_rad = t_array.gast * (np.pi / 12.0) + np.radians(KAABA_LON)
    z_up = X * np.cos(np.radians(KAABA_LAT)) * np.cos(lst_rad) + Y * np.cos(np.radians(KAABA_LAT)) * np.sin(lst_rad) + Z * np.sin(np.radians(KAABA_LAT))
    alt_krf = np.degrees(np.arcsin(np.clip(z_up / np.sqrt(X**2 + Y**2 + Z**2), -1.0, 1.0)))

    events_list = []
    map_lats, map_lons, map_texts = [], [], []

    # دالة مساعدة لإيجاد "النقاط الدنيا/القصوى" (Local Minima/Maxima)
    def find_peaks(arr, is_min=True):
        if is_min:
            return np.where((arr[1:-1] < arr[:-2]) & (arr[1:-1] < arr[2:]))[0] + 1
        return np.where((arr[1:-1] > arr[:-2]) & (arr[1:-1] > arr[2:]))[0] + 1

    # --- أ. رصد الكسوف والخسوف (إذا كان المختار شمس أو قمر) ---
    if body_name in ['sun', 'moon']:
        # الكسوف (الزاوية بين الشمس والقمر تقترب من الصفر)
        eclipse_peaks = find_peaks(sep_sun_moon, is_min=True)
        for i in eclipse_peaks:
            if sep_sun_moon[i] < 1.5:  # إذا كانت المسافة الزاوية أقل من 1.5 درجة (كسوف محتمل)
                events_list.append((i, "🌑 كسوف الشمس (Solar Eclipse / المحاق)", "القمر يمر بين الأرض والشمس. النقطة الجغرافية توضح المكان الذي يقع تحت مركز الظاهرة مباشرة."))
                
        # الخسوف (الزاوية بين الشمس والقمر تقترب من 180)
        lunar_eclipse_diff = np.abs(sep_sun_moon - 180.0)
        lunar_peaks = find_peaks(lunar_eclipse_diff, is_min=True)
        for i in lunar_peaks:
            if lunar_eclipse_diff[i] < 1.5: # بدر كامل في منطقة الظل
                events_list.append((i, "🌕 خسوف القمر (Lunar Eclipse / البدر التام)", "الأرض تقع تماماً بين الشمس والقمر. تظهر هذه النقطة على الخريطة المكان الذي يكون فيه القمر في كبد السماء أثناء الخسوف."))

    # --- ب. رصد الاقتران الكوكبي (إذا كان المختار كوكباً) ---
    if body_name not in ['sun', 'moon', 'polaris']:
        conj_peaks = find_peaks(sep_sun_target, is_min=True)
        for i in conj_peaks:
            if sep_sun_target[i] < 5.0: # الكوكب قريب جداً من الشمس ظاهرياً
                events_list.append((i, f"✨ اقتران {body_name} مع الشمس", "الكوكب يمر بالقرب من خط رؤية الشمس، مما يعني أنه لا يمكن رصده ليلاً. هذه ظاهرة اقتران (Conjunction)."))

    # --- ج. الانقلابات وعبور الاستواء ---
    lat_diff = np.diff(np.sign(lats))
    for i in np.where(lat_diff != 0)[0]:
        events_list.append((i, "🌐 عبور استوائي (Equator Crossing)", "الجرم يتعامد تماماً على خط الاستواء الأرضي."))

    peaks_north = find_peaks(lats, is_min=False)
    for i in peaks_north:
        if lats[i] > 20: events_list.append((i, "⬆️ أقصى ميل شمالي", "الجرم يصل لأقصى ارتفاع كينماتيكي شمال خط الاستواء."))

    peaks_south = find_peaks(lats, is_min=True)
    for i in peaks_south:
        if lats[i] < -20: events_list.append((i, "⬇️ أقصى ميل جنوبي", "الجرم يصل لأقصى انخفاض كينماتيكي جنوب خط الاستواء."))

    # --- د. التعامد الكعبوي (KRF Zenith) ---
    krf_peaks = find_peaks(alt_krf, is_min=False)
    for i in krf_peaks:
        if alt_krf[i] > 89.0:
            events_list.append((i, "🕋 تعامد كعبوي (KRF Zenith)", f"تطابق محوري مطلق! الجرم فوق الكعبة بارتفاع {alt_krf[i]:.2f}°. ينعدم الظل تماماً في مكة."))

    # تصفية وترتيب الأحداث
    events_list.sort(key=lambda x: x[0])
    table_data = []
    last_event_day = {}
    
    for idx, event_name, desc in events_list:
        dt = times_dt[idx]
        day_key = f"{dt.date()}_{event_name[:5]}" # مفتاح لمنع التكرار في نفس اليوم
        if day_key in last_event_day: continue
        last_event_day[day_key] = True
        
        lat, lon = lats[idx], lons[idx]
        map_lats.append(lat); map_lons.append(lon)
        # تحديد لون النقطة حسب نوع الظاهرة
        color = 'gold'
        if 'كسوف' in event_name: color = 'black'
        elif 'خسوف' in event_name: color = 'red'
        elif 'تعامد' in event_name: color = 'cyan'
        
        map_texts.append(f"{event_name}<br>{dt.strftime('%Y-%m-%d %H:%M')}")
        
        table_data.append({
            "time": dt.strftime('%Y-%m-%d %H:%M'),
            "type": event_name,
            "location": f"Lat: {lat:.2f}° | Lon: {lon:.2f}°",
            "alt": f"{alt_krf[idx]:.2f}°",
            "desc": desc
        })

    # رسم الخريطة
    fig_map = go.Figure()
    fig_map.add_trace(go.Scattergeo(
        lon=map_lons, lat=map_lats, text=map_texts, mode='markers',
        marker=dict(size=10, color='gold', symbol='star', line=dict(width=1, color='white'))
    ))
    fig_map.add_trace(go.Scattergeo(
        lon=[KAABA_LON], lat=[KAABA_LAT], text=["الكعبة المشرفة (KRF Origin)"], mode='markers',
        marker=dict(size=14, color='cyan', symbol='cross', line=dict(width=2, color='white'))
    ))
    fig_map.update_layout(
        title=f"خريطة الظواهر الكونية لـ {body_name.capitalize()}",
        geo=dict(projection_type="orthographic", showocean=True, oceancolor="#001525", showland=True, landcolor="#1a2b1a", showcountries=True, bgcolor="#050510"),
        template='plotly_dark', paper_bgcolor='#050510', margin=dict(t=40, b=0, l=0, r=0)
    )

    return table_data, fig_map

if __name__ == '__main__':
    print("🚀 تم تشغيل محرك الكسوف والخسوف الشامل (V16)!")
    app.run(debug=True, host='127.0.0.1', port=8050)