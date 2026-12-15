"""Erzeugt die KiCad-Schaltbilder der DAW-Abschnitte aus der InHouse-Bibliothek.

Die Schaltpläne werden nicht von Hand gezeichnet: dieses Skript setzt sie aus
den Symbolen der Bibliothek `PCM_InHouse_Libary` zusammen, rechnet alle
Anschlusspunkte aus und schreibt die `.kicad_sch`-Dateien. Anschließend
exportiert es die Bilder als SVG (schwarz/weiß, ohne Zeichnungsrahmen).

Die Umschalter gibt es in der InHouse-Bibliothek nicht; sie werden als
projekteigene Symbole in der Schaltplan-Datei selbst definiert (zwei
Zungenstellungen, je Ausrichtung). Das Motorsymbol fehlt dort ebenfalls und
kommt aus `Motor.kicad_sym` der KiCad-Standardbibliothek (neben der
Installation von `kicad-cli`). Alles andere kommt aus der InHouse-Bibliothek.

Aufruf (aus dem Projektordner):
    uv run --frozen python Messtechnik/kicad/build_skizzen.py

Ergebnis:
    Messtechnik/kicad/gewichtet.kicad_sch
    Messtechnik/kicad/r2r.kicad_sch
    Messtechnik/images/daw-gewichtet.svg
    Messtechnik/images/daw-r2r.svg
"""

import math
import os
import re
import subprocess
import textwrap
import uuid

import sext

HIER = os.path.dirname(os.path.abspath(__file__))
BILDER = os.path.join(HIER, "..", "images")

LIB = os.path.expanduser(
    "~/Documents/KiCad/10.0/3rdparty/symbols/local_inhouse-libary/InHouse_Libary.kicad_sym")
LIBNAME = "PCM_InHouse_Libary"
KICAD_CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"

# Symbole, die es in der InHouse-Bibliothek nicht gibt, kommen aus der
# Standardbibliothek von KiCad, z. B. das Motorsymbol.
KICAD_SYMBOLE = os.path.join(os.path.dirname(os.path.dirname(KICAD_CLI)),
                             "share", "kicad", "symbols")
MOTOR_LIB = os.path.join(KICAD_SYMBOLE, "Motor.kicad_sym")

SCHRIFT = 2.0            # Textgröße in mm
BEMERKUNG = 1.6          # kleinere Schrift für Zusätze wie MSB/LSB
ZAHL = re.compile(r"\((?P<key>at|xy|center|start|end) (?P<x>-?[\d.]+) (?P<y>-?[\d.]+)")
RAHMEN = 3.0             # Rand um den Inhalt in mm


# --------------------------------------------------------------- Bibliothek --
def roh_symbol(name, pfad=LIB):
    """Symboldefinition unverändert aus der Bibliothek holen (Textblock)."""
    text = open(pfad, encoding="utf-8").read()
    marke = '\t(symbol "%s"\n' % name
    start = text.index(marke)
    tiefe, i = 0, start
    while True:
        if text[i] == "(":
            tiefe += 1
        elif text[i] == ")":
            tiefe -= 1
            if tiefe == 0:
                break
        i += 1
    return text[start:i + 1]


def bibliotheks_symbol(name, pfad=LIB, libname=LIBNAME):
    """Wie roh_symbol, aber mit Bibliotheks-Präfix im Symbolnamen."""
    roh = roh_symbol(name, pfad)
    return roh.replace('(symbol "%s"' % name, '(symbol "%s:%s"' % (libname, name), 1)


def ohne_pinnummern(text):
    """Pin-Nummern eines Bibliothekssymbols ausblenden.

    In einem Schaltbild ohne Bestueckungsangaben stoeren die Nummern mehr, als
    sie helfen; die Anschluesse ergeben sich aus der Schaltung.
    """
    if "(pin_numbers" in text:
        return re.sub(r"\(pin_numbers\s*\(hide (yes|no)\)\s*\)",
                      "(pin_numbers\n\t\t\t(hide yes)\n\t\t)", text, count=1)
    zeile, rest = text.split("\n", 1)
    return zeile + "\n\t\t(pin_numbers\n\t\t\t(hide yes)\n\t\t)" + rest


def ohne_pinamen(text):
    """Pin-Namen ausblenden (beim Motorsymbol stehen sonst + und - im Bild)."""
    return re.sub(r"\(pin_names\s*\(offset ([\d.]+)\)\s*\)",
                  "(pin_names\n\t\t\t(offset \\1)\n\t\t\t(hide yes)\n\t\t)",
                  text, count=1)


def symbol_info(name, pfad=LIB):
    """Anschlüsse und Ausdehnung eines Bibliothekssymbols."""
    knoten = sext.parse(roh_symbol(name, pfad))
    anschl = {}
    for unter in sext.find(knoten, "symbol"):
        teile = unter[1].rsplit("_", 2)
        einheit = int(teile[1]) if len(teile) == 3 and teile[1].isdigit() else 0
        for pin in sext.find(unter, "pin"):
            at = sext.first(pin, "at")
            anschl.setdefault(einheit, []).append(
                (sext.value(pin, "number", 1), float(at[1]), float(at[2])))
    punkte = []
    for art, g in sext.graphics(knoten):
        if art == "rectangle":
            a, b = sext.first(g, "start"), sext.first(g, "end")
            punkte += [(float(a[1]), float(a[2])), (float(b[1]), float(b[2]))]
        elif art == "polyline":
            punkte += [(float(p[1]), float(p[2])) for p in sext.first(g, "pts")[1:]]
        elif art == "circle":
            c, r = sext.first(g, "center"), float(sext.value(g, "radius", 1))
            punkte += [(float(c[1]) - r, float(c[2]) - r),
                       (float(c[1]) + r, float(c[2]) + r)]
    for liste in anschl.values():
        punkte += [(x, y) for _, x, y in liste]
    return anschl, punkte


