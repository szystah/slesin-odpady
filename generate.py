#!/usr/bin/env python3
"""
Generuje pliki kalendarza (.ics) i data.js na podstawie harmonogramu
wywozu odpadów komunalnych – miasto i gmina Ślesin, rok 2027.

Użycie:  python3 generate.py
Wynik:   katalog ics/<rok>/ (155 plików) oraz plik data.js

Daty są przepisane z PDF-a dokładnie tak, jak w nim stoją (łącznie z
terminami przesuniętymi przez święta). Każdy ciąg liczb to dni miesiąca
od stycznia do czerwca (H1) lub od lipca do grudnia (H2). Nowy miesiąc
zaczyna się tam, gdzie liczba maleje.
"""
import datetime as dt
import json
import os
import shutil

YEAR = 2027
HERE = os.path.dirname(os.path.abspath(__file__))

TYPES = [
    # id, bit, nazwa w interfejsie, krótka nazwa w kalendarzu, opis do wydarzenia
    ("nies", 1, "Niesegregowane", "niesegregowane", "Niesegregowane (pojemniki lub worki koloru czerwonego)", "#C8332B"),
    ("popiol", 2, "Popiół i żużel", "popiół i żużel", "Popiół i żużel z palenisk domowych", "#5E6A63"),
    ("papier", 4, "Papier i plastik", "papier i plastik", "Segregowane: papier, plastik", "#2F6DB5"),
    ("szklo", 8, "Szkło", "szkło", "Segregowane: szkło", "#2E8B57"),
    ("bio", 16, "Biodegradowalne", "bio", "Biodegradowalne (worki koloru brązowego)", "#7B4A2A"),
]
FULL_MASK = sum(t[1] for t in TYPES)

DAYS_PL = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek"]
DAYS_ACC = ["w poniedziałki", "we wtorki", "w środy", "w czwartki", "w piątki"]

# Miejscowości w zbiorach (kolejność jak w harmonogramie)
GROUPS = {
    "pon": dict(weekday=0, places=[
        "Osiedle Powstańców Wielkopolskich", "Osiedle „Stare Miasto”",
        "Osiedle „Północ”", "Osiedle Krzyżka"]),
    "wto": dict(weekday=1, places=[
        "Honoratka", "Władysławów", "Rębowo", "Lubomyśle", "Dąbrowa Duża",
        "Dąbrowa Mała", "Biele", "Goranin", "Goraninek", "Lizawy", "Mikorzyn",
        "Różnowo", "Biskupie Sarnowskie", "Sarnowa", "Florentynowo"]),
    "sro": dict(weekday=2, places=[
        "Biskupie", "Kolonia Sarnowa", "Ostrowąż", "Giętkowo", "Ostrowąż-Kolonia",
        "Kijowiec", "Kijowskie Nowiny", "Ściany", "Kijowiec-Szyszynek", "Szyszynek",
        "Marianowo", "Szyszyn", "Helenowo", "Pole B", "Teodorowo",
        "Szyszyńskie Holendry", "Konstantynowo", "Konstantynówek", "Ostrowy",
        "Stanisławowo", "Żółwieniec"]),
    "czw": dict(weekday=3, places=[
        "Licheń Stary", "Julia", "Kępa", "Niedźwiady Małe", "Niedźwiady Duże",
        "Półwiosek Stary", "Półwiosek Nowy", "Wąsosze", "Wąsoskie Holendry",
        "Wygoda", "Smolarnia", "Trajbudy"]),
    "pia": dict(weekday=4, places=[
        "Głębockie Pierwsze", "Głębockie Drugie", "Witalisów", "Półwiosek Lubstowski",
        "Tokary", "Różopole", "Kolebki", "Kolebki-Frąsin", "Kolebki-Ługi", "Ignacewo",
        "Pogorzele", "Smolniki", "Smolniki Polskie", "Wierzelin", "Leśnictwo",
        "Piotrkowice", "Pogoń Gosławicka", "Pogoń Lubstowska", "Pogoń-Leśniczówka",
        "Bylew", "Bylew Parcele"]),
}

