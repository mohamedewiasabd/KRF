import matplotlib.pyplot as plt
import matplotlib.animation as animation
from skyfield.api import load, wgs84
from datetime import datetime

print("جاري تحميل بيانات JPL Horizons وتهيئة الرادار الكعبوي...")
eph = load('de421.bsp')
ts = load.timescale()
sun = eph['sun']
moon = eph['moon']
jupiter = eph['jupiter barycenter']
earth = eph['earth']

# إحداثيات الكعبة المشرفة
kaaba = earth + wgs84.latlon(21.4225, 39.8262)

# إعداد نافذة الرسوميات (الرادار)
fig = plt.figure(figsize=(10, 10), facecolor='#0a0a1a')
# استخدام الإسقاط القطبي
ax = fig.add_subplot(111, polar=True, facecolor='#001100')

# ضبط الاتجاهات (الشمال في الأعلى، ويدور مع عقارب الساعة)
ax.set_theta_zero_location('N')
ax.set_theta_direction(-1)

# ضبط زوايا الارتفاع (المركز = 90 درجة فوق الرأس، الحافة = 0 درجة عند الأفق)
ax.set_ylim(0, 90)
ax.set_yticks([0, 30, 60, 90])
ax.set_yticklabels(['0° (الأفق)', '30°', '60°', '90° (الكعبة)'], color='lime')
ax.set_xticks([0, 3.14/2, 3.14, 3*3.14/2])
ax.set_xticklabels(['شمال (N)', 'شرق (E)', 'جنوب (S)', 'غرب (W)'], color='cyan', fontsize=14, weight='bold')

# العناصر الرسومية للأجرام
sun_plot, = ax.plot([], [], 'yo', markersize=15, label='الشمس')
moon_plot, = ax.plot([], [], 'wo', markersize=12, label='القمر')
jupiter_plot, = ax.plot([], [], 'o', color='orange', markersize=10, label='المشتري')

# نصوص البيانات تحت الأجرام
sun_text = ax.text(0, 0, '', color='yellow', fontsize=9, ha='center')
moon_text = ax.text(0, 0, '', color='white', fontsize=9, ha='center')
jup_text = ax.text(0, 0, '', color='orange', fontsize=9, ha='center')

# نصوص التاريخ والساعة
time_text = fig.text(0.5, 0.5, '', color='white', fontsize=16, weight='bold', ha='center', va='center', bbox=dict(facecolor='black', alpha=0.7))
date_text = fig.text(0.5, 0.95, '', color='cyan', fontsize=18, weight='bold', ha='center')

# دالة التحديث (تعمل كل ثانية)
def update(frame):
    t = ts.now()
    now = datetime.now()
    
    # تحديث التاريخ والساعة
    date_text.set_text(now.strftime("التاريخ: %Y-%m-%d"))
    time_text.set_text(now.strftime("الساعة: %H:%M:%S\nالكعبة"))

    # استخراج البيانات
    alt_sun, az_sun, _ = kaaba.at(t).observe(sun).apparent().altaz()
    alt_moon, az_moon, _ = kaaba.at(t).observe(moon).apparent().altaz()
    alt_jup, az_jup, _ = kaaba.at(t).observe(jupiter).apparent().altaz()

    # تحويل الزوايا للرسم (السمت بالراديان، والمسافة من المركز هي 90 - الارتفاع)
    # لاحظ: نستخدم (90 - alt) لأن المركز هو 90 والحافة هي 0
    import math
    az_sun_rad, r_sun = math.radians(az_sun.degrees), 90 - alt_sun.degrees
    az_moon_rad, r_moon = math.radians(az_moon.degrees), 90 - alt_moon.degrees
    az_jup_rad, r_jup = math.radians(az_jup.degrees), 90 - alt_jup.degrees

    # تحديث مواقع النقاط
    sun_plot.set_data([az_sun_rad], [r_sun])
    moon_plot.set_data([az_moon_rad], [r_moon])
    jupiter_plot.set_data([az_jup_rad], [r_jup])

    # تحديث النصوص أسفل الأجرام (تكتب السمت والارتفاع الحقيقيين)
    sun_text.set_position((az_sun_rad, r_sun + 8))
    sun_text.set_text(f"الاتجاه:{az_sun.degrees:.1f}°\nالارتفاع:{alt_sun.degrees:.1f}°")

    moon_text.set_position((az_moon_rad, r_moon + 8))
    moon_text.set_text(f"الاتجاه:{az_moon.degrees:.1f}°\nالارتفاع:{alt_moon.degrees:.1f}°")

    jup_text.set_position((az_jup_rad, r_jup + 8))
    jup_text.set_text(f"الاتجاه:{az_jup.degrees:.1f}°\nالارتفاع:{alt_jup.degrees:.1f}°")

    return sun_plot, moon_plot, jupiter_plot, sun_text, moon_text, jup_text, time_text, date_text

# تشغيل الأنيميشن
ani = animation.FuncAnimation(fig, update, interval=1000, blit=False)

plt.legend(loc='upper right', facecolor='black', labelcolor='white')
plt.title("المحرك الملاحي للإطار الكعبوي (KRF)", color='white', pad=20, fontsize=14)
plt.show()