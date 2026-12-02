"""Modern Hinglish polish for Telegram messages.
Rules: Hindi word order (verb at the end), English for market terms, English verb + karna/hona,
one spelling per word, 'previous day' / 'next session' instead of the ambiguous 'kal'."""
import re

RULES = [
    (r"~-(?=\d)", "~"),
    (r"Gap (up|down) ~([\d,]+) \((big|small|flat)\) — Sensex open ~([\d,]+)",
     r"Gap \1 ~\2 (\3) — Sensex ka expected open ~\4"),
    (r"Big gap: (?:yesterday|previous day) ka close ([\d,]+) tak wapas aana kam hota hai \((~?\d+%) din\)",
     r"Big gap hai — previous close (\1) tak wapas aana kam hota hai, sirf \2 din"),
    (r"Aise din (~?\d+%) baar (?:yesterday|previous day) ka close ke (neeche|upar) khatam hote hain",
     r"Aise \1 din previous close ke \2 hi close hote hain"),
    (r"Open (?:yesterday|previous day) ki range ke (neeche|upar) \(([\d,]+)\) → (~?\d+%) din bahar hi tikta hai",
     r"Open previous day ki range ke \1 hai (\2) — \3 din price range ke bahar hi rehta hai"),
    (r"Direction \(open ke baad\): 10:15 ke baad — gap se direction nahi pata chalta\.?",
     "Direction 10:15 ke baad clear hogi — sirf gap se direction pata nahi chalta."),
    (r"Clear direction: (UP|DOWN) — (?:Yesterday|Previous day|yesterday|previous day) ka (high|low) toot ke tika hai\.",
     r"Clear direction: \1 — previous day ka \2 toot gaya aur price hold kar raha hai."),
    (r"Real move (↑|↓) — (?:yesterday|previous day) ka (high|low) ([\d,]+) toot ke hold\.",
     r"Real move \1 — previous day ka \2 (\3) toota aur price hold kar raha hai."),
    (r"Fake move (↑|↓) — (?:yesterday|previous day) ka (high|low) ([\d,]+) sweep, wapas andar\.?",
     r"Fake move \1 — previous day ka \2 (\3) sweep hua, phir price wapas range mein aa gaya."),
    (r"prev close ([\d,]+) abhi baaki", r"previous close \1 abhi fill nahi hua"),
    (r"history: (\d+%) din same day touch, normal (\d+%)", r"history: \1 din usi din touch hota hai, normally \2"),
    (r"Bias: No clear edge", "Bias: koi clear edge nahi"),
    (r"baaki din \((\d+%)\)", r"baaki din ki range (\1)"),
    (r"Watch \(proven nahi\): Sensex: (?:yesterday|previous day) ka (low|high) ke (neeche|upar) (?:breakdown|breakout) hold",
     r"Watch (abhi proven nahi): Sensex previous day ke \1 ke \2 hold kar raha hai"),
    (r"Watch \(proven nahi\): 3\+ bade stocks (?:yesterday|previous day) ka (low|high) ke (neeche|upar) hold",
     r"Watch (abhi proven nahi): 3+ heavyweights previous day ke \1 ke \2 hold kar rahe hain"),
    (r"Watch \(proven nahi\)", "Watch (abhi proven nahi)"),
    (r"Aaj: (UP|DOWN) day — Sensex (?:yesterday|previous day) ka (high|low) \(([\d,]+)\) toot ke (upar|neeche) close\.",
     r"Aaj: \1 day — Sensex ne previous day ka \2 (\3) toda aur \4 close hua."),
    (r"Aaj: Range day — Sensex (?:yesterday|previous day) ki range \(([^)]+)\) ke andar close\.",
     r"Aaj: Range day — Sensex previous day ki range (\1) ke andar hi close hua."),
    (r"(?:Tomorrow|Next session) ka direction 10:15 ke baad(?: clear hoga)?\.?",
     "Next session ka direction 10:15 ke baad clear hoga."),
    (r"(?:Tomorrow ka|Next session ki|tomorrow ka|next session ki) range \((\d+%)\)", r"Next session ki expected range (\1)"),
    (r"View change: daily close ([\d,]+) \(equilibrium\) ke (neeche|upar)",
     r"View tab badlega jab daily close \1 (equilibrium) ke \2 hoga"),
    (r"Week: real move (↑|↓) at ([\d,]+)", r"Week: real move \1 — \2 toot ke hold hua"),
    (r"Week: fake move (↑|↓) at ([\d,]+)", r"Week: fake move \1 — \2 sweep hua, phir price wapas andar aa gaya"),
    (r"9:15–10:15: sirf dekho\.?", "9:15–10:15: sirf observe karo — direction 10:15 ke baad clear hogi."),
    (r"Watch live:", "Watch record (live):"),
    (r"(?<![A-Za-z])(?:w_)?break_down\b", "Sensex breakdown"),
    (r"(?<![A-Za-z])(?:w_)?break_up\b", "Sensex breakout"),
    (r"(?<![A-Za-z])(?:w_)?heavy_down\b", "Heavyweights breakdown"),
    (r"(?<![A-Za-z])(?:w_)?heavy_up\b", "Heavyweights breakout"),
    (r"(?<![A-Za-z])(?:w_)?smt_high\b", "SMT at high"),
    (r"(?<![A-Za-z])(?:w_)?trap_high\b", "Fake move at high"),
    (r"highs ke paas pause(?! le)", "highs ke paas pause le rahi hai"),
    (r"lows ke paas pause(?! le)", "lows ke paas pause le rahi hai"),
    (r"Pehla ghanta (?:yesterday|previous day) ki range ke andar raha", "Pehla ghanta previous day ki range ke andar hi raha"),
    (r"first hour (?:yesterday|previous day) ki range \(([^)]+)\) ke andar\.", r"first hour previous day ki range (\1) ke andar hi raha."),
    (r"Clear direction nahi \(abhi tak\)", "Abhi tak clear direction nahi"),
    (r"Price (?:yesterday|previous day) ki range ke andar hai", "price previous day ki range ke andar hai"),
    (r"\bYesterday (ka|ki|ke)\b", r"Previous day \1"),
    (r"\byesterday (ka|ki|ke)\b", r"previous day \1"),
]

def polish(text):
    if not isinstance(text, str):
        return text
    for p, r in RULES:
        text = re.sub(p, r, text)
    return text
