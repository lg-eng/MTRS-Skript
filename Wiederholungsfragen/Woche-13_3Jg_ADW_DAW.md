---
woche: 13
datum: 2026-12-07
jahrgang: 3
thema: ADW–DAW — Grundlagen und Kenngrößen
skript: Messtechnik/01.06_ADW_DAW.qmd
---

## Frage 1 — Reproduktion

Nennen Sie die vier Teilschritte der Wandlung zwischen analogem Signal und digitalem Code in der richtigen Reihenfolge und sagen Sie zu jedem Schritt in einer Zeile, was passiert.

**Antwort:** Abtastung: Der Momentanwert wird zu festen Zeitpunkten im Abstand T_a erfasst. Quantisierung: Der Abtastwert wird auf 2^n Stufen gerundet. Codierung: Jede Stufe bekommt einen Binärcode. Halten: Der DAW hält den Stufenwert bis zum nächsten Abtastwert (Treppenform), erst ein Rekonstruktions-Tiefpass glättet.

**Bezug:** `Messtechnik/01.06_ADW_DAW.qmd` · @sec-mt-adwdaw

## Frage 2 — Verständnis

Ein Messsignal enthält Frequenzanteile bis f_g = 4,5 kHz. Wie hoch muss die Abtastfrequenz mindestens sein, und was passiert, wenn sie darunter liegt?

**Antwort:** Nach dem Abtasttheorem f_a > 2 f_g, also mehr als 9 kHz — in der Praxis mit Reserve und vorgeschaltetem Anti-Aliasing-Filter. Liegt f_a darunter, entsteht Aliasing: tiefe Spiegelfrequenzen täuschen Signalanteile vor, die im Original nicht vorhanden sind, und lassen sich nachträglich nicht zuverlässig entfernen.

**Bezug:** `Messtechnik/01.06_ADW_DAW.qmd` · @eq-abtasttheorem

## Frage 3 — Verständnis (Fehlvorstellung)

Ein Kollege will einen größeren Messbereich dadurch erschlagen, dass er statt eines 10-Bit- einen 16-Bit-Wandler einsetzt. Nehmen Sie Stellung.

**Antwort:** Das funktioniert nicht: n Bit teilen den von Beschaltung und Referenz vorgegebenen Messbereich U_ms in 2^n Stufen, ΔU = U_ms/2^n. Mehr Bits verkleinern nur die Stufe, den Messbereich ändern sie nicht. Überdies ist Auflösung nicht Genauigkeit — Offset-, Verstärkungs- und Linearitätsfehler bleiben und bestimmen die Messunsicherheit.

**Bezug:** `Messtechnik/01.06_ADW_DAW.qmd` · @eq-lsb

## Frage 4 — Rechnung

Ein 10-Bit-ADW arbeitet im Messbereich 0 V bis 10 V. Berechnen Sie die Quantisierungsstufe ΔU, den maximalen Quantisierungsfehler ΔQ und dessen Standardunsicherheit nach GUM.

**Antwort:** ΔU = U_ms/2^n = 10 V / 1024 ≈ 9,8 mV; ΔQ = ±ΔU/2 ≈ ±4,9 mV. Nach GUM Typ B mit Rechteckverteilung im Intervall ±ΔU/2: u = ΔU/√12 ≈ 2,8 mV.

**Bezug:** `Messtechnik/01.06_ADW_DAW.qmd` · @eq-quantisierungsfehler

## Frage 5 — Transfer

Ein 4-Bit-SAR-Wandler hat U_Ref = 10 V, am Eingang liegen 7,3 V. Welchen Code liefern die vier Bitentscheidungen, und wie groß ist die Abweichung zum Eingangswert?

**Antwort:** 1000 (5,000 V) bleibt, 1100 (7,500 V) ist zu hoch → 0, 1010 (6,250 V) bleibt, 1011 (6,875 V) bleibt → Code 1011, das sind 6,875 V. Abweichung ≈ 0,4 V, also weniger als eine Stufe (0,625 V); der SAR-Wandler rundet ab und liegt damit bis zu 1 LSB unter dem Eingangswert.

**Bezug:** `Messtechnik/01.06_ADW_DAW.qmd` · @fig-sar
