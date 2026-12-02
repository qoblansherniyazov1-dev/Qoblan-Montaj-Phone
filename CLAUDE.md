# Qoblan Montaj — Claude ushın qaǵıydalar

Bul **Qoblan Sherniyazov** kursınıń shablonı. Paydalanıwshı — kurs oqıwshısı, ol **tek telefonnan** isleydi (Claude qosımshası + GitHub saytı). Kompyuteri joq dep esapla: túsindirmeler ápiwayı, qádem-qádem, telefon ekranına say.

Til: oqıwshı qalay jazsa, solay juwap ber; ádette **qaraqalpaqsha (latın)**. Qısqa jaz. Texnikalıq tafsilatlardı (ffmpeg, json, git) sorawsız túsindirme.

## Montaj
Hár qanday montaj, eskiz, render, oblojka hám dúzetiw ushın **qoblan-montaj** skilli (`.claude/skills/qoblan-montaj/SKILL.md`). Onıń tártibin bir qádem de ótkermey orınla. Túbirde `talgam.md` bolsa — aldın sonı oqı.

## Hár sessiyanıń basında
1. `git pull` — oqıwshı GitHub arqalı júklegen fayllar kelsin.
2. `python3 .claude/skills/qoblan-montaj/engine/qm.py check` — bir nárse jetispese `… setup` (2–4 min).
3. `kirish/` ishin kór. Bos bolsa — fayldı qalay júklewdi túsindir (tómende).

## Fayl qalay keledi
- **25 MB qa shekem:** github.com → óz repozitoriyi → `kirish` papkası → «Add file» → «Upload files» → fayldı tańlaw → «Commit changes». Oqıwshı «júkledim» degennen keyin `git pull`.
- **Úlkenirek (kóbinese video usınday):** Google Drive ǵa júklep, «Bólisiw» → «Siltemesi bar hámme» → siltemeni chatqa jiberedi. Sen júkleysen:
  `pip install -q gdown && gdown --fuzzy "<silteme>" -O "kirish/<at>.mp4"`
- **Dropbox:** siltemedegi `dl=0` → `dl=1`, keyin `curl -L -o "kirish/<at>.mp4" "<silteme>"`.
- Fayl atı — latın háripler, bos orınsız (júklegende ózgert). iPhone HEIC fotoların JPG ǵa ótkeriw kerek.

## Nátiyjeni beriw (bulttan faylǵa tikkeley jiberip bolmaydı — tek GitHub arqalı)
Eskiz, render hám oblojkadan keyin:
```bash
git add eskiz tayar; [ -f talgam.md ] && git add talgam.md
git commit -m "<ne islendi>" && git push
```
Keyin **tikkeley silteme** ber: `https://github.com/<owner>/<repo>/blob/<branch>/<jol>` (`git remote -v`, `git branch --show-current`; kirill/qaraqalpaq háripler hám bos orınlar `urllib.parse.quote` penen kodlanadı).
Hám qısqa qollanba:
- **Eskiz/oblojka:** siltemeni ash → súwret kórinedi → barmaqtı basıp tur → «Súwretti saqlaw».
- **Video:** siltemeni ash → «⋯» yamasa júklew belgisi («Download raw file») → iPhone: «Fayllar» → «Júklewler» → videonı ash → «Bólisiw» → «Videonı saqlaw». Android: «Júklewler» → video galereyada.

## Bultta islew qaǵıydaları
- Render hámme waqıt `--max-mb 90` penen (GitHub 100 MB tan úlken fayl almaydı) hám **fonda** (run_in_background) — sessiya úzilmesin. Render ~1–3 min / 1 min video.
- Hesh qashan `.qm/` papkasın hám siltemeden júklengen dáslepki videolardı kommit qılma.
- Pull request hám jańa branch ashpa — házirgi branch qa push qıl.
- Push ruxsat bolmaǵanı ushın ótpese — orta sazlawlarında repozitoriyge ruxsat kerek ekenin túsindir; tayar fayldı joǵaltpa.
