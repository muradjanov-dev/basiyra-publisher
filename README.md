# Basiyra Publisher

Instagram Reels'ni navbatdan avtomatik joylaydi: har 6 soatda, kuniga 4 marta (Toshkent 02:17, 08:17, 14:17 — karusel, 20:17 — hikoya qismi).

## Qanday ishlaydi
1. Video `queue/<akkaunt>/<NNN-nom>/` papkasiga qo'yiladi: `video.mp4` + `post.json`.
2. GitHub Actions jadval bo'yicha eng birinchi papkani oladi va Instagram'ga joylaydi.
3. Joylangan post `done/<akkaunt>/` ga ko'chadi (video o'chiriladi, havola `result.json` da).
4. Post oldidan akkaunt username tekshiriladi — boshqa sahifaga tushib ketmaydi.

## post.json
```json
{ "caption": "Beruniy Yerni qanday o'lchagan? ...", "not_before": "2026-12-20T09:00:00+05:00" }
```
`not_before` ixtiyoriy — shu vaqtdan oldin joylanmaydi.

## Video talablari (Reels)
MP4 (H.264 + AAC), 9:16, 1080×1920, 3–90 soniya.

## Secrets (Settings → Secrets and variables → Actions)
- `IG_TOKEN_MAIN` — Meta System User tokeni (basiyra_mind)
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` — ixtiyoriy, har post haqida xabar

## Yangi akkaunt qo'shish
`config/accounts.json` ga yozuv qo'shing, `queue/<nom>/` papkasini oching va workflow'ga yangi secret qo'shing.

## Qo'lda ishga tushirish
Actions → Instagram publish → Run workflow → `check` (tokenni tekshirish) yoki `publish`.
