import dash
from dash import dcc, html
from dash.dependencies import Input, Output, State
import plotly.graph_objects as go
from skyfield.api import load, wgs84, Star
from skyfield import almanac
from datetime import datetime, timedelta
import os

# ==========================================
# 1. تهيئة البيانات الفلكية الشاملة
# ==========================================
print("جاري تحميل البيانات الفلكية من JPL Horizons...")
eph = load('de421.bsp')
ts = load.timescale()
earth = eph['earth']
kaaba = earth + wgs84.latlon(21.4225, 39.8262)

polaris_target = Star(ra_hours=(2, 31, 49.09), dec_degrees=(89, 15, 50.8))

CELESTIAL_BODIES = {
    'الشمس ☀️': {'target': eph['sun'], 'color_dark': '#ffcc00', 'color_light': '#e6b800', 'size': 25, 'symbol': 'circle'},
    'القمر 🌙': {'target': eph['moon'], 'color_dark': '#e6e6e6', 'color_light': '#808080', 'size': 20, 'symbol': 'circle'},
    'المشتري 🪐': {'target': eph['jupiter barycenter'], 'color_dark': '#ff8800', 'color_light': '#cc6600', 'size': 15, 'symbol': 'circle'},
    'الزهرة ☄️': {'target': eph['venus barycenter'], 'color_dark': '#ff99cc', 'color_light': '#d11975', 'size': 15, 'symbol': 'circle'},
    'زحل 🪐': {'target': eph['saturn barycenter'], 'color_dark': '#ccbb99', 'color_light': '#998866', 'size': 15, 'symbol': 'circle'},
    'نجم القطب 🌟': {'target': polaris_target, 'color_dark': '#ffffff', 'color_light': '#000000', 'size': 12, 'symbol': 'star'}
}

body_names = [{'label': name, 'value': name} for name in CELESTIAL_BODIES.keys()]

# ==========================================
# 2. بناء الواجهة (Responsive & Fullscreen Layout)
# ==========================================
app = dash.Dash(__name__)
app.title = "KRF Pro V6"

# استخدام Flexbox لملء الشاشة بالكامل
app.layout = html.Div(id='main-container', style={
    'display': 'flex', 'flexDirection': 'column', 'height': '100vh', 'margin': '0', 'padding': '10px',
    'fontFamily': 'Tajawal, Arial', 'direction': 'rtl', 'transition': '0.5s', 'boxSizing': 'border-box'
}, children=[
    
    html.H2("🛰️ محطة الملاحة الكعبوية المتقدمة (KRF - V6)", id='main-title', style={'textAlign': 'center', 'margin': '5px 0'}),
    
    # لوحة التحكم (Control Panel)
    html.Div(id='control-panel', style={
        'padding': '10px', 'borderRadius': '10px', 'boxShadow': '0px 4px 10px rgba(0,0,0,0.3)',
        'display': 'flex', 'flexWrap': 'wrap', 'justifyContent': 'center', 'alignItems': 'center', 'gap': '15px'
    }, children=[
        
        dcc.RadioItems(
            id='theme-toggle',
            options=[{'label': ' 🌙 داكن ', 'value': 'dark'}, {'label': ' ☀️ مضيء ', 'value': 'light'}],
            value='dark', inline=True, style={'fontWeight': 'bold'}
        ),
        
        dcc.Dropdown(
            id='search-dropdown', options=body_names, placeholder="🔍 تتبع جرم معين...",
            clearable=True, style={'width': '220px', 'color': 'black'}
        ),
        
        # خيار رسم المسار المستقبلي
        dcc.Checklist(
            id='show-trajectory',
            options=[{'label': ' 📈 رسم مسار الـ 24 ساعة القادمة', 'value': 'show'}],
            value=[], style={'fontWeight': 'bold', 'color': '#ff4444'}
        ),
        
        dcc.RadioItems(id='time-mode', options=[{'label': 'وقت حي', 'value': 'live'}, {'label': 'تاريخ مخصص', 'value': 'custom'}], value='live', inline=True),
        dcc.Input(id='custom-datetime', type='text', value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), style={'textAlign': 'center', 'width': '160px', 'borderRadius': '5px'}),
        
        html.Button('💾 حفظ السجل', id='btn-save-log', n_clicks=0, style={'backgroundColor': '#00cc66', 'color': 'white', 'padding': '5px 15px', 'cursor': 'pointer', 'fontWeight': 'bold', 'borderRadius': '5px', 'border': 'none'}),
        
        html.Div("📸 استخدم أيقونة الكاميرا في الرادار لتصدير صورة عالية الدقة", style={'fontSize': '12px', 'color': 'gray', 'marginLeft': 'auto'})
    ]),
    
    html.Div(id='msg-area', style={'textAlign': 'center', 'fontWeight': 'bold', 'margin': '5px'}),
    html.Div(id='live-time-text', style={'fontSize': '18px', 'textAlign': 'center', 'marginBottom': '5px'}),
    
    # مساحة الرادار (تتمدد لملء الفراغ المتبقي)
    html.Div(style={'flex': '1', 'position': 'relative'}, children=[
        dcc.Graph(
            id='radar-graph', 
            style={'height': '100%', 'width': '100%', 'position': 'absolute', 'top': '0', 'left': '0'},
            responsive=True, # تفعيل التجاوب مع حجم الشاشة
            config={
                'displayModeBar': True,
                'displaylogo': False,
                'modeBarButtonsToRemove': ['zoom2d', 'pan2d', 'select2d', 'lasso2d'],
                'toImageButtonOptions': {'format': 'png', 'filename': 'KRF_Radar_Export', 'height': 1200, 'width': 1200, 'scale': 2}
            }
        )
    ]),
    
    dcc.Interval(id='timer', interval=1000, n_intervals=0)
])

