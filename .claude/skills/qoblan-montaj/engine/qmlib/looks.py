# -*- coding: utf-8 -*-
"""10 look: reńler hám hár elementtiń kórinisi. Kod tek usı tokenlerdi oqıydı."""
from .core import hex_rgb, luminance

# caption: pop (sóz sekirip shıǵadı) | karaoke (aytılǵan sóz plashkada) | stack (kishi qatar + úlken sóz) | clean
# hero.fill: ink | accent | grad (accent2→accent) | fade (aq→móldir) | glow (altın jıltır)
# behind: fade | solid | accent | glow | chrome ;  pill/plate: solid | glass | dark | grad
LOOKS = {
    "navy": dict(title="Navy Premium", bg=("#0E1A2E", "#18294A"), ink="#F4EFE6", accent="#D8B67A",
                 accent2="#F3E3BF", dark="#0E1A2E", paper="#F3EEE4", caption="pop", cap_case="lower",
                 hero=dict(role="black", case="upper", condense=1.0, fill="ink"), serif=True,
                 behind="solid", pill="glass", plate="glass", trans=("blur", "flash"),
                 particles=True, grain=0.035, sfx="soft"),
    "rose": dict(title="Rose Words-Behind", bg=("#2A0A16", "#4A0F26"), ink="#FFFFFF", accent="#E0457B",
                 accent2="#FF8FB1", dark="#2A0A16", paper="#FFF0F5", caption="pop", cap_case="lower",
                 hero=dict(role="black", case="upper", condense=0.72, fill="fade"), serif=False,
                 behind="fade", pill="solid", plate="solid", trans=("flash", "whip"),
                 particles=False, grain=0.03, sfx="punchy"),
    "cobalt": dict(title="Cobalt Editorial", bg=("#F3F5F9", "#E4E9F4"), ink="#0F1630", accent="#2443E0",
                   accent2="#9AA6C4", dark="#0F1630", paper="#FFFFFF", caption="clean", cap_case="asis",
                   hero=dict(role="xbold", case="asis", condense=1.0, fill="ink"), serif=True,
                   behind="accent", pill="solid", plate="solid", trans=("blinds", "whip"),
                   particles=False, grain=0.02, sfx="click"),
    "aura": dict(title="Cobalt Aura", bg=("#F2F1EC", "#E4E2DA"), ink="#0B0D14", accent="#2340D8",
                 accent2="#6F86F2", dark="#05070F", paper="#FFFFFF", caption="clean", cap_case="lower",
                 hero=dict(role="black", case="upper", condense=1.0, fill="accent"), serif=True,
                 behind="accent", pill="solid", plate="solid", trans=("flash", "blur"),
                 particles=False, grain=0.045, sfx="epic"),
    "gold": dict(title="Gold Glow", bg=("#3A0F4A", "#5B1E6E"), ink="#FFFFFF", accent="#FFC83D",
                 accent2="#FF9F1C", dark="#111111", paper="#FFF8E6", caption="pop", cap_case="upper",
                 hero=dict(role="black", case="upper", condense=1.0, fill="glow"), serif=False,
                 behind="glow", pill="solid", plate="solid", pill_fill="#FFD23F", trans=("blinds", "blur"),
                 particles=False, grain=0.02, sfx="punchy"),
    "beige": dict(title="Beige Growth", bg=("#EFE6DA", "#E6D9C7"), ink="#1C1A17", accent="#E0703A",
                  accent2="#F0A47A", dark="#2B2622", paper="#FFFFFF", caption="clean", cap_case="asis",
                  hero=dict(role="xbold", case="asis", condense=1.0, fill="ink"), serif=True,
                  behind="solid", pill="dark", plate="dark", trans=("whip", "flash"),
                  particles=False, grain=0.02, circles=True, sfx="soft"),
    "blush": dict(title="Blush Luxury", bg=("#1A0508", "#3B0A14"), ink="#FFFFFF", accent="#E9A5B5",
                  accent2="#C2185B", dark="#1A0508", paper="#F7F4F2", caption="pop", cap_case="upper",
                  hero=dict(role="black", case="upper", condense=1.0, fill="ink"), serif=True,
                  behind="chrome", pill="solid", plate="solid", pill_fill="#C2185B", trans=("flash", "blur"),
                  particles=False, grain=0.03, sfx="cinema"),
    "podcast": dict(title="Podcast Ad", bg=("#2B1A12", "#3A2418"), ink="#FFFFFF", accent="#C8643B",
                    accent2="#E59A72", dark="#2B1A12", paper="#FFF6EF", caption="stack", cap_case="lower",
                    hero=dict(role="xbold", case="upper", condense=1.0, fill="ink"), serif=False,
                    behind="accent", pill="solid", plate="solid", trans=("blur",),
                    particles=False, grain=0.02, sfx="soft"),
    "saas": dict(title="SaaS Glow", bg=("#050806", "#0B1A10"), ink="#FFFFFF", accent="#3BE37A",
                 accent2="#1DB954", dark="#050806", paper="#0F1A13", caption="clean", cap_case="asis",
                 hero=dict(role="bold", case="asis", condense=1.0, fill="ink"), serif=False,
                 behind="glow", pill="glass", plate="glass", trans=("blur", "flash"),
                 particles=False, grain=0.015, blobs=True, sfx="click"),
    "orange": dict(title="Orange Copper", bg=("#1E1410", "#2E1C14"), ink="#FFFFFF", accent="#D67032",
                   accent2="#FFC48C", dark="#1D2333", paper="#FFFFFF", cream="#FFF1E2", caption="pop",
                   cap_case="lower", hero=dict(role="black", case="upper", condense=1.0, fill="grad"),
                   serif=False, behind="chrome", pill="grad", plate="grad", trans=("flash",),
                   particles=False, grain=0.02, sfx="soft"),
}
ALIASES = {"navy premium": "navy", "rose words-behind": "rose", "cobalt editorial": "cobalt",
           "cobalt aura": "aura", "gold glow": "gold", "beige growth": "beige", "blush luxury": "blush",
           "podcast ad": "podcast", "saas glow": "saas", "copper": "orange", "mıs": "orange"}
# Video túrine qarap ádettegi look
DEFAULT_LOOK = {"talking": "navy", "voiceover": "cobalt", "motion": "aura", "podcast": "podcast"}


def get(name, accent=None):
    key = ALIASES.get((name or "").lower(), (name or "").lower())
    if key not in LOOKS:
        raise KeyError(name)
    L = dict(LOOKS[key])
    L["key"] = key
    if accent:
        L["accent"] = accent
    rgb = {}
    for k in ("ink", "accent", "accent2", "dark", "paper", "cream", "pill_fill"):
        if L.get(k):
            rgb[k] = hex_rgb(L[k])
    rgb["bg"] = (hex_rgb(L["bg"][0]), hex_rgb(L["bg"][1]))
    L["rgb"] = rgb
    L["light_bg"] = luminance(rgb["bg"][0]) > 0.45
    return L


def names():
    return list(LOOKS)
