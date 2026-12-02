# 4 túr video

Hámmesi bir dvijokta, tek qádemleri hám elementleri basqa. Qosımsha múmkinshilikler (kesiw, birlestiriw, muzıka, 9:16) hámme túrde isleydi.

## 1. talking — kameraǵa sóylew
**Kiriw:** bir yamasa bir neshe video (telefonnan, tik yamasa gorizontal). Tekst — juldızshalar menen.
```bash
$QM new v1 --type talking --look navy --lang kk --text .qm/tekst_v1.txt --cta MONTAJ kirish/1.mp4 kirish/2.mp4
$QM cuts v1 && $QM assemble v1 && $QM plan v1
```
- Kliplerdiń tártibi = buyrıqtaǵı fayllar tártibi (berilmese — kirish/ dagı álipbe tártibi).
- `cuts`: 0.35 s tan uzın pauzalar kesiledi, qaytalanǵan gáptiń **aldınǵı** dublı taslanadı (eń sońǵı tolıq dubl qaladı). Jump-cut seziledi — plan hár ekinshi bólekke punch-in (1.08) qoyadı, sonda kesiw «montaj» bolıp kórinedi.
- Elementler: `behind` (bas artında úlken sóz), `hero`, `pill`, `plate`, `card` (b-roll kartochka), `counter`, `notif`, `cta`.
- Aq ekranlı sahna (spiker joq): `scene` (bg: paper/white) + `counter`/`list`/`title` + eki ótiw (`transition`).

## 2. voiceover — dawıs + kadrlar (video/foto)
**Kiriw:** dawıs faylı (m4a/mp3/wav yamasa videonıń dawısı) + kirish/ dagı video hám fotolar.
```bash
$QM new v2 --type voiceover --look cobalt --lang kk --voice kirish/dawis.m4a --text .qm/tekst_v2.txt kirish/*.jpg kirish/*.mp4
$QM cuts v2 && $QM assemble v2 && $QM plan v2
```
- `cuts` dawıstaǵı pauza hám dubllardı kesedi. `assemble` kadrlardı gáp shegaralarında 1.6–3.6 s ta almastıradı (kadr az bolsa — qaytalanadı); fotolarǵa aste push qoyıladı.
- Elementler: `hero`, `title` (serif + qalıń sans juplıǵı), `counter`, `list`, `quote`, `notif`; footage ústinde `pill`.
- Basqa tártip yamasa uzınlıq kerek bolsa: `.qm/<at>/timeline.json` emes, fayllardı kerekli tártipte berip qaytadan `new` + `assemble`.
- Fotolar B&W/duotone: `broll` elementinde `"grade": "duo"` (cobalt look ushın).

## 3. motion — tek ideyadan motion-grafika (video kerek emes)
**Kiriw:** tekst faylı: hár qatar — bir sahna: `kicker | BAS *akcent* | sub` (yamasa ápiwayı gáp).
```bash
$QM new v3 --type motion --look aura --text .qm/ideya_v3.txt --cta KURS --music kirish/muzika.mp3
$QM plan v3
```
- Sahna uzınlıǵı sóz sanına qarap 2.2–4.5 s. Fon — look fonı (gradient + dán; saas — qozǵalatuǵın jaqtılıq daqları, navy — bólekshe, beige — sheńberler).
- `plan` dan keyin sahnalardı bayıt: `counter`, `list`, `notif`, `quote`, `card` (foto bolsa), sahna sayın 1 ótiw.
- Dawıs joq — muzıka −12 dB, SFX hár elementte. Muzıka bolmasa da SFX qaladı.

## 4. podcast — uzın videodan qısqa klip (podkast, interv'yu)
**Kiriw:** gorizontal (16:9) uzın video, bir yamasa eki adam.
```bash
$QM new v4 --type podcast --look podcast --lang kk kirish/podkast.mp4
$QM find v4                       # tekst waqıtları menen — eń kúshli 20–60 s ti tańla
$QM cuts v4 --range 812.4-861.0   # usı aralıqtaǵı pauzalar ǵana kesiledi
$QM assemble v4 --reframe auto    # auto | face | split | fit
$QM plan v4
```
- `auto`: eki adam teń kórinse — **split** (ústi-astına eki kadr), bir adam — **face** (júzge qaray kesiw), júz kishi/joq — **fit** (bulıńǵır fon + ortada tolıq kadr).
- Subtitr ádette `stack` (kishi qatar + ÚLKEN sóz). Akcent sózlerge `pill` (terrakota).
- Bir neshe aralıqtı biriktiriw: `cuts` tan keyin `.qm/<at>/cuts.json` daǵı `segments` dizimin qolda tolıqtır (hár birine `file`, `in`, `out`).

## Qosımsha múmkinshilikler
| Kerek | Qalay |
|---|---|
| Pauza hám dubllardı kesiw | `cuts` (avtomat). Qattıraq: `--gap 0.25`; jumsaǵıraq: `--gap 0.6`; dubllardı qaldırıw: `--keep-retakes` |
| Bir neshe klipti birlestiriw | `new` ge fayllardı kerekli tártipte ber; hár fayl kesiledi hám izbe-iz qosıladı |
| Fon muzıkası | `--music kirish/m.mp3` (yamasa kirish/ dagı atında «music/muz» bar fayl). Sóylegende avtomat páseyedi (ducking). Gómsklik: `montaj.json` → `music_db` (ádette −20, motion −12) |
| Gorizontal → vertikal | avtomat (`--reframe auto`); qolda: `assemble <at> --reframe face|fit|split|cover`; bir bólek ushın — `cuts.json` taǵı bólekke `"reframe": "fit"` |
| Fayl úlken (GitHub 100 MB) | `render --max-mb 90` |
