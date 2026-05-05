import dash
from dash import dcc, html
from dash.dependencies import Input, Output, State
import plotly.graph_objects as go
from skyfield.api import load, wgs84
import numpy as np
from datetime import datetime, timedelta, timezone
from skyfield.framelib import true_equator_and_equinox_of_date

# ==========================================
# 1. تهيئة محرك البيانات الضخمة (Big Data Engine)
# ==========================================
print("جاري تحميل محرك المعايرة والبيانات الضخمة...")
eph = load('de421.bsp')
ts = load.timescale()
earth = eph['earth']
sun = eph['sun']
moon = eph['moon']

KAABA_LAT, KAABA_LON = 21.4225, 39.8262
kaaba = earth + wgs84.latlon(KAABA_LAT, KAABA_LON)

# ==========================================
# 2. منطقة معادلاتك الخاصة (KRF Custom Physics)
# ==========================================
def my_custom_krf_model(target_geo_vector, kaaba_geo_vector, t_array):
    """
    التحويل الكعبوي النقي (Pure KRF Vector Transformation - V12)
    يعتمد حصرياً على الرياضيات الموجهة ومصفوفات الدوران، مطابق تماماً للورقة البحثية.
    """
    # 1. عملية الإزاحة (Translation): طرح متجه الراصد من متجه الجرم
    krf_vector = target_geo_vector - kaaba_geo_vector # المصفوفة الناتجة (X, Y, Z)
    
    X = krf_vector[0]
    Y = krf_vector[1]
    Z = krf_vector[2]
    
    # حساب المسافة المطلقة (Norm)
    R_norm = np.sqrt(X**2 + Y**2 + Z**2)
    
    # 2. إعداد زوايا الدوران (Rotation Angles)
    kaaba_lat = np.radians(KAABA_LAT)
    kaaba_lon = np.radians(KAABA_LON)
    
    # الزمن النجمي لدوران الأرض كينماتيكياً
    gast_rad = t_array.gast * (np.pi / 12.0)
    lst_rad = gast_rad + kaaba_lon
    
    # 3. مصفوفة الدوران الكعبوية (KRF Rotation Matrix)
    # استنتاج المحور العمودي للكعبة (Zenith) بناءً على الإحداثيات الاستوائية
    Z_krf = (X * np.cos(kaaba_lat) * np.cos(lst_rad)) + \
            (Y * np.cos(kaaba_lat) * np.sin(lst_rad)) + \
            (Z * np.sin(kaaba_lat))
            
    # تأمين القسمة لتفادي أي أخطاء برمجية
    ratio = np.clip(Z_krf / R_norm, -1.0, 1.0)
    
    # 4. النتيجة النهائية (الارتفاع الكعبوي)
    predicted_altitude = np.degrees(np.arcsin(ratio))
    
    return predicted_altitude
    """
    التحويل الكعبوي النقي (Pure KRF Vector Transformation)
    يعتمد كلياً على طرح المتجهات ومصفوفات الدوران الديكارتية.
    """
    # 1. عملية الإزاحة (Translation): طرح متجه الراصد من متجه الجرم
    # R_topo = R_target - R_observer
    krf_vector = target_geo_vector - kaaba_geo_vector # المصفوفة الناتجة (X, Y, Z)
    
    # استخراج الإحداثيات الديكارتية الفراغية
    X = krf_vector[0]
    Y = krf_vector[1]
    Z = krf_vector[2]
    
    # 2. إعداد زوايا الدوران (Rotation Angles)
    kaaba_lat = np.radians(21.4225)
    kaaba_lon = np.radians(39.8262)
    
    # الزمن النجمي لدوران الأرض كينماتيكياً
    gast_rad = t_array.gast * (np.pi / 12.0)
    lst_rad = gast_rad + kaaba_lon
    
    # 3. مصفوفة الدوران الكعبوية (KRF Rotation Matrix)
    # لتحويل المتجه الاستوائي إلى متجه الأفق الكعبوي، نحسب المحور العمودي (Z_krf) مباشرة:
    # مصفوفة الدوران تعتمد على ضرب متجه (X,Y,Z) في مصفوفة (الزمن النجمي) ثم مصفوفة (خط العرض)
    
    Z_krf = (X * np.cos(kaaba_lat) * np.cos(lst_rad)) + \
            (Y * np.cos(kaaba_lat) * np.sin(lst_rad)) + \
            (Z * np.sin(kaaba_lat))
            
    # حساب معيار المتجه (المسافة المطلقة)
    R_norm = np.sqrt(X**2 + Y**2 + Z**2)
    
    # 4. النتيجة النهائية (الارتفاع الكعبوي)
    predicted_altitude = np.degrees(np.arcsin(Z_krf / R_norm))
    
    return predicted_altitude
    """
    KRF Kinematic Transformation (V10)
    هنا نثبت التكافؤ الرياضي المطلق. المتجهات تدخل صافية (بدون إمالة مزدوجة).
    """
    kaaba_lat = np.radians(21.4225)
    kaaba_lon = np.radians(39.8262)
    
    # 1. استخراج الإحداثيات الاستوائية من المتجه الديكارتي
    X, Y, Z = target_vectors_date[0], target_vectors_date[1], target_vectors_date[2]
    R_norm = np.sqrt(X**2 + Y**2 + Z**2)
    
    dec_krf = np.arcsin(Z / R_norm)
    ra_krf = np.arctan2(Y, X)
    
    # 2. تطبيق تأثير دوران السماوات (أو دوران الأرض كينماتيكياً)
    gast_rad = t_array.gast * (np.pi / 12.0)
    lst_kaaba_rad = gast_rad + kaaba_lon
    
    # الزاوية الساعية في إطار الكعبة
    ha_krf = lst_kaaba_rad - ra_krf
    
    # 3. مصفوفة الإسقاط (KRF Latitude Projection)
    sin_alt = np.sin(kaaba_lat) * np.sin(dec_krf) + \
              np.cos(kaaba_lat) * np.cos(dec_krf) * np.cos(ha_krf)
              
    predicted_altitude = np.degrees(np.arcsin(sin_alt))
    return predicted_altitude
    """
    KRF Core Transformation Pipeline
    التحديث V9.2: إزالة مصفوفة R_tilt لأن متجهات ICRF استوائية بالفعل وتتطابق مع محور Z لـ KRF.
    """
    
    # تحديد الميل المداري (فقط للقمر، أما الشمس فلا نميل محورها لأننا في إطار استوائي)
    i_m_deg = 5.145 if body_name == 'moon' else 0.0
    i_m = np.radians(i_m_deg)
    
    # مصفوفة الميل المداري (R_inc)
    R_inc = np.array([
        [1, 0, 0],
        [0, np.cos(i_m), -np.sin(i_m)],
        [0, np.sin(i_m),  np.cos(i_m)]
    ])
    
    # تطبيق التحويل المداري فقط (لأن الميل المحوري مضبوط مسبقاً في ICRF)
    R_KRF = np.dot(R_inc, target_vectors)
    
    # ثوابت الكعبة
    kaaba_lat = np.radians(21.4225)
    kaaba_lon = np.radians(39.8262)
    
    X, Y, Z = R_KRF[0], R_KRF[1], R_KRF[2]
    R_norm = np.sqrt(X**2 + Y**2 + Z**2)
    
    # الانحراف الاستوائي داخل إطار KRF
    dec_krf = np.arcsin(Z / R_norm)
    ra_krf = np.arctan2(Y, X)
    
    # إضافة دوران الأرض (Sidereal Time)
    gast_rad = t_array.gast * (np.pi / 12.0)
    lst_kaaba_rad = gast_rad + kaaba_lon
    
    # الزاوية الساعية
    ha_krf = lst_kaaba_rad - ra_krf
    
    # إسقاط خط العرض
    sin_alt = np.sin(kaaba_lat) * np.sin(dec_krf) + \
              np.cos(kaaba_lat) * np.cos(dec_krf) * np.cos(ha_krf)
              
    predicted_altitude = np.degrees(np.arcsin(sin_alt))
    return predicted_altitude
    """
    KRF Core Transformation Pipeline
    مع إصلاح الزاوية الساعية (Hour Angle) والزمن النجمي.
    """
    epsilon = np.radians(23.44)
    R_tilt = np.array([[1, 0, 0], [0, np.cos(epsilon), -np.sin(epsilon)], [0, np.sin(epsilon),  np.cos(epsilon)]])
    
    i_m_deg = 5.145 if body_name == 'moon' else 0.0
    i_m = np.radians(i_m_deg)
    R_inc = np.array([[1, 0, 0], [0, np.cos(i_m), -np.sin(i_m)], [0, np.sin(i_m),  np.cos(i_m)]])
    
    R_combined = np.dot(R_tilt, R_inc)
    R_KRF = np.dot(R_combined, target_vectors)
    
    kaaba_lat = np.radians(21.4225)
    kaaba_lon = np.radians(39.8262)
    
    X, Y, Z = R_KRF[0], R_KRF[1], R_KRF[2]
    R_norm = np.sqrt(X**2 + Y**2 + Z**2)
    
    # الانحراف الاستوائي داخل إطار KRF
    dec_krf = np.arcsin(Z / R_norm)
    
    # المطلع المستقيم (Right Ascension)
    ra_krf = np.arctan2(Y, X)
    
    # ----------------------------------------------------
    # الإصلاح الكينماتيكي: إضافة دوران الأرض (Sidereal Time)
    # ----------------------------------------------------
    # جلب الوقت النجمي لجرينتش (GAST) بالساعات وتحويله إلى راديان
    gast_rad = t_array.gast * (np.pi / 12.0)
    
    # الوقت النجمي المحلي للكعبة (LST)
    lst_kaaba_rad = gast_rad + kaaba_lon
    
    # حساب الزاوية الساعية الحقيقية (HA = LST - RA)
    ha_krf = lst_kaaba_rad - ra_krf
    # ----------------------------------------------------
    
    # تطبيق الإسقاط لخط العرض
    sin_alt = np.sin(kaaba_lat) * np.sin(dec_krf) + \
              np.cos(kaaba_lat) * np.cos(dec_krf) * np.cos(ha_krf)
              
    predicted_altitude = np.degrees(np.arcsin(sin_alt))
    return predicted_altitude
    """
    KRF Core Transformation Pipeline (Section 2.2)
    R_KRF(t) = R_tilt(epsilon) * R_inc(i_m) * [R_Horizons(t) - R_Earth(t)]
    """
    # المتجه (target_vectors) هو ناتج طرح [R_Horizons(t) - R_Earth(t)] وهو جاهز من Skyfield
    
    # 1. إعداد ثوابت المصفوفات
    epsilon = np.radians(23.44) # Obliquity
    
    # مصفوفة الدوران للميل (R_tilt)
    R_tilt = np.array([
        [1, 0, 0],
        [0, np.cos(epsilon), -np.sin(epsilon)],
        [0, np.sin(epsilon),  np.cos(epsilon)]
    ])
    
    # تحديد الميل المداري بناءً على الجرم (5.145 درجة للقمر، 0 للشمس)
    i_m_deg = 5.145 if body_name == 'moon' else 0.0 #
    i_m = np.radians(i_m_deg)
    
    # مصفوفة الميل المداري (R_inc)
    R_inc = np.array([
        [1, 0, 0],
        [0, np.cos(i_m), -np.sin(i_m)],
        [0, np.sin(i_m),  np.cos(i_m)]
    ])
    
    # دمج المصفوفتين (R_tilt * R_inc)
    R_combined = np.dot(R_tilt, R_inc)
    
    # 2. تطبيق التحويل على جميع النقاط الزمنية
    # target_vectors شكلها هو (3, N) حيث 3 هي X,Y,Z و N هو عدد النقاط الزمنية
    R_KRF = np.dot(R_combined, target_vectors)
    
    # 3. حساب الارتفاع (Altitude) من المتجه الناتج
    # في الإطار الكعبوي، يجب استنتاج الارتفاع بالنسبة لخط عرض الكعبة
    kaaba_lat = np.radians(21.4225) #[cite: 1]
    
    X, Y, Z = R_KRF[0], R_KRF[1], R_KRF[2]
    R_norm = np.sqrt(X**2 + Y**2 + Z**2)
    
    # حساب الانحراف الاستوائي المعدل داخل KRF
    dec_krf = np.arcsin(Z / R_norm)
    
    # الزاوية الساعية (لتقريب الاستنتاج الهندسي)
    ha_krf = np.arctan2(Y, X)
    
    # تطبيق إسقاط خط العرض (Latitude Projection)
    sin_alt = np.sin(kaaba_lat) * np.sin(dec_krf) + \
              np.cos(kaaba_lat) * np.cos(dec_krf) * np.cos(ha_krf)
              
    predicted_altitude = np.degrees(np.arcsin(sin_alt))
    
    return predicted_altitude

