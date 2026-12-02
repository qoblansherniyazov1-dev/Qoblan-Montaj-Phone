# Qoblan Montaj — telefonnan Reels montajı (Claude)

**Qoblan Sherniyazov**tıń montaj kursı ushın shablon. Claude bultında isleydi — tek telefon kerek, kompyuter kerek emes.

## Ne isley aladı
**4 túr video:**
| Túr | Ne beresiz | Ne alasız |
|---|---|---|
| 🎤 Kameraǵa sóylew | bir yamasa bir neshe tik/gorizontal video | subtitr, akcent sózler, bas artındaǵı úlken sóz, plashkalar, kamera jaqınlawları |
| 🎙 Voiceover | dawıs + videolar/fotolar | kadrlar dawısqa sáykes jıynaladı, subtitr, sanlar, dizimler |
| ✨ Motion | tek ideya (tekst) | videosız animaciyalı Reels: sarlavhalar, sanaǵısh, xabarlamalar |
| 🎧 Podkast | uzın gorizontal video | eń jaqsı 20–60 s kesip alınadı, vertikal (1 yamasa 2 adam), subtitr |

**Hámme túrde:** artıq pauzalar hám qaytalanǵan dubllar avtomat kesiledi · bir neshe klip bir Reels ke birlesedi · fon muzıkası (sóylegende páseyedi) · gorizontal video vertikalǵa ótedi · dawıs effektleri · oblojka.

**10 look:** Navy, Rose, Cobalt, Aura, Gold, Beige, Blush, Podcast, SaaS, Orange.
Qaraqalpaq tili tolıq: `á ǵ ı ń ó ú` (latın) hám kirill.

## Ne kerek
- Telefonda **Claude** qosımshası (Pro yamasa onnan joqarı podpiska) hám brauzer.
- **github.com** akkauntı (biypul).
- Úlken videolar ushın Google Drive.

## Sazlaw (bir ret, ~10 minut)
1. **Shablonnıń nusqası.** Usı bette: «Use this template» → «Create a new repository» → atı, mısalı `montaj` → **Private** → «Create repository».
2. **GitHub'tı Claude'qa jalǵaw.** Claude qosımshası → menyu → **Code** → jańa sessiya → repozitoriy qosıw → «+ Basqasın jalǵaw» → GitHub'ta «Only select repositories» → óz `montaj` repozitoriyińiz → «Save» → Claude qosımshasına qaytıń.
3. **Orta (environment).** Jańa sessiyada «Default» → «+ Orta jasaw»:
   - Atı: `Montaj`
   - Tarmaqqa kiriw: **Tolıq (Full)** — modeller hám siltemedegi videolar ushın kerek
   - Sazlaw skripti — mınanı kóshirip qoyıń:
     ```
     bash setup.sh || true
     ```
   - «Jasaw».

## Hár montajda
1. **Fayllardı júklew:**
   - 25 MB qa shekem — github.com → óz repozitoriyińiz → `kirish` papkası → «Add file» → «Upload files» → «Commit changes»;
   - úlkenirek — Google Drive ǵa, «Bólisiw» → «Siltemesi bar hámme», siltemeni kóshirip alıń.
2. Claude → Code → jańa sessiya → `montaj` repozitoriyi, `Montaj` ortası.
3. Jazıń (mısallar):
   - «Videonı montajla» (+ Drive siltemesi)
   - «Dawısım hám fotolarımnan Reels qıl, cobalt»
   - «Videosız Reels qıl: Instagram'da 3 qáte. Aura look»
   - «Podkasttan 40 sekundlıq eń qızıqlı jerin kesip ber»
4. Sorawlarǵa juwap beriń: túri, look, **tekst** (bas sózlerdi *juldızsha* menen: `Búgin *montaj* úyrenemiz`), til, CTA sózi, muzıka.
5. **Eskizdi** silteme arqalı kóriń → «ok» yamasa dúzetiwlerdi jazıń.
6. Tayar videonıń siltemesin alıń → júklep alıń → galereyaǵa saqlań → jariyalań.

## Papkalar
- `kirish/` — videolar, fotolar, dawıs, muzıka
- `eskiz/` — render aldınan kadrlar
- `tayar/` — tayar videolar `_v1, _v2…` hám oblojkalar `.png`
- `talgam.md` — sizdiń jeke talǵamıńız; Claude ózi toltıradı hám keyingi videolarda esapqa aladı.

## Keńesler
- Videonı tik (9:16) túsiriń, jaqtılıq júzge tússin, mikrofon bolsa — jaqsı.
- Tekstti dál jiberiń: subtitr sol tekstten jasaladı, Whisper tek waqıtın tabadı.
- Bir videoda 3–6 akcent sóz jetkilikli.

---
Avtor: **Qoblan Sherniyazov**.
Sırttan alınǵan bólekler: Montserrat shrifti — SIL Open Font License (`.claude/skills/qoblan-montaj/fonts/OFL.txt`, `Ǵ ǵ` háripleri qosılǵan); júzdi tabıw (YuNet, MIT) hám adamdı ajıratıw (PP-HumanSeg, Apache-2.0) modelleri OpenCV Zoo dan sazlaw waqıtında júklenedi; sóylewdi tanıw — faster-whisper (MIT).
