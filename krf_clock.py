from skyfield.api import load, wgs84
import time
from datetime import datetime

print("جاري تحميل بيانات JPL Horizons الفلكية الدقيقة... (قد يستغرق بضع ثوانٍ)")
# تحميل ملفات DE421 من وكالة ناسا (التي تدعم بيانات الأجرام من عام 1899 إلى 2053)
eph = load('de421.bsp')
ts = load.timescale()

# تعريف الأجرام السماوية
sun = eph['sun']
moon = eph['moon']
jupiter = eph['jupiter barycenter']
earth = eph['earth']

# تعريف نقطة الأصل (Origin) للإطار المرجعي الكعبوي (KRF)
# إحداثيات الكعبة المشرفة: خط عرض 21.4225 شمالاً، خط طول 39.8262 شرقاً
kaaba = earth + wgs84.latlon(21.4225, 39.8262)

print("\nتمت تهيئة الإطار الكعبوي (KRF) بنجاح. جاري استخراج البيانات الحية...\n")
print("-" * 70)

try:
    while True:
        # أخذ الوقت الحالي اللحظي
        t = ts.now()
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 1. حساب موقع الشمس بالنسبة للكعبة
        astrometric_sun = kaaba.at(t).observe(sun)
        alt_sun, az_sun, distance_sun = astrometric_sun.apparent().altaz()

        # 2. حساب موقع القمر بالنسبة للكعبة
        astrometric_moon = kaaba.at(t).observe(moon)
        alt_moon, az_moon, distance_moon = astrometric_moon.apparent().altaz()

        # 3. حساب موقع المشتري بالنسبة للكعبة
        astrometric_jupiter = kaaba.at(t).observe(jupiter)
        alt_jupiter, az_jupiter, distance_jupiter = astrometric_jupiter.apparent().altaz()

        # طباعة البيانات بشكل حي (كل ثانية)
        print(f"[ التوقيت المحلي: {current_time} ]")
        print(f"☀️ الشمس   | زاوية الارتفاع: {alt_sun.degrees:08.4f}°  | السمت (الاتجاه): {az_sun.degrees:08.4f}°")
        print(f"🌙 القمر   | زاوية الارتفاع: {alt_moon.degrees:08.4f}°  | السمت (الاتجاه): {az_moon.degrees:08.4f}°")
        print(f"🪐 المشتري | زاوية الارتفاع: {alt_jupiter.degrees:08.4f}°  | السمت (الاتجاه): {az_jupiter.degrees:08.4f}°")
        print("-" * 70)
        
        # الانتظار لمدة ثانية واحدة قبل التحديث التالي
        time.sleep(1)

except KeyboardInterrupt:
    print("\nتم إيقاف محرك KRF. شكراً لك!")