# ------------------------------------------------------- eigene Umschalter ----
def umschalter_symbol(arm, com="oben"):
    """Umschalter (SPDT) als projekteigenes Symbol.

    arm:   (links|rechts) – Zungenstellung,
    com:   (oben|unten) – wo der bewegliche Anschluss liegt.
    """
    vz = 1 if com == "oben" else -1          # +1: COM oben (Bibliothekskoordinaten)
    dreh = 1 if arm == "links" else -1
    pivot = (0, vz * 1.27)
    kontakte = [(dreh * -2.54, -vz * 1.27), (dreh * 2.54, -vz * 1.27)]
    ziel = (-2.54 * dreh, -vz * 1.27)
    anker = (2.54 * -dreh, -vz * 1.27)
    name = "Umschalter_%s_%s" % (arm, com)

    def kreis(cx, cy):
        return ('\t\t\t(circle\n\t\t\t\t(center %g %g)\n\t\t\t\t(radius 0.381)\n'
                '\t\t\t\t(stroke\n\t\t\t\t\t(width 0.1524)\n\t\t\t\t\t(type default)\n'
                '\t\t\t\t)\n\t\t\t\t(fill\n\t\t\t\t\t(type none)\n\t\t\t\t)\n\t\t\t)'
                % (cx, cy))

    def pin(nummer, x, y, winkel, name_):
        return ('\t\t\t(pin passive line\n\t\t\t\t(at %g %g %g)\n\t\t\t\t(length 2.54)\n'
                '\t\t\t\t(name "%s"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n'
                '\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
                '\t\t\t\t(number "%s"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n'
                '\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)'
                % (x, y, winkel, name_, nummer))

    def eigenschaft(name_, wert, hide=True):
        return ('\t\t(property "%s" "%s"\n\t\t\t(at 0 0 0)\n\t\t\t(hide yes)\n'
                '\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n'
                '\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)'
                % (name_, wert) if hide else
                '\t\t(property "%s" "%s"\n\t\t\t(at 0 0 0)\n\t\t\t(show_name no)\n'
                '\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n'
                '\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)'
                % (name_, wert))

    teile = ['\t(symbol "%s:%s"' % ("MTRS_Schaltbilder", name),
             '\t\t(pin_numbers\n\t\t\t(hide yes)\n\t\t)',
             '\t\t(pin_names\n\t\t\t(offset 0.254)\n\t\t\t(hide yes)\n\t\t)',
             '\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
             '\t\t(in_pos_files yes)\n\t\t(duplicate_pin_numbers_are_jumpers no)',
             eigenschaft("Reference", "S"),
             eigenschaft("Value", name),
             eigenschaft("Footprint", ""),
             eigenschaft("Datasheet", ""),
             eigenschaft("Description", "Umschalter")]

    # Grafik: Drehpunkt, zwei feste Kontakte, Zunge, gestrichelte Steuerlinie
    teile.append('\t\t(symbol "%s_0_1"' % name)
    teile.append(kreis(*pivot))
    for cx, cy in kontakte:
        teile.append(kreis(cx, cy))
    teile.append(
        '\t\t\t(polyline\n\t\t\t\t(pts\n\t\t\t\t\t(xy %g %g)\n\t\t\t\t\t(xy %g %g)\n\t\t\t\t)\n'
        '\t\t\t\t(stroke\n\t\t\t\t\t(width 0.1524)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n'
        '\t\t\t\t(fill\n\t\t\t\t\t(type none)\n\t\t\t\t)\n\t\t\t)'
        % (pivot[0] + 0.28 * dreh, pivot[1] - 0.28 * vz,
           ziel[0] - 0.28 * dreh, ziel[1] + 0.28 * vz))
    teile.append(
        '\t\t\t(polyline\n\t\t\t\t(pts\n\t\t\t\t\t(xy %g %g)\n\t\t\t\t\t(xy %g %g)\n\t\t\t\t)\n'
        '\t\t\t\t(stroke\n\t\t\t\t\t(width 0.1524)\n\t\t\t\t\t(type dash)\n\t\t\t\t)\n'
        '\t\t\t\t(fill\n\t\t\t\t\t(type none)\n\t\t\t\t)\n\t\t\t)'
        % (-0.8, pivot[1], -3.81, pivot[1]))
    teile.append('\t\t)')

    # Anschlüsse: 1 = beweglicher Kontakt, 2 = U_Ref-Seite, 3 = GND-Seite
    teile.append('\t\t(symbol "%s_1_1"' % name)
    teile.append(pin("1", 0, vz * 3.81, 270 if vz > 0 else 90, "COM"))
    teile.append(pin("2", -2.54, -vz * 3.81, 90 if vz > 0 else 270, "A"))
    teile.append(pin("3", 2.54, -vz * 3.81, 90 if vz > 0 else 270, "B"))
    teile.append('\t\t)')
    teile.append('\t)')

    anschl = {1: [("1", 0.0, vz * 3.81), ("2", -2.54, -vz * 3.81), ("3", 2.54, -vz * 3.81)]}
    punkte = [pivot, ziel, anker] + kontakte + [(0, vz * 3.81), (-2.54, -vz * 3.81),
                                                (2.54, -vz * 3.81), (-3.81, pivot[1])]
    return "\n".join(teile), name, anschl, punkte


