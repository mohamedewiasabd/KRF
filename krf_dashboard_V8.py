import dash
from dash import dcc, html
from dash.dependencies import Input, Output, State
import plotly.graph_objects as go
from skyfield.api import load, wgs84, Star
import math
from datetime import datetime

# ==========================================
# 1. تهيئة البيانات الفلكية
# ==========================================
print("جاري تحميل محرك KRF المطلق (Absolute Origin)...")
eph = load('de421.bsp')
ts = load.timescale()
earth = eph['earth']

# الكعبة المشرفة (نقطة الأصل المطلقة 0,0,0)
KAABA_LAT, KAABA_LON = 21.4225, 39.8262
kaaba_origin = earth + wgs84.latlon(KAABA_LAT, KAABA_LON)

polaris_target = Star(ra_hours=(2, 31, 49.09), dec_degrees=(89, 15, 50.8))

CELESTIAL_BODIES = {
    'الشمس ☀️': {'target': eph['sun'], 'color': '#ffcc00', 'size': 20, 'symbol': 'circle'},
    'القمر 🌙': {'target': eph['moon'], 'color': '#e6e6e6', 'size': 18, 'symbol': 'circle'},
    'المشتري 🪐': {'target': eph['jupiter barycenter'], 'color': '#ff8800', 'size': 14, 'symbol': 'circle'},
    'الزهرة ☄️': {'target': eph['venus barycenter'], 'color': '#ff99cc', 'size': 14, 'symbol': 'circle'},
    'زحل 🪐': {'target': eph['saturn barycenter'], 'color': '#ccbb99', 'size': 14, 'symbol': 'circle'},
    'نجم القطب 🌟': {'target': polaris_target, 'color': '#ffffff', 'size': 10, 'symbol': 'star'}
}

# حساب متجه المستخدم (موقعك) بالنسبة للكعبة المشرفة
def calculate_user_vector_from_kaaba(user_lat, user_lon):
    lat1, lon1 = math.radians(KAABA_LAT), math.radians(KAABA_LON)
    lat2, lon2 = math.radians(user_lat), math.radians(user_lon)
    dlon = lon2 - lon1
    
    # المسافة الزاوية (بعد المستخدم عن السمت الكعبوي)
    a = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    angular_distance = math.degrees(2 * math.asin(math.sqrt(a)))
    
    # اتجاه المستخدم (السمت) انطلاقاً من الكعبة
    y = math.sin(dlon) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    bearing_from_kaaba = (math.degrees(math.atan2(y, x)) + 360) % 360
    
    return angular_distance, bearing_from_kaaba

# ==========================================
# 2. بناء الواجهة
# ==========================================
app = dash.Dash(__name__)
app.title = "KRF Absolute V8"

app.layout = html.Div(style={'backgroundColor': '#050510', 'color': 'white', 'fontFamily': 'Tajawal, Arial', 'direction': 'rtl', 'height': '100vh', 'padding': '10px', 'display': 'flex', 'flexDirection': 'column'}, children=[
    
    html.H2("🕋 محطة الإطار الكعبوي المطلق (Absolute KRF - V8)", style={'textAlign': 'center', 'color': '#00ffcc', 'margin': '5px'}),
    html.P("الكعبة هي المركز (0,0). الراصد الفرعي يُحسب كمتجه داخل الإطار.", style={'textAlign': 'center', 'color': 'gray', 'margin': '0 0 10px 0'}),
    
    html.Div(style={'padding': '15px', 'backgroundColor': '#111', 'borderRadius': '10px', 'display': 'flex', 'justifyContent': 'center', 'gap': '15px'}, children=[
        html.Div([
            html.Label("📍 موقعك (نقطة فرعية) - خط العرض: ", style={'fontWeight': 'bold'}),
            dcc.Input(id='user-lat', type='number', value=30.0444, step=0.0001, style={'width': '80px', 'textAlign': 'center', 'marginRight': '5px'}),
        ]),
        html.Div([
            html.Label("خط الطول: ", style={'fontWeight': 'bold'}),
            dcc.Input(id='user-lon', type='number', value=31.2357, step=0.0001, style={'width': '80px', 'textAlign': 'center', 'marginRight': '5px'}),
        ])
    ]),
    
    html.Div(id='live-time-text', style={'fontSize': '18px', 'textAlign': 'center', 'margin': '10px'}),
    
    html.Div(style={'flex': '1', 'position': 'relative'}, children=[
        dcc.Graph(id='radar-graph', style={'height': '100%', 'width': '100%', 'position': 'absolute'}, config={'displayModeBar': False})
    ]),
    
    dcc.Interval(id='timer', interval=1000, n_intervals=0)
])

