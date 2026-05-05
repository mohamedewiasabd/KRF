import dash
from dash import dcc, html
from dash.dependencies import Input, Output, State
import plotly.graph_objects as go
from skyfield.api import load, wgs84, Star
import numpy as np
from datetime import datetime, timedelta, timezone
from skyfield.framelib import true_equator_and_equinox_of_date

# ==========================================
# 1. تهيئة محرك البيانات الضخمة والنظام الشمسي
# ==========================================
print("جاري تحميل محرك KRF الكوني (V13)...")
eph = load('de421.bsp')
ts = load.timescale()
earth = eph['earth']

# تعريف الأجرام السماوية
CELESTIAL_TARGETS = {
    'sun': eph['sun'],
    'moon': eph['moon'],
    'mercury': eph['mercury barycenter'],
    'venus': eph['venus barycenter'],
    'mars': eph['mars barycenter'],
    'jupiter': eph['jupiter barycenter'],
    'saturn': eph['saturn barycenter'],
    'uranus': eph['uranus barycenter'],
    'neptune': eph['neptune barycenter'],
    # نجم القطب (Polaris) بإحداثيات J2000
    'polaris': Star(ra_hours=(2, 31, 49.09), dec_degrees=(89, 15, 50.8))
}

KAABA_LAT, KAABA_LON = 21.4225, 39.8262
kaaba = earth + wgs84.latlon(KAABA_LAT, KAABA_LON)

# ==========================================
# 2. منطقة معادلات KRF الكونية (Vectors & Matrices)
# ==========================================
def my_custom_krf_model(target_geo_vector, kaaba_geo_vector, t_array):
    """
    التحويل الكعبوي النقي (V13) - يستنتج الارتفاع والسمت معاً.
    """
    # 1. عملية الإزاحة (Translation)
    krf_vector = target_geo_vector - kaaba_geo_vector
    X, Y, Z = krf_vector[0], krf_vector[1], krf_vector[2]
    
    # 2. إعداد زوايا الدوران 
    kaaba_lat = np.radians(KAABA_LAT)
    kaaba_lon = np.radians(KAABA_LON)
    
    gast_rad = t_array.gast * (np.pi / 12.0)
    lst_rad = gast_rad + kaaba_lon
    
    # 3. مصفوفة الدوران الفراغية الكاملة (ENU: East, North, Up)
    x_east  = -X * np.sin(lst_rad) + Y * np.cos(lst_rad)
    y_north = -X * np.sin(kaaba_lat) * np.cos(lst_rad) - Y * np.sin(kaaba_lat) * np.sin(lst_rad) + Z * np.cos(kaaba_lat)
    z_up    =  X * np.cos(kaaba_lat) * np.cos(lst_rad) + Y * np.cos(kaaba_lat) * np.sin(lst_rad) + Z * np.sin(kaaba_lat)
            
    R_norm = np.sqrt(x_east**2 + y_north**2 + z_up**2)
    
    # 4. النتيجة النهائية (الارتفاع والسمت)
    predicted_altitude = np.degrees(np.arcsin(np.clip(z_up / R_norm, -1.0, 1.0)))
    
    # السمت من الشمال باتجاه الشرق (0 إلى 360)
    predicted_azimuth = (np.degrees(np.arctan2(x_east, y_north)) + 360) % 360
    
    return predicted_altitude, predicted_azimuth

# ==========================================
# 3. بناء واجهة التحليل الكوني
# ==========================================
app = dash.Dash(__name__)
app.title = "KRF Cosmic Engine"

app.layout = html.Div(style={'backgroundColor': '#050510', 'color': 'white', 'fontFamily': 'Tajawal, Arial', 'direction': 'rtl', 'padding': '20px'}, children=[
    
    html.H2("🌌 محرك KRF الكوني (الظواهر والكواكب)", style={'textAlign': 'center', 'color': '#00ffcc'}),
    html.P("محاكاة الأنيما الشمسية، الحركة التراجعية للكواكب، وتزيح النجوم.", style={'textAlign': 'center', 'color': 'gray'}),
    
    html.Div(style={'backgroundColor': '#111', 'padding': '20px', 'borderRadius': '10px', 'display': 'flex', 'gap': '15px', 'justifyContent': 'center', 'flexWrap': 'wrap', 'marginBottom': '20px'}, children=[
        html.Div([
            html.Label("الجرم السماوي: ", style={'fontWeight': 'bold'}),
            dcc.Dropdown(id='body-select', options=[
                {'label': 'الشمس ☀️ (الأنيما)', 'value': 'sun'},
                {'label': 'القمر 🌙 (الديناميكا)', 'value': 'moon'},
                {'label': 'نجم القطب 🌟 (المبادرة)', 'value': 'polaris'},
                {'label': 'المشتري 🪐 (الحركة التراجعية)', 'value': 'jupiter'},
                {'label': 'المريخ 🔴', 'value': 'mars'},
                {'label': 'الزهرة ☄️', 'value': 'venus'},
                {'label': 'عطارد 🌑', 'value': 'mercury'},
                {'label': 'زحل 🪐', 'value': 'saturn'},
                {'label': 'أورانوس 🪐', 'value': 'uranus'},
                {'label': 'نبتون 🔵', 'value': 'neptune'}
            ], value='sun', clearable=False, style={'width': '200px', 'color': 'black'})
        ]),
        html.Div([
            html.Label("الأيام: ", style={'fontWeight': 'bold'}),
            dcc.Input(id='days-count', type='number', value=365, min=1, style={'width': '80px', 'textAlign': 'center'})
        ]),
        html.Div([
            html.Label("دقة العينة (نقطة كل X دقيقة): ", style={'fontWeight': 'bold'}),
            dcc.Input(id='step-minutes', type='number', value=1440, min=1, style={'width': '80px', 'textAlign': 'center'})
        ]),
        html.Button('🚀 توليد المسار والمطابقة', id='btn-analyze', n_clicks=0, style={'backgroundColor': '#00cc66', 'color': 'white', 'fontWeight': 'bold', 'border': 'none', 'borderRadius': '5px', 'padding': '10px 20px', 'cursor': 'pointer'})
    ]),
    
    html.Div(id='stats-area', style={'textAlign': 'center', 'margin': '15px', 'fontSize': '18px', 'color': 'gold', 'fontWeight': 'bold'}),
    
    html.Div(style={'display': 'flex', 'flexWrap': 'wrap', 'gap': '20px'}, children=[
        # رسم المسار الفراغي (الظواهر الكونية)
        html.Div(style={'flex': '1', 'minWidth': '400px'}, children=[
            dcc.Graph(id='sky-path-graph', style={'height': '50vh'})
        ]),
        # رسم الفارق والمطابقة
        html.Div(style={'flex': '1', 'minWidth': '400px'}, children=[
            dcc.Graph(id='residual-graph', style={'height': '50vh'})
        ])
    ])
])

