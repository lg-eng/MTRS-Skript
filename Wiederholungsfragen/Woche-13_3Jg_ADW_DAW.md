---
woche: 13
datum: 2026-12-07
jahrgang: 3
thema: ADW–DAW — Grundlagen und Kenngrößen
skript: Messtechnik/01.06_ADW_DAW.qmd
---

## Frage 1 — Reproduktion

Nennen Sie die vier Teilschritte der Wandlung zwischen analogem Signal und digitalem Code in der richtigen Reihenfolge und sagen Sie zu jedem Schritt in einer Zeile, was passiert.

**Antwort:**
- Abtastung: Der Momentanwert wird zu festen Zeitpunkten im Abstand *T*<sub>a</sub> erfasst.
- Quantisierung: Der Abtastwert wird auf 2<sup>*n*</sup> Stufen gerundet.
- Codierung: Jede Stufe bekommt einen Binärcode.
- Halten: Der DAW hält den Stufenwert bis zum nächsten Abtastwert (Treppenform); erst ein Rekonstruktions-Tiefpass glättet das Signal.

**Bezug:** `Messtechnik/01.06_ADW_DAW.qmd` · @sec-mt-adwdaw

## Frage 2 — Verständnis

Ein Messsignal enthält Frequenzanteile bis *f*<sub>g</sub> = 4,5 kHz. Wie hoch muss die Abtastfrequenz mindestens sein, und was passiert, wenn sie darunter liegt?

**Antwort:** Nach dem Abtasttheorem gilt *f*<sub>a</sub> &gt; 2 *f*<sub>g</sub>, hier also mehr als 9 kHz — in der Praxis mit Reserve und vorgeschaltetem Anti-Aliasing-Filter. Liegt *f*<sub>a</sub> darunter, entsteht Aliasing: tiefe Spiegelfrequenzen täuschen Signalanteile vor, die im Original nicht vorhanden sind, und lassen sich nachträglich nicht zuverlässig entfernen.

**Bezug:** `Messtechnik/01.06_ADW_DAW.qmd` · @eq-abtasttheorem

## Frage 3 — Verständnis (Fehlvorstellung)

Ein Kollege will einen größeren Messbereich dadurch erschlagen, dass er statt eines 10-Bit- einen 16-Bit-Wandler einsetzt. Nehmen Sie Stellung.

**Antwort:** Das funktioniert nicht: *n* Bit teilen den von Beschaltung und Referenz vorgegebenen Messbereich *U*<sub>ms</sub> in 2<sup>*n*</sup> Stufen, Δ*U* = *U*<sub>ms</sub>/2<sup>*n*</sup>. Mehr Bits verkleinern nur die Stufe, den Messbereich ändern sie nicht. Außerdem ist Auflösung nicht Genauigkeit — Offset-, Verstärkungs- und Linearitätsfehler bleiben und bestimmen die Messunsicherheit.

**Bezug:** `Messtechnik/01.06_ADW_DAW.qmd` · @eq-lsb

## Frage 4 — Rechnung

Ein 10-Bit-ADW arbeitet im Messbereich 0 V bis 10 V. Berechnen Sie die Quantisierungsstufe Δ*U*, den maximalen Quantisierungsfehler Δ*Q* und dessen Standardunsicherheit nach GUM.

**Antwort:** Δ*U* = *U*<sub>ms</sub>/2<sup>*n*</sup> = 10 V/1024 ≈ 9,8 mV und Δ*Q* = ±Δ*U*/2 ≈ ±4,9 mV. Nach GUM Typ B mit Rechteckverteilung im Intervall ±Δ*U*/2 beträgt die Standardunsicherheit *u* = Δ*U*/√12 ≈ 2,8 mV.

**Bezug:** `Messtechnik/01.06_ADW_DAW.qmd` · @eq-quantisierungsfehler

## Frage 5 — Transfer

Ein 4-Bit-SAR-Wandler hat *U*<sub>Ref</sub> = 10 V, am Eingang liegen 7,3 V. Welchen Code liefern die vier Bitentscheidungen, und wie groß ist die Abweichung zum Eingangswert?

**Antwort:** 1000 (5,000 V) bleibt, 1100 (7,500 V) ist zu hoch → 0, 1010 (6,250 V) bleibt, 1011 (6,875 V) bleibt — Code 1011, also 6,875 V. Die Abweichung beträgt ≈ 0,4 V und liegt damit unter einer Stufe von 0,625 V; der SAR-Wandler rundet ab und bleibt bis zu 1 LSB unter dem Eingangswert.

**Bezug:** `Messtechnik/01.06_ADW_DAW.qmd` · @fig-sar
