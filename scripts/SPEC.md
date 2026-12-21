# MISSIYA (eng muhim qoida)
(O'zbekcha so'zlarni ishlating: «nay» — «ney» emas, «sakkizoyoq» — «ahtapot» emas; turkcha/forscha shakllarni emas.)

@basiyra_mind — **tafakkur** sahifasi. Har bir post odamni o'ylashga undashi kerak: o'zi, hayoti, vaqti, niyati, sabr-shukri, ilm, Yaratganning belgilari, insonlar bilan munosabat haqida.
- **Oddiy faktlar yo'q** («barmoq izlari har xil», «sakkizoyoqning 3 yuragi», «so'z qayerdan kelgan», jumboqlar, «bilasizmi»). Fakt faqat tafakkurga eshik bo'lsa ishlatiladi va undan keyin albatta «bu bizga nima deydi?» qismi bo'ladi.
- Ruxsat etilgan seriyalar: **Tafakkur**, **Hikmat durdonalari** (tasavvuf, Rumiy, Attor, Naqshband, Yassaviy, Navoiy, Sa'diy…), **Bizning olimlar** (faqat hayotidan saboq bilan: sabr, ilmga muhabbat, xatodan o'rganish), **Hikoya** (davomli serial), **Koinot va inson** (hayrat → kamtarlik, shukr).
- Har ssenariy oxirida tomoshabinga ochiq, o'ylantiradigan savol yoki kichik amaliy taklif bo'lsin («Bugun kimga rahmat aytmagansiz?»).
- Postlarning ko'pchiligi animatsion video; kuniga 4 ta post (har 6 soatda), shundan 1 tasi rasmli karusel (14:17, tizim tanlaydi) — ular ham faqat tafakkur.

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
 "caption": "1-qator: izlanadigan kalit so'zlar bilan ilgak (ism/mavzu: «Xorazmiy kim edi», «Rumiy hikmati») + 1–2 qator mazmun + 👇 izoh CTA + 3–5 aniq heshteg"
}
```

Ixtiyoriy: `"style": "collage|kinetic"` (bo'lmasa ~40% kinetik — bej qog'oz, katta qizil serif kalit so'zlar; kalit so'zlarni `scene.kw` bilan berish mumkin), `"music": "wonder|mystery|calm|epic|none"`, `"sfx": "none|light|medium|rich"` — bo'lmasa avtomatik tasodifiy tanlanadi.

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
- **«Alloh» so'zi hech qayerda ochiq yozilmaydi va aytilmaydi** (say, text, title, cover, caption, dm, heshteg) — o'rniga «Yaratgan» deng. Tarkibida shu so'z bor nom va iboralarni ham «Yaratgan» bilan bering.
- `compare` sahnasida `a.value` va `b.value` (raqam) majburiy, aks holda ustunlar chizilmaydi.
- Til: o'zbek lotin. Tutuq belgisi: ‘ (o‘, g‘), ʼ emas.
- `say` ichida raqamlar SO'Z bilan yoziladi (ovoz to'g'ri o'qishi uchun); ekrandagi maydonlarda raqam.
- Uzunlik: odatda 60–95 so'z (≈ 30–45 soniya) — natijalar ko'rsatdiki, tomoshabinlar o'rtacha 6–11 soniya ko'ryapti, qisqa video oxirigacha ko'riladi. Faqat mavzu chindan talab qilsa 120 so'zgacha. Sahnalar soni 5–8.
- Birinchi jumla (birinchi 2 soniya) — eng kuchli da'vo yoki savol, kirish so'zlarisiz («Bilasizmi…», «Bugun…» bilan boshlamang). Har sahna yangi ma'lumot yoki burilish bersin, takror yo'q.
- Ulashish/saqlash chaqiruvi caption'ga avtomatik qo'shiladi — o'zingiz yozmang. Mavzu «do'stimga yuborsam» deydigan bo'lsin: hayratlanarli fakt, foydali bilim, o'zini tanish.
- Mavzu tanlashda `state/analytics.md` dagi seriyalar reytingiga qarang: kuchli seriyalardan ko'proq, zaiflaridan kamroq (lekin butunlay to'xtatmang).
- Muqova: 3 qator, har biri ≤ 18 belgi, birinchi soniyada ko'zni tortadigan kutilmagan da'vo.
- Faktlar faqat ishonchli, tekshirilgan; shubhali raqamni ishlatmang yoki "taxminan" deng.
- Mavzular Keto, savdo yoki biznes reklama bilan bog'liq bo'lmasin. Maqsad — tafakkurni ochish.
- Seriyalar (navbatma-navbat, ketma-ket ikki post bir xil seriyadan bo'lmasin):
  Bizning olimlar · Bolaga tushuntirgandek · Tafakkur · Koinot sirlari · Hayvonlar dunyosi · Inson tanasi ·
  Jumboq (javob caption oxirida, nuqtalardan keyin) · So‘zlar tarixi · Ixtirolar tarixi · Bilasizmi? ·
  Hikmat durdonalari (tasavvuf allomalari: Rumiy, Shams, Attor, Yassaviy, Naqshband, G‘ijduvoniy, Najmiddin Kubro, Navoiy — hikmat va hikoyalar; bahsli diniy masalalarsiz, samimiy va hurmat bilan)
- Fon (theme) mavzuga mos va xilma-xil bo'lsin; ketma-ket ikkita postda bir xil fon bo'lmasin.
- Mavzu takrorlanmasin: `scripts/` va `scripts/done/` dagi barcha mavzularni tekshiring.

# Davomli hikoyalar (scripts/story/*.json)

Har kuni soat 20:00 dagi post (STORY_HOUR=20, Toshkent) — hikoyaning navbatdagi qismi. Fayl nomi: `<NN-hikoya>-<qism>.json`, masalan `01-rasadxona-03.json`, keyingi hikoya `02-...` (nom bo'yicha tartib bilan chiqadi, keyin `scripts/story/done/` ga o'tadi).

Qo'shimcha maydonlar: `"story": "<slug>"`, `"episode": N`, `"series": "Hikoya · <Hikoya nomi>"`, `"cover": {..., "episode": "N-QISM"}`. `title` butun hikoya uchun bir xil.

Qism tuzilishi (5–6 sahna, 60–85 so'z):
1. `recap` (2-qismdan boshlab) — `text`: oldingi qismning intrigasi 1 jumlada; `say` "Oldingi qismda: ..." bilan boshlanadi. 1-qism `hook` bilan boshlanadi.
2. Oldingi qism savoliga JAVOB (birinchi 1–2 sahnada).
3. Hikoyani rivojlantirish.
4. Oxirgi sahna `cliff` — `text` (2–3 qator, eng qiziq joyda to'xtaydi, oxirgi qator sariq), `say` savol yoki tugallanmagan jumla bilan tugaydi; ixtiyoriy `stamp` (default "DAVOMI ERTAGA 20:00 DA"). Final qismda stamp: "YANGI HIKOYA — ERTAGA 20:00".
Caption: "N-qism. ..." + intriga + taxmin so'raydigan savol + "🔔 Davomi ertaga soat 20:00 da."

Hikoyalar haqiqiy tarixiy/ilmiy voqealarga asoslanadi (5–8 qism). Har bir fakt tekshiriladi; aniq bo'lmagani "rivoyatga ko'ra" deb beriladi.

## Ohang
MUROJAAT FAQAT «SIZ» BILAN: «sen», «senga», «xabaring», «qara», «yoz» kabi sensirash TAQIQLANADI — «siz», «sizga», «xabaringiz», «qarang», «yozing».
Samimiy, do'stona, hurmatli: tomoshabin bilan suhbatdek. Clickbait yolg'on yo'q — muqovadagi va'da videoda albatta ochiladi. Har bir post foydali bitta aniq bilim beradi.

## Izoh → DM ("sirni bilmoqchimisiz?")
Taxminan har 3-postdan birida ixtiyoriy `dm` bloki bo'ladi:
```json
"dm": {"keyword": "SIR", "reply": "DM matni: videoda aytilmagan BONUS fakt (tekshirilgan) + imzo",
       "public_reply": "DM’ga yubordik 📩",
       "cta": {"type": "cta", "icons": ["💬","🔑"], "text": "Qiziq savol\n?", "kw": ["sir"],
               "say": "<bonus haqida qiziqtiruvchi savol>. Bilmoqchi bo‘lsangiz, izohga “SIR” deb yozing — shaxsiy xabaringizga yuboramiz."},
       "caption_cta": "👇 Izohga «SIR» deb yozing — bonus sirni DM’ga yuboramiz 📩"}