# ==========================================
# 3. بناء واجهة التحليل والمطابقة
# ==========================================
app = dash.Dash(__name__)
app.title = "KRF Calibration Engine"

app.layout = html.Div(style={'backgroundColor': '#050510', 'color': 'white', 'fontFamily': 'Tajawal, Arial', 'direction': 'rtl', 'padding': '20px', 'minHeight': '100vh'}, children=[
    
    html.H2("📊 محرك المعايرة ومطابقة البيانات الضخمة (KRF Data Fitting)", style={'textAlign': 'center', 'color': '#00ffcc'}),
    html.P("مقارنة لحظية بين بيانات JPL ومعادلات KRF الخاصة بك لضبط الثوابت.", style={'textAlign': 'center', 'color': 'gray'}),
    
    html.Div(style={'backgroundColor': '#111', 'padding': '20px', 'borderRadius': '10px', 'display': 'flex', 'gap': '20px', 'justifyContent': 'center', 'flexWrap': 'wrap', 'marginBottom': '20px'}, children=[
        html.Div([
            html.Label("الجرم: ", style={'fontWeight': 'bold'}),
            dcc.Dropdown(id='body-select', options=[{'label': 'الشمس ☀️', 'value': 'sun'}, {'label': 'القمر 🌙', 'value': 'moon'}], value='sun', clearable=False, style={'width': '150px', 'color': 'black'})
        ]),
        html.Div([
            html.Label("حجم البيانات (عدد الأيام): ", style={'fontWeight': 'bold'}),
            dcc.Input(id='days-count', type='number', value=30, min=1, max=365, style={'width': '100px', 'textAlign': 'center'})
        ]),
        html.Div([
            html.Label("دقة العينة (نقطة كل X دقيقة): ", style={'fontWeight': 'bold'}),
            dcc.Input(id='step-minutes', type='number', value=60, min=1, style={'width': '120px', 'textAlign': 'center'})
        ]),
        html.Button('🚀 بدء التحليل والمقارنة', id='btn-analyze', n_clicks=0, style={'backgroundColor': '#00cc66', 'color': 'white', 'fontWeight': 'bold', 'border': 'none', 'borderRadius': '5px', 'padding': '10px 20px', 'cursor': 'pointer'})
    ]),
    
    html.Div(id='stats-area', style={'textAlign': 'center', 'margin': '15px', 'fontSize': '18px', 'color': 'gold', 'fontWeight': 'bold'}),
    
    dcc.Graph(id='comparison-graph', style={'height': '40vh', 'marginBottom': '10px'}),
    dcc.Graph(id='residual-graph', style={'height': '35vh'}) # رسم بياني مخصص لإظهار الفارق فقط
])