# ==========================================
# 4. معالجة البيانات والظواهر
# ==========================================
from skyfield.errors import EphemerisRangeError

@app.callback(
    [Output('sky-path-graph', 'figure'), Output('residual-graph', 'figure'), Output('stats-area', 'children')],
    [Input('btn-analyze', 'n_clicks')],
    [State('body-select', 'value'), State('days-count', 'value'), State('step-minutes', 'value')]
)
def run_analysis(n_clicks, body_name, days, step_min):
    try:
        target = CELESTIAL_TARGETS[body_name]
        
        now = datetime.now(timezone.utc)
        total_minutes = days * 24 * 60
        times_dt = [now + timedelta(minutes=m) for m in range(0, total_minutes, step_min)]
        t_array = ts.from_datetimes(times_dt)
        
        # حساب بيانات JPL المرجعية
        astrometric = kaaba.at(t_array).observe(target)
        apparent = astrometric.apparent()
        alt_jpl, az_jpl, _ = apparent.altaz()
        alt_jpl_deg = alt_jpl.degrees
        az_jpl_deg = az_jpl.degrees
        
        # تغذية محرك KRF بالمتجهات
        target_geo_vector = earth.at(t_array).observe(target).apparent().frame_xyz(true_equator_and_equinox_of_date).au
        kaaba_geo_vector = earth.at(t_array).observe(kaaba).frame_xyz(true_equator_and_equinox_of_date).au
        
        alt_custom, az_custom = my_custom_krf_model(target_geo_vector, kaaba_geo_vector, t_array)

        # حساب الفارق (مع معالجة التفاف السمت 360-0)
        delta_alt = alt_jpl_deg - alt_custom
        delta_az = (az_jpl_deg - az_custom + 180) % 360 - 180
        
        max_err_alt, mean_err_alt = np.max(np.abs(delta_alt)), np.mean(np.abs(delta_alt))
        max_err_az, mean_err_az = np.max(np.abs(delta_az)), np.mean(np.abs(delta_az))
        
        stats_text = f"نقطة: {len(t_array)} | خطأ الارتفاع الأقصى: {max_err_alt:.5f}° | خطأ السمت الأقصى: {max_err_az:.5f}°"
        
        # 1. رسم الظاهرة الكونية (Sky Path)
        fig_path = go.Figure()
        fig_path.add_trace(go.Scatter(x=az_custom, y=alt_custom, mode='markers+lines', marker=dict(size=4, color='#00ffcc'), line=dict(color='rgba(0, 255, 204, 0.5)', width=1)))
        
        fig_path.update_layout(
            title=f"المسار الفراغي (Sky Path) لـ {body_name.capitalize()}",
            template='plotly_dark', paper_bgcolor='#050510', plot_bgcolor='#0a0a1a',
            xaxis_title="السمت (Azimuth)", yaxis_title="الارتفاع (Altitude)",
            xaxis=dict(autorange="reversed") # عكس المحور ليتطابق مع شكل السماء الحقيقي
        )
        
        # 2. رسم الفوارق (Residuals)
        fig_res = go.Figure()
        fig_res.add_trace(go.Scatter(x=times_dt, y=delta_alt, mode='lines', name='خطأ الارتفاع (Alt Delta)', line=dict(color='#ff4444', width=1)))
        fig_res.add_trace(go.Scatter(x=times_dt, y=delta_az, mode='lines', name='خطأ السمت (Az Delta)', line=dict(color='#ffaa00', width=1, dash='dot')))
        
        fig_res.add_hline(y=0, line_dash="dash", line_color="lime", annotation_text="تطابق KRF 100%")
        fig_res.update_layout(
            title="الفارق الزاوي (KRF vs JPL)",
            template='plotly_dark', paper_bgcolor='#050510', plot_bgcolor='#110000',
            xaxis_title="الوقت", yaxis_title="الفارق (درجة)"
        )

        return fig_path, fig_res, stats_text

    except EphemerisRangeError:
        error_msg = "⚠️ خطأ زمني: ملف de421.bsp يدعم التواريخ حتى عام 2053 فقط. يرجى إدخال عدد أيام أقل."
        empty_fig = go.Figure().update_layout(template='plotly_dark', paper_bgcolor='#050510', plot_bgcolor='#0a0a1a')
        return empty_fig, empty_fig, error_msg

# أهم جزء لتشغيل السيرفر! تأكد من وجوده في نهاية الملف
if __name__ == '__main__':
    print("🚀 تم تشغيل المحرك الكوني (V13) بنجاح!")
    app.run(debug=True, host='127.0.0.1', port=8050)