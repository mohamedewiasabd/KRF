# Kaaba Reference Frame (KRF) Astronomical Engine 🕋 🔭
**محرك الإطار المرجعي الكعبوي للرصد والملاحة الفلكية**

![KRF Version](https://img.shields.io/badge/Version-V17_Academic-00ffcc.svg)
![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)
![License](https://img.shields.io/badge/License-GPLv3-green.svg)

## 📌 Overview / نظرة عامة
The Kaaba Reference Frame (KRF) Engine is a comprehensive, kinematics-based astronomical and navigational toolkit. It shifts the center of astronomical observation algorithms to the Kaaba, providing highly accurate, vectorized calculations for celestial bodies, orbital events, and big data fitting. This repository serves as the computational validation for the KRF kinematic equivalence theory.

هذا المشروع هو محرك فلكي وملاحي شامل مبني على "الإطار المرجعي الكعبوي" (KRF). يقوم المحرك بمعالجة المتجهات الفراغية للأجرام السماوية للتنبؤ بالظواهر الكونية العظمى (مثل الكسوف، الخسوف، الانقلابات المدارية، ولحظات التعامد المطلق) بدقة أرصادية متناهية، ويعمل كإثبات رقمي متكامل للتكافؤ الكينماتيكي للإطار.

---

## 🚀 Features / الميزات الأساسية

The project consists of multiple modules evolving from basic tracking to an advanced academic event hunter:

1. **Live Celestial Tracking:** Command-line and Matplotlib-based polar radar for real-time tracking of the Sun, Moon, and Planets relative to KRF[cite: 1, 2].

2. **KRF Pro Dashboard (V6):** An interactive Dash/Plotly web interface featuring a 24-hour predictive trajectory, custom time modes, and live data logging[cite: 3].

3. **Absolute Origin Engine (V8):** Treats the Kaaba as the absolute `(0,0,0)` origin, allowing users to calculate sub-observer vectors and localized local frames within the global KRF[cite: 4].

4. **Big Data Calibration (V12 & V13):** Vectorized mathematical engines that process tens of thousands of data points to compare pure KRF projection matrices against JPL Horizons ground truth, generating sky paths (Retrograde motion, Analemma) and residual error metrics[cite: 5, 6].

5. **Universal Event Engine (V15, V16, V17):** The ultimate academic radar. It algorithmically hunts for:
   * **Kaaba Zenith (التعامد الكعبوي):** Identifying kinematic singularities[cite: 7, 9].
   * **Eclipses & Alignments (الكسوف والخسوف والاقتران):** Calculating angular separations in 3D space to predict solar/lunar eclipses and their exact sub-stellar geographic points[cite: 8].
   * **Orbital Extremes:** Accurately pinpointing Equator crossings and solstices with detailed kinematic explanations.
   
   

---

📊 Empirical Validation Datasets / بيانات التحقق الرقمي

In adherence to Open Science and reproducibility standards, this repository includes a dedicated `Datasets` folder containing the raw outputs used to validate the KRF theory:

\* **`Data.csv`**: Contains tens of thousands of data points proving the kinematic equivalence of KRF. It demonstrates a near-zero residual angular error (e.g., $< 0.00008^\circ$) when compared directly to NASA's JPL Ephemeris.

\* **`Data_e.csv`**: A predictive catalog of major kinematic events (Solstices, Eclipses, Kaaba Zenith) showcasing the engine's capability to accurately pinpoint the geographic sub-stellar points of these phenomena strictly through KRF vector geometry.

حرصاً على مبدأ الشفافية العلمية (Open Science)، يتضمن هذا المستودع مجلد `Datasets` الذي يحتوي على الجداول والبيانات الخام المُستخدمة لإثبات صحة الإطار:

\* **بيانات المعايرة (`Data.csv`)**: تثبت التكافؤ الكينماتيكي المطلق، حيث توضح انعدام الفارق الزاوي (Residual Error) بين مصفوفات KRF وقاعدة بيانات وكالة ناسا (JPL).

\* **بيانات التنبؤ (`Data.csv`)**: جدول تنبئي دقيق يحدد المواقع الجغرافية لتعامد الأجرام أثناء الكسوف، الخسوف، الانقلابات، ولحظة التعامد الكعبوي (نقطة التفرد).

---



## 🛠️ Installation / التثبيت

To run the KRF Engine, you need Python 3.8+ and the following dependencies:
```bash
pip install skyfield dash plotly numpy matplotlib
