"""Sets, reps and rest per exercise, from the training plan.

sets: number of sets shown; optional: the last set is optional ("2-3 sets").
reps: (min, max) target reps; rest: (min, max) rest in seconds.
side: True when the reps are per side (rest after both sides).
unit: "s" when the "reps" are seconds held (plank), shown as "30–45 s".
pace: seconds per rep for the time estimate (default 4).
muscles: the "Spieren" text the sync writes into the sheet.
since: the exercise was replaced on this date (id kept for the sheet row);
       "Vorige keer" and the hints ignore older sessions.
"""

TRAINING = {
    # Day 1: Upper A
    "incline-press": dict(sets=3, reps=(8, 10), rest=(120, 120), muscles="Bovenborst, voorkant schouders & triceps"),
    "one-arm-row": dict(sets=3, reps=(8, 10), rest=(90, 90), side=True, muscles="Lats (brede rugspieren) & biceps"),
    "flat-press": dict(sets=3, reps=(10, 12), rest=(120, 120), muscles="Borst & triceps"),
    "cs-row": dict(sets=3, reps=(10, 12), rest=(60, 90), since="2026-12-01", muscles="Triceps"),
    "lateral-raise": dict(sets=3, reps=(12, 15), rest=(60, 90), muscles="Zijkant schouders"),
    "incline-curl": dict(sets=3, optional=True, reps=(10, 12), rest=(60, 60), muscles="Biceps"),
    # Day 2: Lower A
    "bulgarian": dict(sets=3, reps=(8, 10), rest=(90, 120), side=True, muscles="Quadriceps & billen"),
    "goblet": dict(sets=3, reps=(10, 12), rest=(90, 90), muscles="Quadriceps, billen & core"),
    "rdl": dict(sets=3, reps=(10, 12), rest=(90, 90), muscles="Hamstrings & billen"),
    "calf": dict(sets=3, reps=(12, 15), rest=(60, 60), muscles="Kuiten"),
    "situp": dict(sets=3, reps=(12, 15), rest=(60, 60), bodyweight=True, muscles="Buikspieren"),
    # Day 3: Upper B
    "shoulder-press": dict(sets=3, reps=(8, 10), rest=(120, 120), muscles="Schouders & triceps"),
    "pullover": dict(sets=3, reps=(10, 12), rest=(90, 90), since="2026-11-27", muscles="Lats (brede rugspieren), bovenrug & biceps"),
    "incline-fly": dict(sets=3, reps=(12, 15), rest=(90, 90), muscles="Borst"),
    "rear-delt": dict(sets=3, reps=(12, 15), rest=(60, 90), since="2026-11-26", muscles="Achterkant schouders & bovenrug"),
    "tricep-ext": dict(sets=3, reps=(10, 12), rest=(60, 90), muscles="Triceps"),
    "hammer": dict(sets=3, optional=True, reps=(10, 12), rest=(60, 60), muscles="Biceps & onderarmen"),
    # Day 4: Lower B
    "front-squat": dict(sets=3, reps=(8, 10), rest=(120, 120), since="2026-12-06", muscles="Quadriceps, billen & core"),
    "sumo-squat": dict(sets=3, reps=(10, 12), rest=(90, 90), since="2026-12-06", muscles="Billen, binnenkant dijen & quadriceps"),
    "glute-bridge": dict(sets=3, reps=(12, 15), rest=(90, 90), muscles="Glutes (Grote bilspier) & hamstrings"),
    "seated-calf": dict(sets=3, reps=(15, 20), rest=(60, 60), since="2026-12-06", muscles="Kuiten (diepe kuitspier)"),
    "dead-bug": dict(sets=3, reps=(8, 8), rest=(60, 60), side=True, since="2026-12-06", muscles="Core (diepe buikspieren)"),
    # Buikspierkwartier: any day
    "ab-crunch": dict(sets=3, reps=(12, 15), rest=(30, 30), muscles="Bovenste buikspieren"),
    "reverse-crunch": dict(sets=3, reps=(10, 12), rest=(30, 30), bodyweight=True, muscles="Onderste buikspieren"),
    "bicycle-crunch": dict(sets=3, reps=(12, 12), rest=(30, 30), side=True, bodyweight=True, pace=2,
                           muscles="Schuine buikspieren"),
    "plank": dict(sets=3, reps=(30, 45), rest=(30, 30), unit="s", bodyweight=True, muscles="Hele core"),
    "side-plank": dict(sets=2, reps=(20, 30), rest=(30, 30), unit="s", side=True, bodyweight=True,
                       muscles="Schuine buikspieren & zijkant"),
}


def rest_text(t):
    lo, hi = t["rest"]
    return f"{lo} s" if lo == hi else f"{lo}–{hi} s"


def reps_text(t):
    lo, hi = t["reps"]
    txt = str(lo) if lo == hi else f"{lo}–{hi}"
    return txt + (" s" if t.get("unit") == "s" else "")


def rest_badge(ex_id):
    t = TRAINING[ex_id]
    return f'<span class="badge rest">⏱ Rust {rest_text(t)}</span>'


def log_block(ex_id, name):
    t = TRAINING[ex_id]
    lo, hi = t["reps"]
    rows = []
    for i in range(1, t["sets"] + 1):
        if i > 1:
            # rest between two sets; tap to start the rest timer
            rows.append(f'<button type="button" class="set-rest" data-after="{i - 1}" '
                        f'aria-label="Start rust na set {i - 1}"><span>{rest_text(t)} rust</span></button>')
        opt = t.get("optional") and i == t["sets"]
        label = f"Set {i}" + (" <small>(optioneel)</small>" if opt else "")
        kg = ('<span class="bw">eigen gewicht</span>' if t.get("bodyweight") else
              f'<input class="kg" type="text" inputmode="decimal" placeholder="kg" aria-label="{name} set {i} gewicht in kg">')
        rows.append(
            f'<div class="set-row" data-set="{i}">'
            f'<span class="set-name">{label}</span>{kg}'
            f'<input class="reps" type="text" inputmode="numeric" placeholder="{reps_text(t)}" '
            f'aria-label="{name} set {i} {"seconden" if t.get("unit") == "s" else "herhalingen"}">'
            f'<button type="button" class="set-done" aria-pressed="false">✓ Klaar</button></div>')
    side = " per kant" if t.get("side") else ""
    return (f'<div class="log" data-ex="{ex_id}" data-name="{name}" data-min="{lo}" data-max="{hi}" '
            f'data-rest="{t["rest"][0]}" data-rest-max="{t["rest"][1]}" data-sets="{t["sets"]}" '
            f'data-optional="{1 if t.get("optional") else 0}" data-side="{1 if t.get("side") else 0}" '
            f'data-bw="{1 if t.get("bodyweight") else 0}" data-since="{t.get("since", "")}" data-muscles="{t.get("muscles", "")}" data-unit="{t.get("unit", "")}" data-pace="{t.get("pace", "")}">'
            f'<div class="log-head"><strong>Vandaag</strong>'
            f'<span class="log-target">{t["sets"] - (1 if t.get("optional") else 0)}{"–" + str(t["sets"]) if t.get("optional") else ""} × {reps_text(t)}{side} · rust {rest_text(t)}</span>'
            f'<button type="button" class="rest-btn">⏱ Start rust</button></div>'
            f'<p class="log-prev"></p>'
            + "".join(rows) +
            '<p class="log-hint" aria-live="polite"></p></div>')