# ==========================================
# 3. محرك الرصد (المتجهات)
# ==========================================
@app.callback(
    [Output('radar-graph', 'figure'), Output('live-time-text', 'children')],
    [Input('timer', 'n_intervals'), Input('user-lat', 'value'), Input('user-lon', 'value')]
)
def update_dashboard(n, user_lat, user_lon):
    t = ts.now()
    time_str = f"⏱️ التوقيت اللحظي: {datetime.now().strftime('%Y-%m-%d | %H:%M:%S')}"
    
    lat = float(user_lat) if user_lat is not None else KAABA_LAT
    lon = float(user_lon) if user_lon is not None else KAABA_LON
    
    # تهيئة الراصد الفرعي (فقط لحساب الاستنتاج النهائي للمقارنة)
    user_location = earth + wgs84.latlon(lat, lon)
    obs_kaaba = kaaba_origin.at(t)
    obs_user = user_location.at(t)
    
    # حساب متجه المستخدم بالنسبة للكعبة
    user_ang_dist, user_bearing = calculate_user_vector_from_kaaba(lat, lon)

    fig = go.Figure()

    # رسم الأجرام السماوية (مواقعها الأساسية في KRF)
    for name, props in CELESTIAL_BODIES.items():
        # 1. إحداثيات الجرم في إطار الكعبة (Absolute KRF)
        kaaba_astrometric = obs_kaaba.observe(props['target']).apparent()
        alt_k, az_k, _ = kaaba_astrometric.altaz()
        
        # 2. إحداثيات الجرم في إطار المستخدم (Local Sub-frame)
        user_astrometric = obs_user.observe(props['target']).apparent()
        alt_u, az_u, _ = user_astrometric.altaz()
        
        if alt_k.degrees < 0: continue # لا ترسم الأجرام تحت أفق الكعبة
        
        # الرسم يتم بناءً على إطار الكعبة
        r = 90 - alt_k.degrees
        
        hover_text = (
            f"<b>{name}</b><br><br>"
            f"<u>إحداثيات الإطار المطلق (KRF)</u>:<br>"
            f"السمت من الكعبة: {az_k.degrees:.2f}°<br>"
            f"الارتفاع عن الكعبة: {alt_k.degrees:.2f}°<br><br>"
            f"<u>إحداثيات الراصد الفرعي (موقعك)</u>:<br>"
            f"السمت المحلي: {az_u.degrees:.2f}°<br>"
            f"الارتفاع المحلي: {alt_u.degrees:.2f}°"
        )
        
        fig.add_trace(go.Scatterpolar(
            r=[r], theta=[az_k.degrees], mode='markers+text',
            marker=dict(size=props['size'], color=props['color'], symbol=props['symbol'], line=dict(color='gray', width=1)),
            text=[name], textposition="bottom center", textfont=dict(color=props['color'], size=14),
            hoverinfo='text', hovertext=hover_text, name=name, cliponaxis=False
        ))

    # رسم موقع المستخدم (الراصد الفرعي) كمتجه على رادار الكعبة
    fig.add_trace(go.Scatterpolar(
        r=[user_ang_dist], theta=[user_bearing], mode='markers+text',
        marker=dict(size=14, color='#00aaff', symbol='diamond', line=dict(color='white', width=1)),
        text=["موقعك (راصد فرعي)"], textposition="top center", textfont=dict(color='#00aaff', size=14, weight='bold'),
        hoverinfo='text', hovertext=f"<b>نقطة الراصد الفرعي</b><br>المسافة الزاوية من الكعبة: {user_ang_dist:.2f}°<br>الاتجاه من الكعبة: {user_bearing:.2f}°",
        name='موقع المستخدم', cliponaxis=False
    ))
    
    # رسم خط يربط بين الكعبة وموقع المستخدم (Vector Line)
    fig.add_trace(go.Scatterpolar(
        r=[0, user_ang_dist], theta=[user_bearing, user_bearing], mode='lines',
        line=dict(color='#00aaff', width=1, dash='dot'), hoverinfo='none', showlegend=False
    ))

    # رسم الكعبة (مركز الكون)
    fig.add_trace(go.Scatterpolar(
        r=[0], theta=[0], mode='markers+text',
        marker=dict(size=18, color='gold', symbol='square', line=dict(color='white', width=2)),
        text=["الكعبة (0,0)"], textposition="bottom center", textfont=dict(color='gold', size=16, weight='bold'),
        hoverinfo='text', hovertext="مركز الإطار المرجعي المطلق", name='الكعبة', cliponaxis=False
    ))

    fig.update_layout(
        template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        polar=dict(
            bgcolor='#001100',
            angularaxis=dict(direction="clockwise", rotation=90, ticktext=['شمال', 'شمال شرق', 'شرق', 'جنوب شرق', 'جنوب', 'جنوب غرب', 'غرب', 'شمال غرب'], tickvals=[0, 45, 90, 135, 180, 225, 270, 315], color='white', gridcolor='#004d00'),
            radialaxis=dict(range=[0, 90], ticktext=['90°', '75°', '60°', '45°', '30°', '15°', '0° (الأفق)'], tickvals=[0, 15, 30, 45, 60, 75, 90], color='white', gridcolor='#004d00', angle=22.5)
        ),
        showlegend=False, margin=dict(t=20, b=20, l=20, r=20), transition_duration=0
    )

    return fig, time_str

if __name__ == '__main__':
    print("🚀 تم تشغيل محرك KRF المطلق (V8)!")
    app.run(debug=False)