```
Kalit so'z qisqa, bitta so'z (SIR, NEY, QUSH, FARZIN …), mavzuga mos. Oddiy `cta` sahnasi ham bo'lishi shart —
config/features.json da `"dm": false` bo'lsa o'shasi ishlatiladi. Bonus fakt ham tekshirilgan bo'lishi kerak.

## Harakatlar (`act`) — diktor aytgan harakatni ekranda ko'rsatish
`hook`, `icons`, `big` sahnalariga `"act": {...}` qo'shing — matndagi harakat vizual ko'rinadi:
- `{"type":"travel","icon":"🐫","from":"Samarqand","to":"Istanbul","pin2":"🕌"}` — yo'l chizig'i bo'ylab sayohat
- `{"type":"climb","icon":"🧗"}` — tepalikka chiqish · `{"type":"fall","icon":"🍎"}` — tushish
- `{"type":"measure","icon":"📏","text":"40 m"}` — o'lchov chizig'i · `{"type":"count","icon":"⭐","n":20,"text":"1018"}` — birma-bir sanash
- `{"type":"orbit","center":"🌍","icon":"🌙"}` — atrofida aylanish · `{"type":"fly","icon":"🐦"}` — uchish
- `{"type":"grow","icon":"🌱"}` — o'sish · `{"type":"write","icon":"✒️"}` — yozish · `{"type":"build","icon":"🏛️"}` — qurish
- `{"type":"explode","icon":"⭐","part":"✨"}` — portlash · `{"type":"split","icon":"🔵","n":8}` / `"merge"` — bo'linish/birlashish
- `{"type":"think","icon":"🧠"}` — o'ylash/anglash · `{"type":"beam","icon":"☀️","target":"🌍","text":"8 daqiqa"}` — nur/signal
Har ssenariyda 2–3 ta sahnaga mos `act` qo'ying (har sahnaga emas). Berilmasa, fe'llarga qarab avtomatik tanlanadi.

## Vizual uslub (birinchi post uslubi)
Videolar qog'oz-kesma personaj + manzara + harakat bilan chiziladi (matn kartochkalari emas). `big` sahnasi matni personajning
gap pufagida chiqadi, `icons` belgilari personaj yonida, `act` esa harakatni ko'rsatadi. Shuning uchun:
- har ssenariyda kamida 3 ta sahnaga `act` qo'ying (sayohat, yozish, qurish, o'sish, uchish, aylanish va h.k.);
- `big.text` qisqa bo'lsin (2–3 qator, har biri ≤ 22 belgi) — bu personajning gapi;
- ixtiyoriy `"actor": "scholar|child|guide"` (bo'lmasa seriyaga qarab tanlanadi).

## Hissiyot va tabassum (brend esda qolsin)
Har ssenariyda hissiyot yo'li bo'lsin: **qiziqish → hayrat → iliqlik yoki tabassum**.
- Kamida bitta yengil, samimiy hazil yoki kutilmagan qiyos (masalan: «Xorazmiy bugun yashaganida, telefoningiz unga mualliflik haqi to'lardi 😄»). Masxara yo'q, hech kimni kamsitmaslik.
- Bitta iliq lahza: tomoshabinni o'zi bilan bog'lash («Siz ham shunday qilasiz-ku…», «Ehtimol, sizning bobongiz ham…»).
- Oxirgi gap — yaxshi kayfiyat qoldiradigan, o'ylantiradigan yoki jilmaytiradigan bo'lsin.
- ElevenLabs ovozi uchun his-tuyg'u teglari (ixtiyoriy, ssenariyda 1–3 ta, `say` ichida, ingliz tilida kvadrat qavsda): `[excited]`, `[curious]`, `[whispers]`, `[laughs softly]`, `[warmly]`, `[amazed]`. Ular o'qilmaydi va subtitrda ko'rinmaydi; faqat ohangni o'zgartiradi. Masalan: `"say": "[whispers] Lekin hamma ham bu sirni bilmaydi…"`.
- Video oxiriga tizim o'zi brend kartasini qo'shadi (ko'z belgisi, "Basiyra mind — qalb ko'zi bilan ko'ring", tovush logotipi) — buni ssenariyga yozmang.
