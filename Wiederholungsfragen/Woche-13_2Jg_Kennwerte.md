---
woche: 13
datum: 2026-12-07
jahrgang: 2
thema: Elektrische Kennwerte periodischer Signale
skript: Messtechnik/01.04_Kennwerte.qmd
---

## Frage 1 — Reproduktion

Eine periodische Spannung *u*(*t*) wird über drei Kennwerte beschrieben: arithmetischer Mittelwert *ū*, Gleichrichtwert und Effektivwert *U*. Erklären Sie in je einem Satz, was jeder dieser Kennwerte angibt.

**Antwort:**
- *ū*: Mittelwert über eine volle Periode *T* — beschreibt den Gleichanteil (Offset), null bei symmetrischen Signalen.
- Gleichrichtwert: Mittelwert des Betrags — Grundlage analoger Gleichrichter-Messwerke.
- *U*: Effektivwert (RMS) — jene Gleichspannung, die an einem ohmschen Widerstand dieselbe Leistung umsetzt, *P* = *U*<sup>2</sup>/*R*.

**Bezug:** `Messtechnik/01.04_Kennwerte.qmd` · @sec-mt-kennwerte

## Frage 2 — Verständnis

Ein analoges Messwerk bildet intern nur den Gleichrichtwert. Warum zeigt es bei einer Sinusspannung trotzdem den Effektivwert an, und wann ist diese Anzeige falsch?

**Antwort:** Das Messwerk skaliert den Gleichrichtwert mit dem Formfaktor *k*<sub>f</sub> = (*û*/√2)/(2*û*/π) ≈ 1,11 hoch; bei Sinus ist das genau das Verhältnis von Effektivwert zu Gleichrichtwert. Falsch wird die Anzeige bei jedem nicht sinusförmigen Verlauf, weil dort ein anderer Formfaktor gilt (Dreieck ≈ 1,15, Rechteck 1,00).

**Bezug:** `Messtechnik/01.04_Kennwerte.qmd` · @eq-formfaktor

## Frage 3 — Verständnis (Fehlvorstellung)

Ein Digitalmultimeter im DC-Bereich zeigt an einer Sinusspannung 0 V an, im AC-Bereich 230 V. Ein Kollege schließt aus den 0 V, dass „keine Spannung anliegt". Nehmen Sie Stellung.

**Antwort:** Der DC-Bereich zeigt den arithmetischen Mittelwert; bei einer reinen Sinusschwingung ohne Offset ist *ū* = 0 — die Spannung ist aber vorhanden und pendelt um 0. Ihre Größe liefert der AC-Bereich als Effektivwert (bei nicht sinusförmigen Signalen korrekt nur mit True-RMS-Gerät) oder das Oszilloskop über *û* und *u*<sub>ss</sub>.

**Bezug:** `Messtechnik/01.04_Kennwerte.qmd` · @eq-mittelwert-int

## Frage 4 — Rechnung

Die Netzspannung ist sinusförmig mit dem Scheitelwert *û* = 325 V. Berechnen Sie Effektivwert und Gleichrichtwert.

**Antwort:** *U* = *û*/√2 = 325 V/1,414 ≈ 230 V und Gleichrichtwert = 2*û*/π = 2 · 325 V/3,142 ≈ 207 V. Der Effektivwert ist der Wert, den das Multimeter im AC-Bereich anzeigt.

**Bezug:** `Messtechnik/01.04_Kennwerte.qmd` · @eq-scheitel-rms

## Frage 5 — Transfer

Ein Vielfachmessgerät ist auf Sinus kalibriert (*k*<sub>f</sub> = 1,11) und wird an ein Dreiecksignal mit *û* = 10,0 V angeschlossen. Welchen Wert zeigt es an, wie groß ist der Effektivwert tatsächlich, und wie groß ist die Messabweichung?

**Antwort:** Anzeige = 1,11 · (*û*/2) = 1,11 · 5,0 V ≈ 5,6 V, tatsächlich *U* = *û*/√3 = 10,0 V/1,732 ≈ 5,8 V. Das Gerät zeigt daher rund 4 % zu wenig (Messabweichung ≈ −3,9 %) — die Anzeige hängt von der Kurvenform ab, nicht nur von der Amplitude.

**Bezug:** `Messtechnik/01.04_Kennwerte.qmd` · @eq-formfaktor