def umschalter_name(arm, com):
    return "Umschalter_%s_%s" % (arm, com)


# ----------------------------------------------------------------- Aufbau -----
def anschlusspunkte(anker, winkel, spiegeln, anschl):
    """Alle Anschlusspunkte eines Symbols in Zeichenkoordinaten (Y nach unten)."""
    aus = {}
    for nummer, x, y in anschl:
        if spiegeln == "x":
            y = -y
        elif spiegeln == "y":
            x = -x
        a, b = x, -y
        t = math.radians(winkel)
        aus[nummer] = (anker[0] + a * math.cos(t) + b * math.sin(t),
                       anker[1] - a * math.sin(t) + b * math.cos(t))
    return aus


class Plan:
    def __init__(self, projekt):
        self.projekt = projekt
        self.uuid = str(uuid.uuid4())
        self.libs = []
        self.items = []
        self.punkte = []

    def _merke(self, *punkte):
        self.punkte += [(round(p[0], 3), round(p[1], 3)) for p in punkte]

    def lib(self, text):
        self.libs.append(textwrap.indent(textwrap.dedent(text), "\t\t"))

    def symbol(self, name, anker, winkel, ref, wert, anschl, ausdehnung,
               wert_pos=None, wert_justify=None, spiegeln=None, einheit=1,
               wert_groesse=None, wert_winkel=0):
        punkte = anschlusspunkte(anker, winkel, spiegeln, anschl.get(einheit, []))
        # Ausdehnung des Symbolkörpers mitdrehen
        t = math.radians(winkel)
        koerper = []
        for x, y in ausdehnung:
            if spiegeln == "x":
                y = -y
            elif spiegeln == "y":
                x = -x
            a, b = x, -y
            koerper.append((anker[0] + a * math.cos(t) + b * math.sin(t),
                            anker[1] - a * math.sin(t) + b * math.cos(t)))
        if koerper:
            self._merke((min(p[0] for p in koerper), min(p[1] for p in koerper)),
                        (max(p[0] for p in koerper), max(p[1] for p in koerper)))
        if punkte:
            self._merke(*punkte.values())

        groesse = wert_groesse or SCHRIFT
        pos = wert_pos or (anker[0], anker[1])
        if wert:                       # Beschriftung gehoert ins Bildfenster
            breite = textbreite(wert, groesse)
            if wert_justify == "right":
                self._merke((pos[0] - breite, pos[1] - 2.5), (pos[0] + 1, pos[1] + 2.5))
            elif wert_justify == "left":
                self._merke((pos[0] - 1, pos[1] - 2.5), (pos[0] + breite, pos[1] + 2.5))
            else:
                self._merke((pos[0] - breite / 2, pos[1] - 2.5),
                            (pos[0] + breite / 2, pos[1] + 2.5))
        just = ("\n\t\t\t\t\t(justify %s)" % wert_justify) if wert_justify else ""
        spiegel = ("\n\t\t(mirror %s)" % spiegeln) if spiegeln else ""
        pinzeilen = "\n".join(
            '\t\t(pin "%s"\n\t\t\t(uuid "%s")\n\t\t)' % (n, uuid.uuid4())
            for n in sorted(punkte, key=lambda s: int(s)))
        block = (
            '\t(symbol\n'
            '\t\t(lib_id "%s")\n'
            '\t\t(at %g %g %g)%s\n'
            '\t\t(unit %d)\n'
            '\t\t(body_style 1)\n'
            '\t\t(exclude_from_sim no)\n'
            '\t\t(in_bom yes)\n'
            '\t\t(on_board yes)\n'
            '\t\t(in_pos_files yes)\n'
            '\t\t(dnp no)\n'
            '\t\t(fields_autoplaced no)\n'
            '\t\t(uuid "%s")\n'
            '\t\t(property "Reference" "%s"\n'
            '\t\t\t(at %g %g 0)\n'
            '\t\t\t(hide yes)\n'
            '\t\t\t(show_name no)\n'
            '\t\t\t(do_not_autoplace no)\n'
            '\t\t\t(effects\n'
            '\t\t\t\t(font\n'
            '\t\t\t\t\t(size %g %g)\n'
            '\t\t\t\t)\n'
            '\t\t\t)\n'
            '\t\t)\n'
            '\t\t(property "Value" "%s"\n'
            '\t\t\t(at %g %g %g)\n'
            '\t\t\t(show_name no)\n'
            '\t\t\t(do_not_autoplace no)\n'
            '\t\t\t(effects\n'
            '\t\t\t\t(font\n'
            '\t\t\t\t\t(size %g %g)\n'
            '\t\t\t\t)%s\n'
            '\t\t\t)\n'
            '\t\t)\n'
            '\t\t(property "Footprint" ""\n'
            '\t\t\t(at %g %g 0)\n'
            '\t\t\t(hide yes)\n'
            '\t\t\t(show_name no)\n'
            '\t\t\t(do_not_autoplace no)\n'
            '\t\t\t(effects\n'
            '\t\t\t\t(font\n'
            '\t\t\t\t\t(size 1.27 1.27)\n'
            '\t\t\t\t)\n'
            '\t\t\t)\n'
            '\t\t)\n'
            '%s\n'
            '\t\t(instances\n'
            '\t\t\t(project "%s"\n'
            '\t\t\t\t(path "/%s"\n'
            '\t\t\t\t\t(reference "%s")\n'
            '\t\t\t\t\t(unit %d)\n'
            '\t\t\t\t)\n'
            '\t\t\t)\n'
            '\t\t)\n'
            '\t)'
            % (name, anker[0], anker[1], winkel, spiegel, einheit, uuid.uuid4(),
               ref, pos[0], pos[1], groesse, groesse,
               wert, pos[0], pos[1], wert_winkel, groesse, groesse, just,
               anker[0], anker[1], pinzeilen, self.projekt, self.uuid, ref, einheit))
        self.items.append(block)

    def wire(self, *punkte):
        """KiCad speichert je Leiterstueck genau zwei Punkte -- eine Polylinie
        wird deshalb in einzelne Segmente zerlegt."""
        self._merke(*punkte)
        for a, b in zip(punkte, punkte[1:]):
            pts = "\n".join("\t\t\t(xy %g %g)" % (round(p[0], 4), round(p[1], 4))
                            for p in (a, b))
            self.items.append(
                '\t(wire\n\t\t(pts\n%s\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n'
                '\t\t\t(type default)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (pts, uuid.uuid4()))

    def junction(self, *punkte):
        for p in punkte:
            self.items.append(
                '\t(junction\n\t\t(at %g %g)\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n'
                '\t\t(uuid "%s")\n\t)' % (p[0], p[1], uuid.uuid4()))

    def klemme(self, punkt, radius=0.508):
        """Offenes Leitungsende: kleiner Kreis wie beim Masse-Symbol, nur
        ohne Balken -- so enden Leitungen, die aus dem Bild hinausfuehren
        (U_Ref, U_a, U_Soll), sichtbar als Anschlusspunkt."""
        self._merke((punkt[0] - radius, punkt[1] - radius),
                    (punkt[0] + radius, punkt[1] + radius))
        self.items.append(
            '\t(circle\n\t\t(center %g %g)\n\t\t(radius %g)\n'
            '\t\t(stroke\n\t\t\t(width 0.1524)\n\t\t\t(type default)\n\t\t)\n'
            '\t\t(fill\n\t\t\t(type none)\n\t\t)\n\t\t(uuid "%s")\n\t)'
            % (punkt[0], punkt[1], radius, uuid.uuid4()))

    def label(self, text, punkt, justify="left", winkel=0):
        breite = textbreite(text)
        self._merke((punkt[0], punkt[1] - 2), (punkt[0] + breite, punkt[1] + 2)
                    if justify == "left" else
                    (punkt[0] - breite, punkt[1] - 2))
        self.items.append(
            '\t(label "%s"\n\t\t(at %g %g %d)\n\t\t(fields_autoplaced yes)\n'
            '\t\t(effects\n\t\t\t(font\n\t\t\t\t(size %g %g)\n\t\t\t)\n'
            '\t\t\t(justify %s bottom)\n\t\t)\n\t\t(uuid "%s")\n\t)'
            % (text, punkt[0], punkt[1], winkel, SCHRIFT, SCHRIFT, justify, uuid.uuid4()))

    def text(self, text, punkt, justify="left", groesse=None):
        groesse = groesse or SCHRIFT
        breite = textbreite(text, groesse)
        self._merke((punkt[0], punkt[1] - 2), (punkt[0] + breite, punkt[1] + 2)
                    if justify == "left" else
                    (punkt[0] - breite, punkt[1] - 2))
        self.items.append(
            '\t(text "%s"\n\t\t(exclude_from_sim no)\n\t\t(at %g %g 0)\n'
            '\t\t(effects\n\t\t\t(font\n\t\t\t\t(size %g %g)\n\t\t\t)\n'
            '\t\t\t(justify %s)\n\t\t)\n\t\t(uuid "%s")\n\t)'
            % (text, punkt[0], punkt[1], groesse, groesse, justify, uuid.uuid4()))

    def schreiben(self, pfad):
        x0 = min(p[0] for p in self.punkte) - RAHMEN
        y0 = min(p[1] for p in self.punkte) - RAHMEN
        x1 = max(p[0] for p in self.punkte) + RAHMEN
        y1 = max(p[1] for p in self.punkte) + RAHMEN
        dx, dy = RAHMEN - x0, RAHMEN - y0
        breite, hoehe = round(x1 - x0, 2), round(y1 - y0, 2)

        inhalt = "\n".join(self.items)
        # alle Koordinaten um (dx, dy) verschieben
        inhalt = verschiebe(inhalt, dx, dy)
        libs = verschiebe("\n".join(self.libs), 0, 0)

        rahmen = (
            '(kicad_sch\n'
            '\t(version 20260306)\n'
            '\t(generator "eeschema")\n'
            '\t(generator_version "10.0")\n'
            '\t(uuid "%s")\n'
            '\t(paper "User" %g %g)\n'
            '\t(lib_symbols\n%s\n\t)\n'
            '%s\n'
            '\t(sheet_instances\n'
            '\t\t(path "/"\n'
            '\t\t\t(page "1")\n'
            '\t\t)\n'
            '\t)\n'
            '\t(embedded_fonts no)\n'
            ')'
            % (self.uuid, breite, hoehe, libs, inhalt))
        with open(pfad, "w", encoding="utf-8", newline="") as f:
            f.write(rahmen.replace("\n", "\r\n"))
        return breite, hoehe




def textbreite(text, groesse=None):
    """Grobe Breite einer Beschriftung in mm (Zeichenzahl mal mittlere Breite)."""
    sichtbar = re.sub(r"[_^{}]", "", text)
    return (groesse or SCHRIFT) * 0.72 * len(sichtbar) + 1.5


def verschiebe(text, dx, dy):
    def ersetze(m):
        return "(%s %g %g" % (m.group("key"), float(m.group("x")) + dx,
                              float(m.group("y")) + dy)
    return ZAHL.sub(ersetze, text)


# --------------------------------------------------------------- Schaltungen --
def gewichteter_daw():
    """Gewichteter Widerstands-DAW, 4 Bit, invertierender Summierer."""
    plan = Plan("gewichtet")
    r_anschl, r_form = symbol_info("R")
    op_anschl, op_form = symbol_info("LM358")
    gnd_anschl, gnd_form = symbol_info("GND_Europe")

    plan.lib(bibliotheks_symbol("R"))
    plan.lib(ohne_pinnummern(bibliotheks_symbol("LM358")))
    plan.lib(bibliotheks_symbol("GND_Europe"))
    switche = {}
    for arm in ("links", "rechts"):
        text, name, anschl, form = umschalter_symbol(arm, "oben")
        switche[arm] = (anschl, form)
        plan.lib(text)

    xl = [25.4, 35.56, 45.72, 55.88]
    y_bus, y_res, y_sw = 20.32, 24.13, 33.02
    y_ref, y_gnd = 41.91, 46.99
    x_op, y_op = 76.2, 22.86
    x_tap, y_rf, x_rf = 63.5, 12.7, 71.12

    omp = anschlusspunkte((x_op, y_op), 0, "x", op_anschl[1])
    assert abs(omp["2"][1] - y_bus) < 1e-6, omp       # (-)-Eingang auf der Sammelschiene
    # Rueckfuehrung hinter dem Ausgangsanschluss abgreifen, nicht im Dreieck
    x_out = omp["1"][0] + 5.08
    x_label = x_out + 7.62

    plan.wire((xl[0], y_bus), (omp["2"][0], y_bus))    # Sammelschiene
    for i, x in enumerate(xl):
        bit = 3 - i
        stellung = "links" if (3 - i) in (3, 1) else "rechts"
        wert = ["R", "2R", "4R", "8R"][i]
        plan.symbol(LIBNAME + ":R", (x, y_res), 0, "R%d" % (i + 1), wert, r_anschl, r_form,
                    wert_pos=(x - 2.4, y_res), wert_justify="right")
        plan.junction((x, y_bus))
        plan.wire((x, y_res + 3.81), (x, y_sw - 3.81))          # R -> Umschalter
        anschl, form = switche[stellung]
        plan.symbol("MTRS_Schaltbilder:" + umschalter_name(stellung, "oben"),
                    (x, y_sw), 0, "S%d" % (i + 1), "", {1: anschl[1]}, form)
        plan.wire((x - 2.54, y_sw + 3.81), (x - 2.54, y_ref))  # Kontakt -> U_Ref
        plan.wire((x + 2.54, y_sw + 3.81), (x + 2.54, y_gnd))  # Kontakt -> GND
        plan.junction((x - 2.54, y_ref), (x + 2.54, y_gnd))
        plan.text("b_{%d}" % bit, (x - 4.3, y_sw - 1.27), justify="right")
        if bit in (3, 0):                      # hoechst- bzw. niederwertigstes Bit
            plan.text("MSB" if bit == 3 else "LSB", (x - 4.3, y_sw + 1.7),
                      justify="right", groesse=BEMERKUNG)

    x_ende = xl[-1] + 2.54                                     # letzte Anschlussstelle
    plan.wire((19.05, y_ref), (x_ende, y_ref))                 # Schienen
    plan.wire((19.05, y_gnd), (x_ende, y_gnd))
    plan.klemme((19.05, y_ref))                                # offenes Ende U_Ref
    plan.label("U_{Ref}", (18.03, y_ref), justify="right")
    plan.symbol(LIBNAME + ":GND_Europe", (19.05, y_gnd), 0, "#PWR01", "GND",
                gnd_anschl, gnd_form, wert_pos=(19.05, y_gnd + 4.3))

    plan.symbol(LIBNAME + ":LM358", (x_op, y_op), 0, "U1", "OPV", op_anschl, op_form,
                spiegeln="x", wert_pos=(x_op, y_op + 8.6))
    plan.wire((omp["3"][0], omp["3"][1]), (omp["3"][0], y_sw))  # (+) an Masse
    plan.symbol(LIBNAME + ":GND_Europe", (omp["3"][0], y_sw), 0, "#PWR02", "GND",
                gnd_anschl, gnd_form, wert_pos=(omp["3"][0], y_sw + 4.3))

    plan.junction((x_tap, y_bus))                               # Rückkopplung
    plan.wire((x_tap, y_bus), (x_tap, y_rf), (x_rf - 3.81, y_rf))
    plan.symbol(LIBNAME + ":R", (x_rf, y_rf), 90, "R5", "R_{f} = R/2", r_anschl, r_form,
                wert_pos=(x_rf, y_rf - 2.6), wert_winkel=90)
    plan.wire((x_rf + 3.81, y_rf), (x_out, y_rf), (x_out, y_op))
    plan.junction((x_out, y_op))
    plan.wire((omp["1"][0], omp["1"][1]), (x_label, y_op))       # Ausgang
    plan.klemme((x_label, y_op))                               # offenes Ende U_Soll
    plan.label("U_{Soll}", (x_label + 1.27, y_op), justify="left")

    return plan, "gewichtet"


def r2r_netzwerk():
    """R-2R-Netzwerk, 4 Bit, Ausgang am MSB-Knoten (links)."""
    plan = Plan("r2r")
    r_anschl, r_form = symbol_info("R")
    gnd_anschl, gnd_form = symbol_info("GND_Europe")

    plan.lib(bibliotheks_symbol("R"))
    plan.lib(bibliotheks_symbol("GND_Europe"))
    switche = {}
    for arm in ("links", "rechts"):
        text, name, anschl, form = umschalter_symbol(arm, "unten")
        switche[arm] = (anschl, form)
        plan.lib(text)

    kx = [25.4, 35.56, 45.72, 55.88]      # links = hoechstwertiges Bit
    y_node = 40.64
    y_2r, y_sw = 36.83, 29.21
    y_ref, y_gnd = 16.51, 19.05
    x_out = 12.7                          # Ausgang am MSB-Knoten, links
    x_rail = 66.04                        # rechtes Schienenende, dort beschriftet

    for i, x in enumerate(kx):
        bit = 3 - i                       # MSB links, LSB rechts
        stellung = "links" if i in (0, 2) else "rechts"
        plan.junction((x, y_node))
        plan.symbol(LIBNAME + ":R", (x, y_2r), 0, "R%d" % (i + 1), "2R", r_anschl, r_form,
                    wert_pos=(x - 2.4, y_2r), wert_justify="right")
        anschl, form = switche[stellung]
        plan.symbol("MTRS_Schaltbilder:" + umschalter_name(stellung, "unten"),
                    (x, y_sw), 0, "S%d" % (i + 1), "", {1: anschl[1]}, form)
        plan.wire((x - 2.54, y_sw - 3.81), (x - 2.54, y_ref))
        plan.wire((x + 2.54, y_sw - 3.81), (x + 2.54, y_gnd))
        plan.junction((x - 2.54, y_ref), (x + 2.54, y_gnd))
        plan.text("b_{%d}" % bit, (x - 4.3, y_sw + 1.27), justify="right")
        if bit in (3, 0):                 # hoechst- bzw. niederwertigstes Bit
            plan.text("MSB" if bit == 3 else "LSB", (x - 4.3, y_sw + 4.0),
                      justify="right", groesse=BEMERKUNG)

        if i < len(kx) - 1:
            xm = (x + kx[i + 1]) / 2
            plan.wire((x, y_node), (xm - 3.81, y_node))
            plan.symbol(LIBNAME + ":R", (xm, y_node), 90, "R%d" % (6 + i), "R", r_anschl, r_form,
                        wert_pos=(xm, y_node + 2.6), wert_winkel=90)
            plan.wire((xm + 3.81, y_node), (kx[i + 1], y_node))

    plan.wire((kx[0] - 2.54, y_ref), (x_rail, y_ref))
    plan.wire((kx[0] + 2.54, y_gnd), (x_rail, y_gnd))
    plan.klemme((x_rail, y_ref))                              # offenes Ende U_Ref
    plan.label("U_{Ref}", (x_rail + 1.27, y_ref), justify="left")
    plan.symbol(LIBNAME + ":GND_Europe", (x_rail, y_gnd), 0, "#PWR02", "GND",
                gnd_anschl, gnd_form, wert_pos=(x_rail, y_gnd + 4.3))

    xr = kx[-1]                           # Abschluss 2R am LSB-Ende, rechts
    plan.symbol(LIBNAME + ":R", (xr, y_node + 7.62), 0, "R5", "2R", r_anschl, r_form,
                wert_pos=(xr - 2.4, y_node + 7.62), wert_justify="right")
    plan.wire((xr, y_node), (xr, y_node + 3.81))
    plan.symbol(LIBNAME + ":GND_Europe", (xr, y_node + 11.43), 0, "#PWR01", "GND",
                gnd_anschl, gnd_form, wert_pos=(xr, y_node + 15.73))

    plan.wire((kx[0], y_node), (x_out, y_node))
    plan.klemme((x_out, y_node))                              # offenes Ende U_a
    plan.label("U_{a}", (x_out - 1.27, y_node), justify="right")

    return plan, "r2r"

def interpolierender_daw():
    """Interpolierender DAW: Grob- und Feinbit-Zweige an einem Summierer."""
    plan = Plan("interpolierend")
    r_anschl, r_form = symbol_info("R")
    op_anschl, op_form = symbol_info("LM358")
    gnd_anschl, gnd_form = symbol_info("GND_Europe")

    plan.lib(bibliotheks_symbol("R"))
    plan.lib(ohne_pinnummern(bibliotheks_symbol("LM358")))
    plan.lib(bibliotheks_symbol("GND_Europe"))
    switche = {}
    for arm in ("links", "rechts"):
        text, name, anschl, form = umschalter_symbol(arm, "oben")
        switche[arm] = (anschl, form)
        plan.lib(text)

    xl = [25.4, 35.56, 48.26, 58.42]      # Luecke zwischen Grob- und Feinteil
    werte = ["R", "2R", "R", "2R"]        # Grob- und Feinbits gleich aufgebaut
    y_bus, y_res, y_sw = 20.32, 24.13, 33.02
    y_ref, y_gnd, y_step = 40.64, 45.72, 50.80
    x_op, y_op = 76.2, 22.86
    x_tap, y_rf, x_rf = 63.5, 12.7, 71.12
    x_rail1 = xl[1] - 2.54                # rechte Enden der Schienen
    x_rail2 = xl[3] - 2.54
    x_gnd_e = xl[3] + 6.35

    omp = anschlusspunkte((x_op, y_op), 0, "x", op_anschl[1])
    assert abs(omp["2"][1] - y_bus) < 1e-6, omp
    x_out = omp["1"][0] + 5.08
    x_label = x_out + 7.62

    plan.wire((xl[0], y_bus), (omp["2"][0], y_bus))         # Sammelschiene
    for i, x in enumerate(xl):
        bit = 3 - i                      # MSB links, LSB rechts
        stellung = "links" if bit in (3, 1) else "rechts"
        plan.symbol(LIBNAME + ":R", (x, y_res), 0, "R%d" % (i + 1), werte[i],
                    r_anschl, r_form, wert_pos=(x - 2.4, y_res),
                    wert_justify="right")
        plan.junction((x, y_bus))
        plan.wire((x, y_res + 3.81), (x, y_sw - 3.81))
        anschl, form = switche[stellung]
        plan.symbol("MTRS_Schaltbilder:" + umschalter_name(stellung, "oben"),
                    (x, y_sw), 0, "S%d" % (i + 1), "", {1: anschl[1]}, form)
        y_hoch = y_ref if bit in (3, 2) else y_step   # Grob- bzw. Feinreferenz
        plan.wire((x - 2.54, y_sw + 3.81), (x - 2.54, y_hoch))
        plan.wire((x + 2.54, y_sw + 3.81), (x + 2.54, y_gnd))
        plan.junction((x - 2.54, y_hoch), (x + 2.54, y_gnd))
        plan.text("b_{%d}" % bit, (x - 4.3, y_sw - 1.27), justify="right")
        if bit in (3, 0):                # hoechst- bzw. niederwertigstes Bit
            plan.text("MSB" if bit == 3 else "LSB", (x - 4.3, y_sw - 4.0),
                      justify="right", groesse=BEMERKUNG)

    plan.wire((19.05, y_ref), (x_rail1, y_ref))              # Grobreferenz
    plan.wire((19.05, y_gnd), (x_gnd_e, y_gnd))              # Masse
    plan.wire((19.05, y_step), (x_rail2, y_step))            # Feinreferenz
    plan.klemme((19.05, y_ref))
    plan.label("U_{Ref}", (19.05, y_ref), justify="right")
    plan.klemme((19.05, y_step))
    plan.label("U_{Ref}/4", (19.05, y_step), justify="right")
    plan.symbol(LIBNAME + ":GND_Europe", (x_gnd_e, y_gnd), 0, "#PWR01", "GND",
                gnd_anschl, gnd_form, wert_pos=(x_gnd_e, y_gnd + 4.3))

    plan.text("Grobteil", (xl[0] - 4.3, 55.88), justify="left")
    plan.text("Feinteil", (xl[2] - 4.3, 55.88), justify="left")

    plan.symbol(LIBNAME + ":LM358", (x_op, y_op), 0, "U1", "OPV", op_anschl,
                op_form, spiegeln="x", wert_pos=(x_op, y_op + 8.6))
    plan.wire((omp["3"][0], omp["3"][1]), (omp["3"][0], y_sw))  # (+) an Masse
    plan.symbol(LIBNAME + ":GND_Europe", (omp["3"][0], y_sw), 0, "#PWR02", "GND",
                gnd_anschl, gnd_form, wert_pos=(omp["3"][0], y_sw + 4.3))

    plan.junction((x_tap, y_bus))                            # Rueckkopplung
    plan.wire((x_tap, y_bus), (x_tap, y_rf), (x_rf - 3.81, y_rf))
    plan.symbol(LIBNAME + ":R", (x_rf, y_rf), 90, "R5", "R_{f} = R/2", r_anschl,
                r_form, wert_pos=(x_rf, y_rf - 2.6), wert_winkel=90)
    plan.wire((x_rf + 3.81, y_rf), (x_out, y_rf), (x_out, y_op))
    plan.junction((x_out, y_op))
    plan.wire((omp["1"][0], omp["1"][1]), (x_label, y_op))    # Ausgang
    plan.klemme((x_label, y_op))
    plan.label("U_{Soll}", (x_label + 1.27, y_op), justify="left")

    return plan, "interpolierend"

def pwm_stufe():
    """PWM-Leistungsstufe: MOSFET als Schalter, Last mit Freilaufdiode."""
    plan = Plan("pwm")
    r_anschl, r_form = symbol_info("R")
    m_anschl, m_form = symbol_info("Motor_DC", MOTOR_LIB)
    q_anschl, q_form = symbol_info("IRF540N")
    d_anschl, d_form = symbol_info("D")

    gnd_anschl, gnd_form = symbol_info("GND_Europe")

    plan.lib(bibliotheks_symbol("R"))
    plan.lib(ohne_pinamen(
        ohne_pinnummern(bibliotheks_symbol("Motor_DC", MOTOR_LIB, "Motor"))))
    plan.lib(ohne_pinnummern(bibliotheks_symbol("IRF540N")))
    plan.lib(bibliotheks_symbol("D"))

    plan.lib(bibliotheks_symbol("GND_Europe"))

    y_ub, y_drain, y_gate, y_gnd = 20.32, 35.56, 40.64, 50.80
    x_last, x_q, x_d = 58.42, 55.88, 71.12
    x_pwm, x_rg, x_rgs = 30.48, 36.83, 44.45

    q = anschlusspunkte((x_q, y_gate), 0, None, q_anschl[1])
    for nummer, soll in (("1", (50.80, y_gate)), ("2", (x_last, y_drain)),
                         ("3", (x_last, 45.72))):   # Gate, Drain, Source
        assert abs(q[nummer][0] - soll[0]) < 1e-6, q
        assert abs(q[nummer][1] - soll[1]) < 1e-6, q

    mp = anschlusspunkte((x_last, 25.40), 0, None, m_anschl[1])
    assert abs(mp["1"][1] - y_ub) < 1e-6, mp          # (+) an U_B
    assert abs(mp["2"][1] - 33.02) < 1e-6, mp         # (-) an den Drain

    plan.wire((x_rgs + 5.08, y_ub), (x_d, y_ub))              # Versorgung
    plan.klemme((x_rgs + 5.08, y_ub))                         # offenes Ende U_B
    plan.label("U_{B}", (x_rgs + 5.08, y_ub), justify="right")
    plan.junction((x_last, y_ub))

    plan.symbol("Motor:Motor_DC", (x_last, 25.40), 0, "M1", "Motor", m_anschl,
                m_form, wert_pos=(x_last - 4.6, 26.92), wert_justify="right")
    plan.wire((x_last, 33.02), (x_last, y_drain))             # Motor -> Drain

    dp = anschlusspunkte((x_d, 24.13), 270, None, d_anschl[1])
    assert abs(dp["1"][0] - x_d) < 1e-6 and abs(dp["1"][1] - y_ub) < 1e-6, dp
    assert abs(dp["2"][0] - x_d) < 1e-6 and abs(dp["2"][1] - 27.94) < 1e-6, dp
    plan.symbol(LIBNAME + ":D", (x_d, 24.13), 270, "D1", "D",
                d_anschl, d_form, wert_pos=(x_d + 2.8, 24.13), wert_winkel=90)
    plan.wire((x_d, 27.94), (x_d, y_drain))                   # Anode -> Drain
    plan.wire((x_last, y_drain), (x_d, y_drain))              # Drain-Knoten
    plan.junction((x_last, y_drain))

    plan.symbol(LIBNAME + ":IRF540N", (x_q, y_gate), 0, "Q1", "T",
                q_anschl, q_form, wert_pos=(61.0, 45.5),
                wert_justify="left")
    plan.wire((x_last, 45.72), (x_last, y_gnd))               # Source -> GND
    plan.symbol(LIBNAME + ":GND_Europe", (x_last, y_gnd), 0, "#PWR02", "GND",
                gnd_anschl, gnd_form, wert_pos=(x_last, y_gnd + 4.3))

    plan.wire((x_pwm, y_gate), (x_rg - 3.81, y_gate))         # Ansteuerung
    plan.symbol(LIBNAME + ":R", (x_rg, y_gate), 90, "R1", "R_{g}",
                r_anschl, r_form, wert_pos=(x_rg, y_gate - 2.6), wert_winkel=90)
    plan.wire((x_rg + 3.81, y_gate), (50.80, y_gate))
    plan.junction((x_rgs, y_gate))
    plan.wire((x_rgs, y_gate), (x_rgs, y_gate + 2.54))
    plan.symbol(LIBNAME + ":R", (x_rgs, 46.99), 0, "R2", "R_{gs}",
                r_anschl, r_form, wert_pos=(x_rgs - 2.4, 46.99),
                wert_justify="right")
    plan.symbol(LIBNAME + ":GND_Europe", (x_rgs, y_gnd), 0, "#PWR03", "GND",
                gnd_anschl, gnd_form, wert_pos=(x_rgs, y_gnd + 4.3))

    plan.klemme((x_pwm, y_gate))                              # offenes Ende PWM
    plan.label("PWM", (x_pwm, y_gate), justify="right")

    return plan, "pwm"

def exportiere(sch_datei, svg_name):
    ziel = os.path.join(BILDER, svg_name)
    subprocess.run([KICAD_CLI, "sch", "export", "svg", "--output", BILDER,
                    "--black-and-white", "--exclude-drawing-sheet",
                    "--no-background-color", sch_datei], check=True)
    erzeugt = os.path.join(BILDER, os.path.splitext(os.path.basename(sch_datei))[0] + ".svg")
    if os.path.exists(erzeugt) and erzeugt != ziel:
        os.replace(erzeugt, ziel)
    return ziel


if __name__ == "__main__":
    for bau in (gewichteter_daw, r2r_netzwerk, interpolierender_daw,
                pwm_stufe):
        plan, datei = bau()
        pfad = os.path.join(HIER, datei + ".kicad_sch")
        breite, hoehe = plan.schreiben(pfad)
        print("%-10s %6.2f x %6.2f mm  ->  %s" % (datei, breite, hoehe, pfad))
        print("           SVG:", exportiere(pfad, "daw-%s.svg" % datei))
