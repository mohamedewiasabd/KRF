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
print("جاري تحميل محرك KRF الأكاديمي (V17 - التفسير الكينماتيكي الدقيق)...")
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
# 2. الواجهة التفاعلية (Academic UI)
# ==========================================
app = dash.Dash(__name__)
app.title = "KRF Academic Event Engine"

app.layout = html.Div(style={'backgroundColor': '#050510', 'color': 'white', 'direction': 'rtl', 'padding': '20px', 'fontFamily': 'Tajawal, Arial'}, children=[
    html.H2("🔭 محرك KRF الأكاديمي (تحليل الظواهر والميكانيكا السماوية)", style={'textAlign': 'center', 'color': '#00ffcc'}),
    html.P("توليد جداول بحثية مفصلة للظواهر الكينماتيكية وتفسيرها الرياضي", style={'textAlign': 'center', 'color': 'gray'}),
    
    html.Div(style={'backgroundColor': '#111', 'padding': '20px', 'borderRadius': '10px', 'display': 'flex', 'gap': '15px', 'justifyContent': 'center', 'flexWrap': 'wrap', 'marginBottom': '20px'}, children=[
        dcc.Dropdown(id='event-body', options=[
            {'label': 'الشمس ☀️ (كسوف، اعتدال، تعامد)', 'value': 'sun'}, 
            {'label': 'القمر 🌙 (خسوف، وقوف قمري)', 'value': 'moon'},
            {'label': 'المشتري 🪐 (اقتران وتعامد)', 'value': 'jupiter'}, 
            {'label': 'المريخ 🔴', 'value': 'mars'},
            {'label': 'الزهرة ☄️', 'value': 'venus'}, 
            {'label': 'نجم القطب 🌟', 'value': 'polaris'}
        ], value='sun', clearable=False, style={'width': '280px', 'color': 'black'}),
        dcc.DatePickerRange(id='date-range', start_date=datetime.now().date(), end_date=(datetime.now() + timedelta(days=365)).date()),
        html.Button("🔬 توليد التقرير البحثي", id='btn-find', n_clicks=0, style={'backgroundColor': '#00cc66', 'color': 'white', 'fontWeight': 'bold', 'padding': '10px 20px', 'borderRadius': '5px', 'cursor': 'pointer'})
    ]),

    dcc.Graph(id='earth-map', style={'height': '50vh', 'marginBottom': '20px'}),

    html.Div(id='results-container', children=[
        html.H4("الجدول التحليلي للظواهر ( جاهز للتصدير البحثي ):", style={'color': 'gold'}),
        dash_table.DataTable(id='events-table', columns=[
            {"name": "التاريخ (UTC)", "id": "time"},
            {"name": "الظاهرة", "id": "type"},
            {"name": "التعامد (Lat/Lon)", "id": "location"},
            {"name": "الارتفاع(KRF)", "id": "alt"},
            {"name": "الشرح الكينماتيكي والفيزيائي المفصل", "id": "desc"}
        ],
        export_format='csv',
           style_header={'backgroundColor': '#111', 'color': 'gold', 'fontWeight': 'bold'}, 
           style_cell={'backgroundColor': '#050510', 'color': 'white', 'textAlign': 'right', 'padding': '15px', 'whiteSpace': 'normal', 'lineHeight': '1.5'},
           style_data={'borderBottom': '1px solid #333'},
           page_size=20)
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
    
    total_minutes = int((end_dt - start_dt).total_seconds() // 60)
    times_dt = [start_dt + timedelta(minutes=m) for m in range(0, total_minutes, 30)]
    t_array = ts.from_datetimes(times_dt)
    
    apparent = earth.at(t_array).observe(target).apparent()
    subpoint = wgs84.subpoint(apparent)
    lats = subpoint.latitude.degrees
    lons = subpoint.longitude.degrees
    
    sun_app = earth.at(t_array).observe(sun).apparent()
    moon_app = earth.at(t_array).observe(moon).apparent()
    
    sep_sun_target = apparent.separation_from(sun_app).degrees
    sep_sun_moon = sun_app.separation_from(moon_app).degrees
    
    target_vec = apparent.frame_xyz(true_equator_and_equinox_of_date).au
    kaaba_vec = earth.at(t_array).observe(kaaba).frame_xyz(true_equator_and_equinox_of_date).au
    rel_vec = target_vec - kaaba_vec
    X, Y, Z = rel_vec[0], rel_vec[1], rel_vec[2]
    lst_rad = t_array.gast * (np.pi / 12.0) + np.radians(KAABA_LON)
    z_up = X * np.cos(np.radians(KAABA_LAT)) * np.cos(lst_rad) + Y * np.cos(np.radians(KAABA_LAT)) * np.sin(lst_rad) + Z * np.sin(np.radians(KAABA_LAT))
    alt_krf = np.degrees(np.arcsin(np.clip(z_up / np.sqrt(X**2 + Y**2 + Z**2), -1.0, 1.0)))

    events_list = []
    map_lats, map_lons, map_texts = [], [], []

    def find_peaks(arr, is_min=True):
        if is_min: return np.where((arr[1:-1] < arr[:-2]) & (arr[1:-1] < arr[2:]))[0] + 1
        return np.where((arr[1:-1] > arr[:-2]) & (arr[1:-1] > arr[2:]))[0] + 1

    # نصوص الشرح الأكاديمية المفصلة
    desc_solar_eclipse = "تطابق كينماتيكي ثلاثي الأبعاد حيث يتقاطع مسار القمر مع مستوى الدائرة الكسوفية (Ecliptic). تنعدم الزاوية الفاصلة بين متجهي الشمس والقمر، مما يسقط مخروط الظل القمري (Umbra) على النقطة الجغرافية المرصودة. في إطار KRF، هذا يعني تطابق متجهات الموقع للجرامين في نفس الزاوية الفراغية."
    desc_lunar_eclipse = "اصطفاف محوري تقع فيه الأرض تماماً بين الشمس والقمر (تصل الزاوية الفاصلة إلى 180°). يدخل القمر في مخروط الظل الأرضي. النقطة الجغرافية الموضحة تمثل المكان الذي يبلغ فيه القمر المتخسف أقصى ارتفاع له (نقطة السمت) بالنسبة لراصد أرضي."
    desc_conjunction = "اقتراب زاوي شديد (Conjunction) بين الجرم والشمس (أقل من 5 درجات). كينماتيكياً، يتداخل متجه رؤية الكوكب مع متجه الشمس من منظور الإطار الأرضي/الكعبوي، مما يجعله في حالة احتراق ظاهري (مخفي في وهج الشمس) ويتعذر رصده بصرياً."
    desc_equator = "لحظة تقاطع مسار الجرم السماوي مع مستوى خط الاستواء (ميل استوائي = 0°). بالنسبة للشمس، هذه اللحظة تحدد الاعتدالين (الربيعي أو الخريفي) هندسياً، حيث يتطابق متجه الجرم تماماً مع المستوى الاستوائي، وتتساوى ساعات التشميس كينماتيكياً في نصفي الكرة الأرضية."
    desc_north_peak = "يصل الجرم إلى أقصى إزاحة زاوية موجبة له شمال خط الاستواء. كينماتيكياً، تمثل هذه النقطة انعكاس إشارة المشتقة الأولى للميل الاستوائي من الموجب إلى السالب. بالنسبة للشمس، هذا هو الانقلاب الصيفي حيث تتعامد تماماً على مدار السرطان (خط عرض 23.4°)."
    desc_south_peak = "يصل الجرم إلى أقصى إزاحة زاوية سالبة له جنوب خط الاستواء. كينماتيكياً، هي نقطة توقف الحركة الظاهرية نحو الجنوب وبدء الانعكاس نحو الشمال. بالنسبة للشمس، هذا هو الانقلاب الشتوي وتتعامد فيه هندسياً على مدار الجدي."
    
    if body_name in ['sun', 'moon']:
        eclipse_peaks = find_peaks(sep_sun_moon, is_min=True)
        for i in eclipse_peaks:
            if sep_sun_moon[i] < 1.5:
                events_list.append((i, "🌑 كسوف (محاق)", desc_solar_eclipse))
                
        lunar_eclipse_diff = np.abs(sep_sun_moon - 180.0)
        lunar_peaks = find_peaks(lunar_eclipse_diff, is_min=True)
        for i in lunar_peaks:
            if lunar_eclipse_diff[i] < 1.5:
                events_list.append((i, "🌕 خسوف (بدر تام)", desc_lunar_eclipse))

    if body_name not in ['sun', 'moon', 'polaris']:
        conj_peaks = find_peaks(sep_sun_target, is_min=True)
        for i in conj_peaks:
            if sep_sun_target[i] < 5.0:
                events_list.append((i, f"✨ اقتران كوكبي", desc_conjunction))

    lat_diff = np.diff(np.sign(lats))
    for i in np.where(lat_diff != 0)[0]:
        events_list.append((i, "🌐 عبور استوائي", desc_equator))

    peaks_north = find_peaks(lats, is_min=False)
    for i in peaks_north:
        if lats[i] > 20: events_list.append((i, "⬆️ أقصى ميل شمالي", desc_north_peak))

    peaks_south = find_peaks(lats, is_min=True)
    for i in peaks_south:
        if lats[i] < -20: events_list.append((i, "⬇️ أقصى ميل جنوبي", desc_south_peak))

    krf_peaks = find_peaks(alt_krf, is_min=False)
    for i in krf_peaks:
        if alt_krf[i] > 89.0:
            desc_krf = f"يمثل هذا الحدث (التعامد المطلق) لحظة التطابق الكينماتيكي التام بين متجه الجرم والمحور الرأسي (Z-axis) للإطار الكعبوي (KRF). يبلغ الميل الاستوائي للجرم نفس قيمة خط عرض مكة (21.4225°). رياضياً، تصبح زاوية السمت غير معرفة (Singularity) وينعدم الظل تماماً عند نقطة الأصل."
            events_list.append((i, "🕋 تعامد كعبوي مطلق", desc_krf))

    events_list.sort(key=lambda x: x[0])
    table_data = []
    last_event_day = {}
    
    for idx, event_name, desc in events_list:
        dt = times_dt[idx]
        day_key = f"{dt.date()}_{event_name[:5]}"
        if day_key in last_event_day: continue
        last_event_day[day_key] = True
        
        lat, lon = lats[idx], lons[idx]
        map_lats.append(lat); map_lons.append(lon)
        map_texts.append(f"{event_name}<br>{dt.strftime('%Y-%m-%d %H:%M')}")
        
        table_data.append({
            "time": dt.strftime('%Y-%m-%d %H:%M'),
            "type": event_name,
            "location": f"Lat: {lat:.2f}°\nLon: {lon:.2f}°",
            "alt": f"{alt_krf[idx]:.2f}°",
            "desc": desc
        })

    fig_map = go.Figure()
    fig_map.add_trace(go.Scattergeo(
        lon=map_lons, lat=map_lats, text=map_texts, mode='markers',
        marker=dict(size=10, color='gold', symbol='star', line=dict(width=1, color='white'))
    ))
    fig_map.add_trace(go.Scattergeo(
        lon=[KAABA_LON], lat=[KAABA_LAT], text=["مركز الإطار الكعبوي (KRF Origin)"], mode='markers',
        marker=dict(size=14, color='cyan', symbol='cross', line=dict(width=2, color='white'))
    ))
    fig_map.update_layout(
        title=f"الخريطة الكينماتيكية لظواهر {body_name.capitalize()}",
        geo=dict(projection_type="orthographic", showocean=True, oceancolor="#001525", showland=True, landcolor="#1a2b1a", showcountries=True, bgcolor="#050510"),
        template='plotly_dark', paper_bgcolor='#050510', margin=dict(t=40, b=0, l=0, r=0)
    )

    return table_data, fig_map

if __name__ == '__main__':
    print("🚀 تم تشغيل محرك KRF الأكاديمي (V17)!")
    app.run(debug=True, host='127.0.0.1', port=8050)