# (H1: styczeń–czerwiec, H2: lipiec–grudzień)
RAW = {
    "pon": {
        "nies": ("4 11 18 25 1 8 15 22 1 8 15 22 30 5 12 19 26 4 10 17 24 31 7 14 21 28",
                 "5 12 19 26 2 9 16 23 30 6 13 20 27 4 11 18 25 2 8 15 22 29 6 13 20 27"),
        "popiol": ("4 18 1 15 1 15 5 19 17 14", "12 9 6 4 18 8 22 6 20"),
        "papier": ("11 8 8 22 12 26 10 24 7 21", "5 19 2 16 13 27 11 25 15 13"),
        "szklo": ("8 10", "5 13 13"),
        "bio": ("4 18 1 15 1 15 5 19 4 17 31 14 28", "12 26 9 23 6 20 4 18 8 22 6 20"),
    },
    "wto": {
        "nies": ("5 12 19 26 2 9 16 23 2 9 16 23 30 6 13 20 27 4 11 18 25 1 8 15 22 29",
                 "6 13 20 27 3 10 17 24 31 7 14 21 28 5 12 19 26 2 9 16 23 30 7 14 21 28"),
        "popiol": ("5 19 2 16 2 16 6 20 18 15", "13 10 7 5 19 9 23 7 21"),
        "papier": ("12 9 9 23 13 27 11 25 8 22", "6 20 3 17 14 28 12 26 16 14"),
        "szklo": ("9 11", "6 14 14"),
        "bio": ("5 19 2 16 2 16 6 20 4 18 1 15 29", "13 27 10 24 7 21 5 19 9 23 7 21"),
    },
    "sro": {
        "nies": ("5 13 20 27 3 10 17 24 3 10 17 24 31 7 14 21 28 5 12 19 26 2 9 16 23 30",
                 "7 14 21 28 4 11 18 25 1 8 15 22 29 6 13 20 27 3 10 17 24 1 8 15 22 29"),
        "popiol": ("5 20 3 17 3 17 7 21 19 16", "14 11 8 6 20 10 24 8 22"),
        "papier": ("13 10 10 24 14 28 12 26 9 23", "7 21 4 18 15 29 13 27 17 15"),
        "szklo": ("10 12", "7 15 15"),
        "bio": ("5 20 3 17 3 17 7 21 5 19 2 16 30", "14 28 11 25 8 22 6 20 10 24 8 22"),
    },
    "czw": {
        "nies": ("7 14 21 28 4 11 18 25 4 11 18 25 1 8 15 22 29 6 13 20 28 3 10 17 24",
                 "1 8 15 22 29 5 12 19 26 2 9 16 23 30 7 14 21 28 4 12 18 25 2 9 16 23 30"),
        "popiol": ("7 21 4 18 4 18 8 22 20 17", "15 12 9 7 21 12 25 9 23"),
        "papier": ("14 11 11 25 15 29 13 28 10 24", "8 22 5 19 16 30 14 28 18 16"),
        "szklo": ("11 13", "8 16 16"),
        "bio": ("7 21 4 18 4 18 8 22 6 20 3 17", "1 15 29 12 26 9 23 7 21 12 25 9 23"),
    },
    "pia": {
        "nies": ("4 8 15 22 29 5 12 19 26 5 12 19 26 2 9 16 23 30 7 14 21 28 4 11 18 25",
                 "2 9 16 23 30 6 13 20 27 3 10 17 24 1 8 15 22 29 5 12 19 26 3 10 17 23 31"),
        "popiol": ("8 22 5 19 5 19 9 23 21 18", "16 13 10 8 22 12 26 10 23"),
        "papier": ("15 12 12 26 16 30 14 28 11 25", "9 23 6 20 17 1 15 29 19 17"),
        "szklo": ("12 14", "9 17 17"),
        "bio": ("8 22 5 19 5 19 9 23 7 21 4 18", "2 16 30 13 27 10 24 8 22 12 26 10 23"),
    },
}