# ==========================================
# 3. المحرك الحسابي (تنبؤات، مسارات، سرعات)
# ==========================================
@app.callback(
    [Output('radar-graph', 'figure'), Output('live-time-text', 'children'), Output('msg-area', 'children'), Output('main-container', 'style'), Output('control-panel', 'style'), Output('main-title', 'style')],
    [Input('timer', 'n_intervals'), Input('btn-save-log', 'n_clicks'), Input('theme-toggle', 'value'), Input('search-dropdown', 'value'), Input('show-trajectory', 'value')],
    [State('time-mode', 'value'), State('custom-datetime', 'value')]
)
def update_dashboard(n, n_clicks, theme, search_val, show_traj, time_mode, custom_dt_str):
    ctx = dash.callback_context
    triggered_id = ctx.triggered[0]['prop_id'].split('.')[0] if ctx.triggered else None

    # الثيمات
    if theme == 'dark':
        bg_color, text_color, panel_bg, grid_color, radar_bg = '#050510', 'white', '#111111', '#004d00', '#001a00'
        template_name = 'plotly_dark'
    else:
        bg_color, text_color, panel_bg, grid_color, radar_bg = '#f4f4f9', 'black', '#e0e0e0', '#cccccc', '#ffffff'
        template_name = 'plotly_white'

    container_style = {'display': 'flex', 'flexDirection': 'column', 'height': '100vh', 'margin': '0', 'padding': '10px', 'fontFamily': 'Tajawal, Arial', 'direction': 'rtl', 'backgroundColor': bg_color, 'color': text_color, 'transition': '0.3s', 'boxSizing': 'border-box'}
    panel_style = {'padding': '10px', 'borderRadius': '10px', 'backgroundColor': panel_bg, 'display': 'flex', 'flexWrap': 'wrap', 'justifyContent': 'center', 'alignItems': 'center', 'gap': '15px', 'boxShadow': '0px 4px 10px rgba(0,0,0,0.5)' if theme=='dark' else '0px 4px 10px rgba(0,0,0,0.1)'}
    title_style = {'textAlign': 'center', 'margin': '5px 0', 'color': '#00ffcc' if theme == 'dark' else '#0066cc'}

    msg_area = ""
    if time_mode == 'custom':
        try:
            current_dt = datetime.strptime(custom_dt_str, "%Y-%m-%d %H:%M:%S")
            t = ts.from_datetime(current_dt.astimezone())
            time_str = f"⏳ التاريخ المخصص: {current_dt.strftime('%Y-%m-%d | %H:%M:%S')}"
        except ValueError:
            msg_area = html.Span("⚠️ خطأ في صيغة التاريخ!", style={'color': 'red'})
            current_dt = datetime.now()
            t = ts.now()
            time_str = f"⏱️ التاريخ الحي: {current_dt.strftime('%Y-%m-%d | %H:%M:%S')}"
    else:
        current_dt = datetime.now()
        t = ts.now()
        time_str = f"⏱️ التاريخ الحي: {current_dt.strftime('%Y-%m-%d | %H:%M:%S')}"

    # حسابات الزمن الحالي والمستقبلي (للسرعة الزاوية)
    obs = kaaba.at(t)
    t_next_hour = ts.from_datetime(current_dt.astimezone() + timedelta(hours=1))
    obs_next = kaaba.at(t_next_hour)
    
    polaris_app = obs.observe(polaris_target).apparent()
    fig = go.Figure()
    log_data = []

    # 1. رسم مسار التنبؤ (إذا تم تفعيل الخيار واختيار جرم)
    if show_traj and search_val in CELESTIAL_BODIES:
        target = CELESTIAL_BODIES[search_val]['target']
        path_r, path_theta = [], []
        # حساب المسار لـ 24 ساعة قادمة (نقطة كل ساعة)
        for h in range(25):
            future_t = ts.from_datetime(current_dt.astimezone() + timedelta(hours=h))
            alt_f, az_f, _ = kaaba.at(future_t).observe(target).apparent().altaz()
            if alt_f.degrees >= 0:
                path_r.append(90 - alt_f.degrees)
                path_theta.append(az_f.degrees)
            else:
                path_r.append(None) # كسر الخط إذا نزل تحت الأفق
                path_theta.append(None)
                
        color = CELESTIAL_BODIES[search_val]['color_dark'] if theme == 'dark' else CELESTIAL_BODIES[search_val]['color_light']
        fig.add_trace(go.Scatterpolar(
            r=path_r, theta=path_theta, mode='lines',
            line=dict(color=color, width=3, dash='dot'),
            name=f"مسار التنبؤ ({search_val})", hoverinfo='none', showlegend=False
        ))

    # 2. رسم الأجرام في الوقت الحالي
    for name, props in CELESTIAL_BODIES.items():
        app_body = obs.observe(props['target']).apparent()
        alt, az, dist = app_body.altaz()
        
        # حساب السرعة الزاوية (بمقارنة مكانه الآن بمكانه بعد ساعة)
        app_body_next = obs_next.observe(props['target']).apparent()
        ang_velocity = app_body.separation_from(app_body_next).degrees # درجة/ساعة
        
        dist_km = dist.km
        dist_au = dist.au
        ang_sep = app_body.separation_from(polaris_app).degrees
        
        extra_info = f"<br>المسافة: {dist_km:,.0f} كم ({dist_au:.4f} AU)<br>السرعة الزاوية: {ang_velocity:.4f}°/ساعة"
        if 'القمر' in name:
            phase = almanac.fraction_illuminated(eph, 'moon', t) * 100
            extra_info += f"<br>الطور (إضاءة): {phase:.1f}%"
            
        log_data.append(f"{name} | الارتفاع: {alt.degrees:.2f}° | الاتجاه: {az.degrees:.2f}°")

        if alt.degrees < 0: continue # تحت الأفق
        
        opacity = 1.0
        if search_val and search_val != name:
            opacity = 0.15 # تبهيت

        r = 90 - alt.degrees
        color = props['color_dark'] if theme == 'dark' else props['color_light']
        
        fig.add_trace(go.Scatterpolar(
            r=[r], theta=[az.degrees], mode='markers+text',
            marker=dict(size=props['size'], color=color, symbol=props['symbol'], opacity=opacity, line=dict(color='gray', width=1)),
            text=[name], textposition="bottom center",
            textfont=dict(color=color, size=14, family='Arial'), opacity=opacity,
            hoverinfo='text',
            hovertext=f"<b>{name}</b><br>السمت: {az.degrees:.3f}°<br>الارتفاع: {alt.degrees:.3f}°{extra_info}",
            name=name, cliponaxis=False
        ))

    fig.add_trace(go.Scatterpolar(
        r=[0], theta=[0], mode='markers+text',
        marker=dict(size=18, color='black' if theme=='dark' else 'darkred', symbol='square', line=dict(color='gold', width=2)),
        text=["الكعبة"], textposition="top center", textfont=dict(color='gold' if theme=='dark' else 'darkred', size=16, weight='bold'),
        hoverinfo='text', hovertext="مركز الإطار المرجعي (KRF)", name='الكعبة', cliponaxis=False
    ))

    fig.update_layout(
        template=template_name, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        polar=dict(
            bgcolor=radar_bg,
            angularaxis=dict(direction="clockwise", rotation=90, tickvals=[0, 45, 90, 135, 180, 225, 270, 315],
                             ticktext=['شمال', 'شمال شرق', 'شرق', 'جنوب شرق', 'جنوب', 'جنوب غرب', 'غرب', 'شمال غرب'],
                             color=text_color, gridcolor=grid_color, tickfont=dict(size=14, weight='bold')),
            radialaxis=dict(range=[0, 90], tickvals=[0, 15, 30, 45, 60, 75, 90],
                            ticktext=['90°', '75°', '60°', '45°', '30°', '15°', '0°'],
                            color=text_color, gridcolor=grid_color, angle=22.5, tickfont=dict(size=12))
        ),
        showlegend=False, margin=dict(t=20, b=20, l=20, r=20), transition_duration=0 if time_mode == 'custom' else 500
    )

    if triggered_id == 'btn-save-log':
        with open("KRF_Navigation_Log.txt", "a", encoding="utf-8") as f:
            f.write(f"\n[{current_dt.strftime('%Y-%m-%d %H:%M:%S')}]\n" + "\n".join(log_data) + "\n" + "-"*40)
        msg_area = html.Span("✅ تم حفظ السجل بنجاح!", style={'color': 'green' if theme == 'light' else 'lime'})

    return fig, time_str, msg_area, container_style, panel_style, title_style

if __name__ == '__main__':
    print("🚀 تم تشغيل محطة KRF V6 - Ultimate Edition!")
    app.run(debug=False)