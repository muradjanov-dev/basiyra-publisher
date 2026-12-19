# Ssenariy formati (scripts/*.json)

Har bir fayl — bitta Reels. Fayl nomi: `NNN-qisqa-nom.json` (NNN — oldingi eng katta raqamdan keyingisi). Bank tartib bilan (nom bo'yicha) chiqariladi; chiqqanlari `scripts/done/` ga o'tadi.

```json
{
 "id": "012-misol",
 "series": "(quyidagi seriyalardan biri)",
 "title": ["2 QATORLI SARLAVHA", "SAVOL SHAKLIDA?"],
 "theme": "night | day | dusk | space | sea | ocean | desert | forest | lab | parchment | desk",
 "cover": {"text": ["1-QATOR", "ASOSIY ZARBA (sariq)", "3-QATOR"], "icons": ["🌍", "📐"], "highlight": 1},
 "scenes": [ ... 5–7 ta sahna ... ],
 "caption": "Instagram matni: ilgak + 1–2 qator mazmun + 👇 izoh CTA + 5–7 heshteg"
}
```

Ixtiyoriy: `"music": "wonder|mystery|calm|epic|none"`, `"sfx": "none|light|medium|rich"` — bo'lmasa avtomatik tasodifiy tanlanadi.

## Sahna turlari (har birida `say` — diktor matni)
- `hook` — `icons` (1–3 emoji). Birinchi sahna doim hook.
- `icons` — `icons`, `label` ("\n" bilan 2 qator), ixtiyoriy `spread` (px).
- `number` — `value`, ixtiyoriy `from`, `decimals`, `prefix`, `suffix`, `unit`, `label`, `icon`.
- `compare` — `a` va `b`: {label, value, text, unit, icon}; `badge`.
- `steps` — `items` (3–4 ta qisqa band).
- `big` — `text` (2–3 qator, oxirgi qator qizil), `icons`.
- `quote` — `text`, `who`, `icon`. FAQAT haqiqiy, manbasi aniq iqtiboslar uchun.
- `cta` — `text` (savol), `icons`. Oxirgi sahna doim cta.
Har sahnada ixtiyoriy `theme` (fonni almashtirish).

## Qoidalar
- Til: o'zbek lotin. Tutuq belgisi: ‘ (o‘, g‘), ʼ emas.
- `say` ichida raqamlar SO'Z bilan yoziladi (ovoz to'g'ri o'qishi uchun); ekrandagi maydonlarda raqam.
- Jami 65–90 so'z (≈ 35–50 soniya).
- Muqova: 3 qator, har biri ≤ 18 belgi, birinchi soniyada ko'zni tortadigan kutilmagan da'vo.
- Faktlar faqat ishonchli, tekshirilgan; shubhali raqamni ishlatmang yoki "taxminan" deng.
- Mavzular Keto, savdo yoki biznes reklama bilan bog'liq bo'lmasin. Maqsad — tafakkurni ochish.
- Seriyalar (navbatma-navbat, ketma-ket ikki post bir xil seriyadan bo'lmasin):
  Bizning olimlar · Bolaga tushuntirgandek · Tafakkur · Koinot sirlari · Hayvonlar dunyosi · Inson tanasi ·
  Jumboq (javob caption oxirida, nuqtalardan keyin) · So‘zlar tarixi · Ixtirolar tarixi · Bilasizmi?
- Fon (theme) mavzuga mos va xilma-xil bo'lsin; ketma-ket ikkita postda bir xil fon bo'lmasin.
- Mavzu takrorlanmasin: `scripts/` va `scripts/done/` dagi barcha mavzularni tekshiring.