# Szkło w 2027 r.: marzec, maj (I połowa) oraz lipiec, wrzesień, grudzień (II połowa)
GLASS_MONTHS = ((3, 5), (7, 9, 12))

# Znane przesunięcia przez święta (data, powód) – nie są błędami
KNOWN_SHIFTS = {
    "pon": {dt.date(2027, 3, 30): "Poniedziałek Wielkanocny (29.03)",
            dt.date(2027, 5, 4): "Święto Konstytucji 3 Maja",
            dt.date(2027, 11, 2): "Wszystkich Świętych (1.11)"},
    "wto": {},
    "sro": {dt.date(2027, 1, 5): "Trzech Króli (6.01)"},
    "czw": {dt.date(2027, 5, 28): "Boże Ciało (27.05)",
            dt.date(2027, 11, 12): "Święto Niepodległości (11.11)"},
    "pia": {dt.date(2027, 1, 4): "Nowy Rok (1.01)",
            dt.date(2027, 12, 23): "Wigilia (24.12)"},
}


def split_months(tokens, first_month):
    """Dzieli ciąg dni na miesiące: nowy miesiąc zaczyna się, gdy liczba maleje."""
    nums = [int(x) for x in tokens.split()]
    months, current = [], [nums[0]]
    for prev, cur in zip(nums, nums[1:]):
        if cur <= prev:
            months.append(current)
            current = []
        current.append(cur)
    months.append(current)
    assert len(months) == 6, (tokens, months)
    out = []
    for i, days in enumerate(months):
        for d in days:
            out.append(dt.date(YEAR, first_month + i, d))
    return out


def parse(group, type_id):
    h1, h2 = RAW[group][type_id]
    if type_id == "szklo":
        dates = []
        for tokens, months in zip((h1, h2), GLASS_MONTHS):
            assert len(tokens.split()) == len(months), (group, tokens, months)
            for d, m in zip(tokens.split(), months):
                dates.append(dt.date(YEAR, m, int(d)))
        return dates
    return split_months(h1, 1) + split_months(h2, 7)


def validate(all_dates):
    problems = 0
    for g, per_type in all_dates.items():
        wd = GROUPS[g]["weekday"]
        for t, dates in per_type.items():
            assert dates == sorted(dates), (g, t, "daty nie są posortowane")
            assert len(dates) == len(set(dates)), (g, t, "duplikaty")
            for d in dates:
                if d.weekday() != wd and d not in KNOWN_SHIFTS[g]:
                    problems += 1
                    print(f"UWAGA: {g}/{t} {d} wypada w {DAYS_PL[d.weekday()]}")
    return problems


# ---------- ICS ----------

def esc(text):
    return (text.replace("\\", "\\\\").replace(";", "\\;")
                .replace(",", "\\,").replace("\n", "\\n"))


