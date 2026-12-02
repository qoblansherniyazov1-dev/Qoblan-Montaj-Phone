# montaj.json hám elementler

Fayl: `.qm/<at>/montaj.json`. `plan` qańqasın jasaydı, sen onı dúzetesiń. Waqıtlar — tayar videonıń sekundları. Kadr 1080×1920.

## Ulıwma dúzilis
```json
{
 "type": "talking",            "look": "navy",       "accent": "#D8B67A",
 "duration": 24.5,
 "captions": {"style": "pop", "y": 1300, "size": 64, "case": "lower", "chunks": [
   {"s": 0.30, "e": 1.25, "words": [{"w": "Búgin", "s": 0.30, "e": 0.62, "a": false},
                                    {"w": "montaj", "s": 0.62, "e": 1.10, "a": true}]}]},
 "elements": [ ... ],
 "music": "kirish/muzika.mp3", "music_db": -20, "duck": true,
 "progress": true, "sfx": true
}
```
- `accent` — look akcentin ózgertiw (mısalı brend reńi). Kiyimniń reńine uqsas bolmasın.
- `captions.style`: `pop` (sóz sekirip shıǵadı, akcent úlkenirek hám reńli) · `karaoke` (hámme sóz kórinedi, aytılǵan sóz reńli plashkada) · `stack` (kishi qatar + ÚLKEN sóz) · `clean` (sózler kúńgirtten anıqqa). `y` — blok ortası (ádette 1300; iyekke jaqın bolsa dvijok ózi tómenletedi), `size` — qarip, `case` — `lower`/`upper`/`asis`.
- `chunks` — subtitr bólimleri: sózdi (`w`) dúzetiwge boladı (qáte jazıw), mánisti ózgertpe. `a: true` — akcent.
- `progress` — joqarıdaǵı jińishke progress sızıǵı; `sfx` — elementlerge avtomat dawıs effektleri.

## Hámme elementlerdiń ulıwma maydanları
`kind`, `s` (baslanıw), `e` (tamam), ixtiyariy: `y` (joqarǵı shet, px), `pos` (`top` — bastıń ústinde · `chest` — iyek penen subtitr arasında · `center` · `low` — subtitrdiń ústinde), `sfx` (`pop` `whoosh` `impact` `tick` `chime` `type` `riser` yamasa `none`).
`y` berilmese, dvijok júzge qarap orın tabadı. Tekst ishinde `*juldızsha*` — akcent reń.

## Tipografiya
**hero** — úlken sóz (1–3 sóz), ústinde kishi kicker, astında serif-kursiv qatar.
```json
{"kind": "hero", "s": 0.2, "e": 1.8, "text": "*10* MINUTTA", "kicker": "bir video", "sub": "telefonnan", "pos": "top"}
```
qosımsha: `size`, `case` (`upper`/`lower`/`asis`), `fill` (`ink` `accent` `grad` `fade` `glow`), `condense` (0.7–1.0).

**behind** — bas ARTINDAǴI úlken sóz (adam sózdiń aldında turadı). 1 sóz, ≤ 10 hárip.
```json
{"kind": "behind", "s": 0.1, "e": 2.2, "text": "SABAQ"}
```
qosımsha: `style` (`fade` `solid` `accent` `glow` `chrome`), `size`, `y`. Hook ushın eń kúshli element.

**title** — tolıq sahnalı sarlavha (motion, aq ekran): qatarlar `|` penen.
```json
{"kind": "title", "s": 3.0, "e": 5.6, "kicker": "eń kóp qáte", "text": "*3* QÁTE | montajda", "sub": "hám olardı dúzetiw"}
```

**quote** — citata: sózler birim-birim, `*bólek*` qara plashka ústinde.
```json
{"kind": "quote", "s": 8.0, "e": 11.5, "text": "Montaj — bul *ritm* hám dıqqat"}
```

**label** — erkin tekst: `text`, `size`, `role` (`black` `xbold` `bold` `medium` `serif`), `color` (`ink` `accent` `accent2` `dark` `paper` yamasa `#hex`), `align` (`center`/`left`), `x`.

## Plashkalar
**pill** — kalit sóz pill ishinde, shepten ashıladı.
```json
{"kind": "pill", "s": 4.1, "e": 6.0, "text": "TELEFONNAN"}
```
qosımsha: `style` (`solid` `glass` `dark` `grad`), `size`, `case: "asis"` (bas hárip qılmaw), `x`.

**plate** — gáptiń mánisi (2–5 sóz, 1–2 qatar), bastıń ústinde.
```json
{"kind": "plate", "s": 7.0, "e": 9.5, "text": "Montaj 10 minutta"}
```

## Media
**card** — ortadaǵı kartochka (foto yamasa video), kóteriledi.
```json
{"kind": "card", "s": 5.0, "e": 7.5, "media": "kirish/eskiz.jpg", "label": "nátiyje", "w": 640}
```
qosımsha: `h`, `keep_ratio: true`, `rotate` (−6…6), `grade` (`bw` `duo`), `border`, `media_in` (videonıń qaysı sekundınan), `x`.

**broll** — tolıq ekran video/foto (spiker kórinbeydi), aste push.
```json
{"kind": "broll", "s": 10.0, "e": 12.4, "media": "kirish/kadr.mp4", "media_in": 2.0}
```
qosımsha: `push` (false — qozǵalıssız), `fx` `fy` (0…1, kesiw orayı), `grade`.

**scene** — tolıq ekran fon (spikerdi jabadı): `bg`: `look` · `paper` · `white` · `dark` · `accent`. Ústine `counter`, `list`, `title` qoy, shegaralarına `transition`.

## UI hám sanlar
**notif** — iOS xabarlaması (1–3), joqarıdan túsedi.
```json
{"kind": "notif", "s": 2.0, "e": 4.5, "items": [
  {"title": "Instagram", "body": "Jańa jazılıwshı: +318", "icon": "IG"},
  {"title": "Tólem", "body": "Siz 500 000 sum aldıńız", "icon": "$"}]}
```
qosımsha: `stagger` (ádette 0.35), `dark: true`, `time` (ádette «házir»).

**counter** — san sanaydı (0 → 1 200).
```json
{"kind": "counter", "s": 3.0, "e": 5.5, "from": 0, "to": 1200, "suffix": "+", "label": "kórilgen video"}
```
qosımsha: `prefix`, `decimals`, `panel: false` (plashkasız).

**list** — ✓ belgili dizim, qatarlar birim-birim.
```json
{"kind": "list", "s": 6.0, "e": 9.0, "items": ["Subtitr", "Plashka", "Oblojka"]}
```

**cta** — kommentariya maydanı, sóz jazıladı.
```json
{"kind": "cta", "s": 21.5, "e": 24.5, "word": "MONTAJ", "line": "Kommentariyaǵa jazıń"}
```

## Kamera hám ótiwler
**zoom** — `mode`: `punch` (0.2 s ta jaqınlaw), `push` (aste jaqınlaw), `pull` (aste alıslaw); `to`: 1.05–1.18. Júzdiń orayına qaray.
```json
{"kind": "zoom", "s": 3.4, "e": 6.1, "to": 1.1, "mode": "punch"}
```
**transition** — `t` waqıtında: `flash` (`color`: `white`/`accent`), `blur` (blur-zoom punch), `blinds` (jalyuzi), `whip` (qaptal tez súrilis); `d` — blinds/whip uzınlıǵı (0.32).
```json
{"kind": "transition", "t": 6.1, "style": "blinds"}
```
Bir videoda 1–3 túr ótiw; hár kesiwge emes — mánis ózgergende.
