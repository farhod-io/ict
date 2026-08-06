# Midnight Open + 09:30 AM NY Open Model (ICT)

Ushbu hujjat **"Midnight Opening Price + 09:30 AM NY Open"** (Nyu-York vaqti UTC-4/UTC-5 bo'yicha) savdo modelining qoidalari, ishlash mexanizmi va bizning backtester platformamizda qanday dasturlanganligini tushuntiradi.

---

## 1. Modelning Asosiy Konseptlari

Ushbu model Nyu-York birjasining ochilish vaqtidagi yuqori volatillik va institutsional manipulyatsiyadan (Judas Swing) foydalanishga asoslangan.

### A. Midnight Open (Bias Filtr)
* **Vaqt:** 00:00 EST (Nyu-York vaqti)
* **Qoida:** 
  * Agar narx Midnight Open darajasidan **pastda** bo'lsa, biz faqat **BUY (Long)** qidiramiz (chunki muassasalar arzon narxda sotib olishni afzal ko'rishadi).
  * Agar narx Midnight Open darajasidan **ustida** bo'lsa, biz faqat **SELL (Short)** qidiramiz (qimmat narxda sotish uchun).

### B. 09:30 AM Open & Judas Swing (Manipulyatsiya)
* **Vaqt:** 09:30 EST (AQSh fond bozori ochilishi)
* **Qoida:** Ochilishdan so'ng darhol narx noto'g'ri tomonga soxta harakat qiladi (Judas Swing).
  * **Bullish setupda:** Narx 09:30 dan keyin pastga qarab agressiv tushib, Midnight Open chizig'ini yorib o'tadi va pre-market pastki likvidligini (Premarket Low) supiradi (Sweep).
  * **Bearish setupda:** Narx 09:30 dan keyin yuqoriga qarab agressiv ko'tarilib, Midnight Open chizig'ini yorib o'tadi va pre-market tepangi likvidligini (Premarket High) supiradi.

### C. SMT Divergence (Muassasalar Izlari)
* **Qoida:** 09:30 - 09:45 oralig'ida NQ va ES o'rtasida korrelyatsiya buziladi.
  * Masalan, NQ pre-market low darajasini yangilab, yangi pastlik yozsa-yu, lekin ES o'zining pre-market low darajasini yangilay olmasa (Bullish SMT), bu aqlli pul (Smart Money) to'planayotganini tasdiqlaydi.

### D. Market Structure Shift (MSS) & Displacement (Trend o'zgarishi)
* **Vaqt:** 09:45 - 10:00 EST
* **Qoida:** Manipulyatsiyadan so'ng narx agressiv ravishda teskari tomonga qaytadi va oxirgi qisqa muddatli swing yuqori/past darajasini yorib yopiladi (Market Structure Shift). Bu bar katta tana (Displacement) bilan yopilishi shart.

### E. FVG Entry (Kirish)
* **Vaqt:** 10:00 - 11:00 EST (Silver Bullet Session)
* **Qoida:** MSS displacement harakati davomida hosil bo'lgan Fair Value Gap (FVG) ning retestida (narx qaytib kirganda) savdoga kiriladi.
* **Stop Loss (SL):** FVG hosil qilgan candle low darajasidan bir oz pastroqqa.
* **Take Profit (TP):** 1:2 R:R yoki qarama-qarshi pre-market high/low darajasiga.

---

## 2. Bizning Backtester Algoritmi Ushbu Modelni Qanday Amalga Oshiradi?

Backenddagi `analytics_service.py` moduli aynan shu 5 bosqichli mantiqiy zanjir asosida ishlaydi:

1. **Midnight Price**: `00:00` dagi bar ochilishi aniqlanadi.
2. **Premarket Bounds**: `00:00` dan `09:30` gacha bo'lgan oraliqdagi maksimal va minimal narxlar supurilishi kerak bo'lgan HTF likvidlik chegaralari deb belgilanadi.
3. **SMT Scan**: `09:30` dan keyin NQ va ES ning o'zaro likvidlik supurishi solishtirilib, korrelyatsiya xatosi (SMT Divergence) qidiriladi.
4. **Swing Points & MSS**: `09:30` dan `09:45` gacha bo'lgan qismdagi swing high va low nuqtalari aniqlanadi. Keyin `09:45` dan keyingi barlar ushbu swing nuqtalarini yorib o'tishi (MSS) tahlil qilinadi.
5. **FVG & Retest (Silver Bullet)**: `10:00` dan `11:00` gacha bo'lgan vaqtda FVG aniqlansa va narx unga retest bersa, savdo simulyatsiya qilinadi. SL/TP darajalari bar-by-bar tekshirilib, savdo natijasi qayd etiladi.

---

## 3. Strategiyani Optimallashtirish Bo'yicha Tavsiyalar

Backtest tahlillarimiz ko'rsatganidek:
- **Timeframe Muhimligi:** 1-soatlik (H1) grafiklarda bu modelning muvaffaqiyat ko'rsatkichi (Win Rate) 2026-yilda **78.57%** ga yetdi. Chunki H1 FVG'lari juda katta muassasalar bloklarini ifodalaydi.
- **Buffer Qo'shish:** SL darajalarini FVG low chizig'idan 2-10 punkt pastroq (timeframega qarab buffer bilan) joylashtirish stop-loss oviga tushib qolishni sezilarli darajada kamaytiradi.