# ==========================================
# 4. محرك المعالجة السريعة للمصفوفات
# ==========================================
@app.callback(
    [Output('comparison-graph', 'figure'), Output('residual-graph', 'figure'), Output('stats-area', 'children')],
    [Input('btn-analyze', 'n_clicks')],
    [State('body-select', 'value'), State('days-count', 'value'), State('step-minutes', 'value')]
)
def run_analysis(n_clicks, body_name, days, step_min):
    target = sun if body_name == 'sun' else moon
    
    # 1. توليد مصفوفة زمنية ضخمة (Vectorized Time Array)
    now = datetime.now(timezone.utc)
    total_minutes = days * 24 * 60
    times_dt = [now + timedelta(minutes=m) for m in range(0, total_minutes, step_min)]
    t_array = ts.from_datetimes(times_dt)
    
    # 2. حساب بيانات JPL الأصلية (المرجع الأساسي للمقارنة)
    astrometric = kaaba.at(t_array).observe(target)
    apparent = astrometric.apparent()
    alt_jpl, az_jpl, _ = apparent.altaz()
    alt_jpl_deg = alt_jpl.degrees
    
    # ----------------------------------------------------
    # التغذية الكعبوية النقية (Pure Vector Feed - TOD Frame)
    # ----------------------------------------------------
    # أ. المتجه الديكارتي للجرم (معدل لإطار اليوم - True Equator of Date)
    target_geo_vector = earth.at(t_array).observe(target).apparent().frame_xyz(true_equator_and_equinox_of_date).au
    
    # ب. المتجه الديكارتي للكعبة (معدل لإطار اليوم أيضاً)
    kaaba_geo_vector = earth.at(t_array).observe(kaaba).frame_xyz(true_equator_and_equinox_of_date).au
    
    # 3. تمرير المتجهات الخام لمحرك KRF
    alt_custom = my_custom_krf_model(target_geo_vector, kaaba_geo_vector, t_array)

    # 4. حساب الفارق (Residuals / Delta)
    delta_error = alt_jpl_deg - alt_custom
    
    # حساب الإحصائيات لضبط المعادلات
    max_error = np.max(np.abs(delta_error))
    mean_error = np.mean(np.abs(delta_error))
    
    stats_text = f"تمت معالجة {len(t_array)} نقطة بنجاح | متوسط الفارق: {mean_error:.5f}° | أقصى فارق: {max_error:.5f}°"
    
    # 5. رسم بياني 1: المقارنة البصرية (JPL مقابل معادلاتك)
    fig_comp = go.Figure()
    fig_comp.add_trace(go.Scatter(x=times_dt, y=alt_jpl_deg, mode='lines', name='بيانات JPL (Ground Truth)', line=dict(color='#00ffcc', width=2)))
    fig_comp.add_trace(go.Scatter(x=times_dt, y=alt_custom, mode='lines', name='معادلات KRF الخاصة (توقع)', line=dict(color='#ff9900', width=2, dash='dot')))
    
    fig_comp.update_layout(
        title="مقارنة زاوية الارتفاع (Altitude Comparison)",
        template='plotly_dark', paper_bgcolor='#050510', plot_bgcolor='#0a0a1a',
        xaxis_title="التاريخ والوقت", yaxis_title="الارتفاع (درجة)",
        margin=dict(t=40, b=20, l=40, r=20), legend=dict(x=0.01, y=0.99)
    )
    
    # 6. رسم بياني 2: عدسة الفارق (Residuals Plot)
    fig_res = go.Figure()
    fig_res.add_trace(go.Scatter(x=times_dt, y=delta_error, mode='lines', fill='tozeroy', name='مقدار الفارق (Delta)', line=dict(color='#ff4444', width=1)))
    
    # خط الصفر (التطابق المثالي)
    fig_res.add_hline(y=0, line_dash="dash", line_color="lime", annotation_text="تطابق 100%")
    
    fig_res.update_layout(
        title="مقدار الفارق الزاوي (Residual Delta) - إثبات التكافؤ الكينماتيكي",
        template='plotly_dark', paper_bgcolor='#050510', plot_bgcolor='#110000',
        xaxis_title="التاريخ والوقت", yaxis_title="الفارق (درجة)",
        margin=dict(t=40, b=20, l=40, r=20)
    )

    return fig_comp, fig_res, stats_text

if __name__ == '__main__':
    print("🚀 تم تشغيل محرك معالجة البيانات الضخمة (V12 Ultimate)!")
    app.run(debug=False)