def fold(line):
    """Składanie linii do 75 bajtów (RFC 5545), bez rozcinania znaków UTF-8."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return [line]
    parts, buf, size, limit = [], "", 0, 75
    for ch in line:
        n = len(ch.encode("utf-8"))
        if size + n > limit:
            parts.append(buf)
            buf, size, limit = " " + ch, 1 + n, 75
        else:
            buf += ch
            size += n
    parts.append(buf)
    return parts


def build_ics(group, mask, all_dates):
    g = GROUPS[group]
    chosen = [t for t in TYPES if mask & t[1]]
    by_date = {}
    for t in chosen:
        for d in all_dates[group][t[0]]:
            by_date.setdefault(d, []).append(t)

    places = ", ".join(g["places"])
    day_name = DAYS_PL[g["weekday"]]
    cal_name = f"Odpady – Ślesin {YEAR} ({day_name})"
    if mask != FULL_MASK:
        cal_name += ": " + ", ".join(t[3] for t in chosen)
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0",
        f"PRODID:-//Harmonogram odpadow Slesin {YEAR}//PL",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
        f"X-WR-CALNAME:{esc(cal_name)}",
        "X-WR-CALDESC:" + esc(f"Terminy wywozu odpadów komunalnych w {YEAR} r. Sprawdź oficjalny harmonogram urzędu."),
    ]
    for d in sorted(by_date):
        types_here = by_date[d]
        summary = "🗑️ Wywóz odpadów: " + ", ".join(t[3] for t in types_here)
        desc = "\n".join(t[4] for t in types_here) + f"\n\nMiejscowości: {places}"
        if d in KNOWN_SHIFTS[group]:
            desc += f"\n\nTermin przesunięty ze względu na święto: {KNOWN_SHIFTS[group][d]}."
        nxt = d + dt.timedelta(days=1)
        key = "".join(t[0][:2] for t in types_here)
        lines += [
            "BEGIN:VEVENT",
            f"UID:{group}-{d:%Y%m%d}-{key}@odpady-slesin-{YEAR}",
            f"DTSTAMP:{YEAR}0101T000000Z",
            f"DTSTART;VALUE=DATE:{d:%Y%m%d}",
            f"DTEND;VALUE=DATE:{nxt:%Y%m%d}",
            f"SUMMARY:{esc(summary)}",
            f"DESCRIPTION:{esc(desc)}",
            "TRANSP:TRANSPARENT",
            "BEGIN:VALARM", "ACTION:DISPLAY",
            "DESCRIPTION:" + esc("Jutro wywóz odpadów – wystaw pojemniki"),
            "TRIGGER:-PT6H",  # 18:00 w dniu poprzednim
            "END:VALARM",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    out = []
    for line in lines:
        out.extend(fold(line))
    return "\r\n".join(out) + "\r\n"


def main():
    all_dates = {g: {t[0]: parse(g, t[0]) for t in TYPES} for g in GROUPS}
    problems = validate(all_dates)
    print("Niezgodności dnia tygodnia:", problems)

    # Każdy rok ma własny katalog ics/<rok>/, więc stare lata zostają nietknięte
    ics_root = os.path.join(HERE, "ics")
    os.makedirs(ics_root, exist_ok=True)
    for old in os.listdir(ics_root):  # dawny układ bez roku w ścieżce
        if old.endswith(".ics"):
            os.remove(os.path.join(ics_root, old))
    ics_dir = os.path.join(ics_root, str(YEAR))
    if os.path.isdir(ics_dir):
        shutil.rmtree(ics_dir)
    os.makedirs(ics_dir)
    count = 0
    for g in GROUPS:
        for mask in range(1, FULL_MASK + 1):
            with open(os.path.join(ics_dir, f"{g}-{mask}.ics"), "w", encoding="utf-8", newline="") as f:
                f.write(build_ics(g, mask, all_dates))
            count += 1
    print("Zapisano plików .ics:", count)

    data = {
        "year": YEAR,
        "types": [dict(id=t[0], bit=t[1], name=t[2], color=t[5]) for t in TYPES],
        "groups": [
            dict(id=g, day=DAYS_PL[v["weekday"]], dayAcc=DAYS_ACC[v["weekday"]],
                 places=v["places"],
                 dates={t: [d.isoformat() for d in ds] for t, ds in all_dates[g].items()})
            for g, v in GROUPS.items()
        ],
    }
    with open(os.path.join(HERE, "data.js"), "w", encoding="utf-8") as f:
        f.write("// Plik generowany przez generate.py – nie edytuj ręcznie.\n")
        f.write("window.WASTE_DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
    print("Zapisano data.js")


if __name__ == "__main__":
    main()
