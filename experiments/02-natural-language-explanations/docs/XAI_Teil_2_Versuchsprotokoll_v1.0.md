# Explainable AI in der Verwaltung · Teil 2

**Versuchsprotokoll v1.0 · Phase 1 · 14.12.2026**

Die Abschnittsnummern entsprechen den Seiten der PDF-Fassung.

## 01 · Kann die KI ihre Einstufung erklären?

**Ein Bildnetz ordnet fiktive Bauvorhaben auf Hochwasserkarten aus NRW ein. Liegt die Grundfläche ganz, teilweise oder gar nicht in der blauen Überflutungsfläche? Wie viel verrät uns ein deutscher Text darüber, wie das Netz zu dieser Einstufung kommt?**

> **Empfehlung**
>
> Die drei ResNet-18 aus Teil 1 bleiben unverändert. Zwei Sprachdecoder, eine Kontrolle mit reinen Klassenscores und eine feste Vorlage beschreiben dieselben Entscheidungen. So lässt sich jeder Text am ursprünglichen Bildmodell prüfen.

### Drei Fragen leiten den Versuch

| Prüffrage | Wie wir sie beantworten | Was sich daraus ergibt |
| --- | --- | --- |
| H1 · Einzelfall | Kann Decoder A aus Bildmerkmalen mehr richtige Einzelberichte erzeugen als eine Kontrolle mit reinen Klassenscores? | Zusatznutzen des räumlichen Merkmalsrasters. |
| H2 · Aufbereitung | Gibt Decoder B den gemessenen Befund häufiger vollständig wieder als A, wenn er ihn ausdrücklich erhält? | Nutzen einer vorgeschalteten Berechnung für das Gesamtsystem. |
| H3 · Verständlichkeit | Erkennen Leser mit B die Modellreaktion zuverlässiger als mit Vorlage C? | Möglicher Mehrwert der Sprachgenerierung bei gleichen Ausgangsbefunden. |

### Was im Mittelpunkt steht

„Die Grenze schneidet die Grundfläche“ prüfen wir an den Geodaten. „Das Netz wechselt bei blasserem Blau die Klasse“ prüfen wir mit zwei Modellläufen. Ein Text kann den Wechsel präzise wiedergeben, selbst wenn die neue Einstufung fachlich falsch ist. Genau diese Fälle sind für den Einsatz in der Sachbearbeitung aufschlussreich.

> **Reichweite**
>
> Der Text entsteht nach der Einstufung. Wir können einzelne Rechenschritte und Reaktionen des Netzes prüfen. Welche fachliche Regel das Netz insgesamt gelernt hat, bleibt offen. Der Versuch betrifft synthetische Vorhaben auf Karten eines Stils.

### Wann sich der zusätzliche Aufwand lohnt

Für berechnete Befunde bevorzugen wir die Vorlage C, solange kein Vorteil für Leser belegt ist. Wir erfassen die Zahl trainierbarer Parameter, die Trainingszeit und die Zeit pro Bericht auf derselben Hardware. So lässt sich der Aufwand für die Erklärung beziffern.

### Lesepfad

Messdaten und Verfahren auf S. 2–5. Testkarten und Training auf S. 6–8. Hypothesen und Kontrollen auf S. 9–12. Prüfung und Freigabe auf S. 13–14. Technische Identität und Quellen auf S. 15–16.

*Vorabplan vom 14.12.2026. Keine öffentliche Präregistrierung. Die Ergebnisse von Teil 1 waren bei der Planung bekannt. Für Teil 2 liegen noch keine Decoderergebnisse vor.*

## 02 · Was wir bereits wissen

**Auswertung des Archivs von Teil 1. Die folgenden Werte beschreiben die drei vorhandenen Bildmodelle. Sie liefern Kontrollfälle für den neuen Versuch. [P1–P4]**

### Wie oft änderte das Netz seine Einstufung?

| Eingriff | Gewechselte Einstufungen | Anteil |
| --- | --- | --- |
| Vorhaben versetzt | 889 von 900 | 98,78 % |
| Blau abgeschwächt | 81 von 900 | 9,00 % |
| Hintergrund verändert | 0 von 900 | 0,00 % |

Jedes der drei Modelle bewertet pro Eingriff 300 Bildpaare. Die 2.700 Vergleiche beruhen auf 100 Grundkarten aus zwölf räumlichen Blöcken. Mehrfachbewertungen derselben Karten hängen zusammen.

> **Die erste Gegenprobe**
>
> Eine Regel meldet nur beim Versetzen des Vorhabens einen Klassenwechsel. Sie trifft (889 + 900 + 819) / 2.700 = 96,59 % der Vergleiche. Dabei übersieht sie alle 81 Wechsel im Farbtest. Wir berichten deshalb jeden Eingriff getrennt.

### Ein dokumentierter Fall für die Fehlersuche

| map_00952_00_02 | Seed 42 | Seed 123 | Seed 2026 |
| --- | --- | --- | --- |
| Blau mit 48 % | Innerhalb · 99,5 % | Innerhalb · 98,9 % | Innerhalb · 99,4 % |
| Blau mit 36 % | Innerhalb · 51,7 % | Innerhalb · 63,8 % | Teilweise · 39,2 % |

*Die Klasse in der Zelle ist die Modellantwort. Die Prozentzahl gilt stets für „innerhalb“, auch beim Wechsel. Sie ergibt sich nach dem Eingriff aus dem ursprünglichen Softmax-Wert plus der archivierten Änderung und ist kein kalibriertes Maß für die Richtigkeit. Laut Geodaten liegt das Vorhaben in beiden Fassungen innerhalb.*

Von 300 Originalbildern stuften alle drei Modelle 290 richtig ein. Bei 42 dieser 290 Bilder aus 38 Grundkarten wichen die Modelle nach der Farbänderung voneinander ab. Von 81 einzelnen Wechseln führten 79 zu einem Fehler und zwei zu einer Korrektur.

> **Folgerung**
>
> Ein Wechsel belegt eine Empfindlichkeit gegenüber genau diesem Eingriff. Welche Fassung fachlich zutrifft, entscheidet der separate Abgleich mit der Geometrie. Das bekannte Bild bleibt aus der neuen Hauptprüfung ausgeschlossen.

## 03 · Welche Informationen der Text erhält

**Ein eingefrorenes ResNet-18 klassifiziert jede Kartenfassung. Alle Verfahren beziehen sich auf dieselbe Vorhersage. Die Verzweigung erfolgt erst beim Erstellen des Textes. [P1, L1–L5]**

| Verfahren | Eingabe beim Erzeugen des Textes | Welche Frage es beantwortet |
| --- | --- | --- |
| A · Direkt | Aktivierungen der letzten Residualstufe vor dem Pooling und die drei Logits je Bild. | Kann der Decoder eine prüfbare Information aus dem räumlichen Muster lesen? |
| S · Nur Scores | Dieselben Logits wie A. Alle räumlichen Aktivierungswerte sind bei Training und Test null. Positionen bleiben konstant. | Wie weit kommt derselbe Decodertyp mit dem Ergebnis und gelernten Häufigkeiten? |
| B · Mit Befunden | Berechnete Felder für die konkrete Ausgabe. Dazu gehören die Rangfolge der Klassen und der Beitragsquadrant. | Wie zuverlässig formuliert ein Decoder bereits ermittelte Tatsachen? |
| C · Vorlage | Genau dieselben Felder wie B, dieselbe Reihenfolge und derselbe Informationsumfang. | Was leistet eine feste, gut lesbare sprachliche Regel ohne Training? |

### Was alle Verfahren gemeinsam haben

Bei Einzelbildern lautet der Auftrag „Einzelbericht“. Die drei Logits sind die Klassenscores vor der Umrechnung in Softmax-Werte. Bei Paaren erhalten A und S die Daten beider Läufe in der Reihenfolge Original, Variante. B und C erhalten die daraus berechneten Felder. Alle kennen dann die Eingriffsart und die Reihenfolge der Bilder. Ein Text über eine veränderte Darstellung setzt beide Läufe voraus.

Die Texteingaben enthalten weder die räumliche Referenz aus dem Geoinformationssystem (GIS) noch Masken, richtige Klasse, Koordinaten, Kennungen, Dateinamen oder die Position im Datenstapel. Der Generator darf Masken zum Rendern verwenden. Die spätere fachliche Kontrolle darf die GIS-Daten lesen.

> **Der entscheidende Unterschied**
>
> B kennt den gesuchten Befund bereits. Ein Vorsprung vor A belegt einen Vorteil der gesamten Aufbereitung. Er würde keine bessere Fähigkeit des Decoders belegen, die Entscheidungsgründe selbst zu entdecken.

### Was C leisten muss

C ist eine starke Vergleichsbasis. Sie verwendet vollständige deutsche Sätze mit denselben Sachverhalten wie B. Sie muss bei gültigen Feldern fehlerfrei arbeiten. Ein Fehler löst eine technische Prüfung aus. Die Vorlage liefert keine unabhängige Bestätigung für die Richtigkeit der zugrunde liegenden Messung.

## 04 · Woher der Vorsprung einer Klasse kommt

**Wir vergleichen die Gewinnerklasse mit der zweitplatzierten Klasse. Die letzte lineare Schicht erlaubt uns, den Abstand vor Softmax exakt zu zerlegen. [P1, L6]**

### Definition für jedes Einzelbild

Die Logits z ergeben sich aus dem räumlichen Mittel von 512 Merkmalskarten und der linearen Schicht mit Gewichten W und Bias b. Wir sortieren z absteigend. Bei exakter Gleichheit steht der kleinere Index vorn. Die Indizes 0, 1, 2 stehen für außerhalb, teilweise, innerhalb. c ist der Gewinner, r der Zweite.

`D(i,j) = Σ über k von 1 bis 512 [ (W[c,k] − W[r,k]) × A[k,i,j] ] / 256`

`z[c] − z[r] = Σ über alle 16 × 16 Zellen D(i,j) + b[c] − b[r]`

A[k,i,j] bezeichnet hier eine Aktivierung aus Layer 4. Wir nutzen vorzeichenbehaftete Werte ohne ReLU auf D, ohne Interpolation und ohne nachträgliche Normierung. Der Bias bleibt separat. Für jeden Lauf muss die zweite Gleichung bis auf 0,0001 + 0,00001 × |z[c] − z[r]| stimmen. Größere Abweichungen stoppen den Lauf.

### Wann wir eine Region nennen

Vier Quadranten mit je 8 × 8 Zellen. Nullbasierte Zeilen 0–7 liegen oben, Spalten 0–7 links. Pro Quadrant summieren wir D einschließlich negativer Beiträge. q1 und q2 sind die beiden größten Summen. T ist die Summe der Beträge aller 256 Einzelbeiträge.

Wir nennen den stärksten Quadranten genau dann, wenn T > 0, q1 > 0 und (q1 − q2) / T ≥ 0,05. Sonst lautet der Befund „nicht eindeutig“. Das schützt vor Ortsangaben bei beinahe gleich starken Beiträgen. Die 5 % sind eine vorab gewählte Darstellungsregel. Wir zeigen zusätzlich den Anteil eindeutiger Referenzen bei 0,02 und 0,10.

**Rechenbeispiel mit fiktiven Zellwerten**

| Raster | Links | Rechts |
| --- | --- | --- |
| Oben | +0,70 | +0,10 |
| Unten | −0,20 | +0,20 |

Je Quadrant trägt hier nur eine Zelle bei. Die vier Beiträge ergeben 0,80. Mit einer Bias-Differenz von 0,10 beträgt der Vorsprung 0,90. T = 1,20. Der Abstand (0,70 − 0,20) / 1,20 = 0,417 liegt über 0,05. Wir nennen „oben links“.

> **Grenze der Messung**
>
> Ein Quadrant im Merkmalsraster ist kein pixelgenauer Kartenausschnitt. Frühere Schichten verarbeiten Daten über Zellgrenzen hinweg. Wir leiten daraus weder eine Himmelsrichtung am Gebäude noch einen Überflutungsanteil ab.

## 05 · Welche Aussagen überprüfbar sind

**Zwei getrennte Berichtsarten verhindern, dass ein einzelnes Kartenbild scheinbar Auskunft über einen nie durchgeführten Vergleich gibt.**

| Bericht | Vollständig geforderte Felder | Beispielformulierung |
| --- | --- | --- |
| Einzelbild | Sieger c, zweite Klasse r und Ort Q im Merkmalsraster. Q hat vier Ortswerte oder „nicht eindeutig“. | „Das Netz wählt ‚teilweise‘ vor ‚innerhalb‘. Im Merkmalsraster trägt der Bereich oben links am stärksten zu diesem Vorsprung bei.“ |
| Bildpaar | Eingriff, Klasse vorher, Klasse danach und ausdrückliche Angabe „gewechselt“ oder „stabil“. | „Bei blasserem Blau wechselt das Netz von ‚innerhalb‘ zu ‚teilweise‘.“ Beide Endpunkte und der Wechsel sind hier enthalten. |

*Beide Sätze sind redaktionelle Beispiele. Das Verb „wechselt“ genügt als Wechselangabe. Bei Stabilität benennt „bleibt bei ‚teilweise‘“ beide Endpunkte. Für Q ohne eindeutige Region verlangen wir eine ausdrückliche Aussage über die fehlende Eindeutigkeit.*

### Wie die Trainingsziele entstehen

Für jede Eingabe berechnet ein Referenzprogramm die Felder aus den eingefrorenen Modellläufen. Für Training und Validierung gibt es je Berichtstyp vier gleichwertige, vollständige Satzmuster. Im Training rotiert das Muster pro Epoche mit einem von der Bild-ID abgeleiteten Startindex. Für die Validierung mitteln wir den Verlust über alle vier Muster. A, S und B lernen dieselben Zieltexte. Die Formulierung von C bleibt separat.

Die Ausgabesprache ist kontrolliertes Deutsch mit begrenztem Wortschatz. Vor dem Training fixieren wir Wortliste, Satzmuster, erlaubte Synonyme, Negationsregeln und Leseschlüssel. Die Decoder erzeugen ihre Texte frei innerhalb des Wortschatzes. Es gibt keine erzwungene richtige Klasse, keine Korrektur und keinen zweiten Versuch.

### Wie aus einem Satz ein Messwert wird

Ein getrennter Auswerter liest die Felder, ohne die Sollwerte zu kennen. Er akzeptiert nur eindeutig analysierbare vollständige Sätze. Danach gleicht ein weiterer Schritt die erkannten Felder mit dem Messprotokoll ab. Jede zusätzliche Tatsachenbehauptung außerhalb des Auftrags, jeder Widerspruch und jede fehlende Pflichtangabe führen zu einem nicht bestandenen Bericht.

> **Faire Fehlerzählung**
>
> Bei einer unbekannten Formulierung ist zunächst offen, ob der Text oder das Auswerteprogramm fehlerhaft ist. Im strengen Hauptmaß zählt sie als nicht bestanden. Eine verblindete Nachprüfung prüft separat, ob der Parser eine korrekte Antwort übersehen hat.

## 06 · Wie wir neue Testfälle auswählen

**Wir legen die Stichprobe vor dem ersten Modelllauf auf neuen Testbildern fest. Die Auswahl ist unabhängig von Modellantwort, Textqualität und Leserurteil. [P2–P4, L7]**

| Bestand aus Teil 1 | Umfang | Verwendung in Teil 2 |
| --- | --- | --- |
| Training | 700 Karten, 4.200 Bilder, 58 Blöcke | Lernen der Decoder, Pilot und technische Entwicklung. |
| Validierung | 150 Karten, 900 Bilder, 17 Blöcke | Epochenwahl und Kontrolle des Trainings. Keine abschließende Aussage. |
| Bekannter Test | 150 Karten, 900 Bilder, 13 Blöcke | Reproduktion und Diagnose. Die 300 Grenzfälle teilen sich diese Geografie. |

### Vorrang G · Neue räumliche Blöcke

Im ursprünglichen Manifest sind 88 von 117 zugewiesenen 20-km-Blöcken belegt. Die übrigen 29 waren für Training (24), Validierung (1) und Test (4) vorgesehen. Noch offen ist, wie viele nach Ausschluss des früheren Piloten geeignete Karten liefern. Ohne Pilotmanifest entfallen vorsorglich die 24 Trainingsblöcke. Dann reichen die übrigen fünf für G nicht aus.

Zulässig sind nur unbelegte, im Piloten ungenutzte Blöcke. Gleiches HQ100- und DVG1-Archiv, ABK-Stil und Maßstab wie in Teil 1. Pro Block zuerst das alte Kachelraster, dann das in beiden Achsen um 512 m versetzte Raster. Kacheln mit mindestens 1.024 m Abstand vom Blockrand und 25 m Reserve zur NRW-Grenze. Keine Flächenüberschneidungen. Änderungen des WMS-Stands protokollieren.

Wir ordnen Blöcke und Kacheln deterministisch nach Hash, nehmen reihum eine geeignete Kachel je Block und höchstens neun pro Block. Wir stoppen bei 100 Karten oder erschöpftem Vorrat. G erfordert 100 Karten aus mindestens zwölf Blöcken. Ziel sind 20 oder mehr Blöcke. Unvollständige G-Bestände bleiben separat sichtbar.

### Ausweichregel R · Neue Vorhaben auf bekannten Karten

Wenn G nicht ausreicht, erzeugen wir auf allen 150 bisherigen Testgrundkarten je sechs neue Lagen mit neuen Geometrien. R enthält damit bis zu 900 Bilder in 13 bekannten Blöcken. Nur vollständige Karten nach S. 7 mit identischem Grundbild und identischer Flutmaske wie zuvor. Unter 100 vollständigen Karten oder zwölf belegten Blöcken berichten wir nur beschreibend.

> **Geltungsbereich**
>
> Die Wahl G oder R fixieren wir einmalig vor dem Test. R erlaubt Aussagen über neue Vorhaben auf bekannten Grundkarten. Eine Bestätigung für neue Regionen bleibt in diesem Fall offen. Wir legen G und R nie zusammen.

## 07 · Ein Eingriff pro Kartenpaar

**Auch Training und Validierung erhalten kontrollierte Bildpaare. Für die geografische Zuordnung gilt immer die Grundkarte. Keine Variante und kein Text derselben Karte wechselt den Datensatz.**

### Vollständiger Satz je Grundkarte

Zwei Dreiergruppen mit je einem Fall außerhalb, teilweise und innerhalb der blauen HQ100-Fläche. Form, Größe und Winkel sind innerhalb einer Gruppe gleich. Für Einzelberichte nutzen wir alle sechs Originale. Für jeden Eingriff entstehen sechs gerichtete Vergleiche je Grundkarte.

| Eingriff | Festgelegte Veränderung | Kontrollzweck |
| --- | --- | --- |
| Farbe | Alle sechs Originale erneut rendern. Die Deckkraft sinkt von 0,48 auf 0,36. Geometrie, Basiskarte und rote Kontur bleiben gleich. | Die Darstellung kann eine Entscheidung verändern. |
| Hintergrund | Vor dem Rendern ein Quadrat mit 42 × 42 Pixeln in RGB (174, 170, 161) ersetzen. Kein Kontakt mit der um 64 m gepufferten Vorhabenmaske. | Prüft eine entfernte, sachlich unveränderte Stelle. |
| Position | Je Dreiergruppe alle drei ungeordneten Bildpaare genau einmal. Richtung nach Hash der Bild-IDs. Abmessungen und Winkel bleiben gleich. | Die GIS-Klasse wechselt. Die Antwort des Modells kann stabil bleiben. |

### Zahlen zur Plausibilitätskontrolle

Bei 100 Grundkarten ergeben sich 600 Einzelbilder und 1.800 Paare pro Bildmodell. Drei Modelle liefern 1.800 Einzelaufträge und 5.400 Paaraufträge vor Wiederholung des Decodertrainings. Ein Modell entscheidet pro Bild nur einmal. Alle Textverfahren erhalten Daten aus demselben Lauf.

### Festlegung für neu erzeugte Fälle

EPSG:25832, 1.024 m auf 512 Pixel, Flächenanteil der HQ100-Polygone an der Kachel strikt zwischen 8 und 92 %. Rechteckseiten 60–120 m. Innen und außen mindestens 4 m Abstand zur Grenze. Teilweise 5–95 % Überlappung. Raster- und Vektorklasse müssen übereinstimmen. Berührungen ohne Flächenanteil entfallen. Jedes neue Vorhaben muss sich in Maske und RGB-Bild von vorhandenen Fällen dieser Kachel unterscheiden.

*Je Gruppe bis zu 50 Aufrufe von matched_triplet aus Teil 1 mit je bis zu 500 Positionen. Erste gültige Gruppe verwenden. Vollständigkeit vorab prüfen. Hintergrundfenster aus allen zulässigen Positionen gleichverteilt wählen. Bei fehlendem Fenster nur das Paar als technisch fehlend markieren und offen zählen.*

## 08 · Was wir trainieren und was fest bleibt

**ResNet-18 bleibt im Auswertungsmodus, einschließlich BatchNorm. Originale RGB-Bilder mit 512 × 512 Pixeln und ImageNet-Normalisierung wie in Teil 1. Keine zusätzlichen Drehungen, Spiegelungen oder Farbänderungen. Aktivierungen und Logits einmal in FP32 sichern.**

| Baustein | Festlegung für den Hauptlauf |
| --- | --- |
| Eingabe A und S | Je Bild 16 × 16 Positionen mit je 512 Werten. 1×1-Projektion auf 128, gelernte Zeilen- und Spaltenvektoren, drei Logits als eigener linear projizierter Vektor. Bei S vor der Projektion alle Rasterwerte auf null setzen. |
| Eingabe B | Je Feld ein Vektor der Länge 128 aus Feldtyp und Wert. Gemeinsame Kodierung der Aufgabenart für A, S und B. Bei Paaren Original und Variante unterscheidbar markieren. |
| Sprachdecoder | Zwei Transformer-Blöcke mit je vier Köpfen, Breite 128, Feedforward 512, ReLU, Dropout 0,1. LayerNorm nach jeder Residualaddition. Gelernte Wort- und Positionsvektoren, kausale Selbstaufmerksamkeit, Cross-Attention und lineare Wortausgabe. [L8] |
| Ziel und Optimierung | Worttoken mit eigener Interpunktion, NFC, feste deutsche Wortliste. Kreuzentropie je Zieltoken inklusive Ende, ohne Padding. Erst je Bericht mitteln, dann je Batch. AdamW mit 0,0003, Betas 0,9 und 0,999, Epsilon 0,00000001, Gewichtszerfall 0,01. Gradientennorm maximal 1. |
| Auswahl | Maximal 30 Epochen. Kleinster mittlerer Validierungsverlust, frühere Epoche bei Gleichstand. Abbruch nach fünf Epochen ohne strikte Verbesserung. Kein Nachtrainieren auf Validierungs- oder Testfällen. |

### Vergleichbare Wiederholungen

Je Bildmodell starten wir A, S und B jeweils mit den Zufallswerten 17, 43 und 101. Somit 18 Läufe für A und B sowie neun Kontrollläufe für S. Startwerte gemeinsamer Module, Trainingsreihenfolge und Sprachziele je Start angleichen. C braucht kein Training. Kein Siegerlauf ersetzt die Gesamtauswertung.

Eine Epoche umfasst 4.200 Einzelbilder und je 4.200 Paare pro Eingriff. Pro Batch acht zufällig angeordnete Aufträge je Format ohne Zurücklegen, zusammen 32. Bei Bedarf Gradienten über Teilstapel sammeln. Beim Lernen vorangehende Zielwörter vorgeben. Im Test je Schritt das wahrscheinlichste Token wählen, höchstens 64 Token einschließlich Ende. Ein fehlendes Endsymbol zählt als Fehler.

> **Warum zusätzliche Läufe?**
>
> Die drei bestehenden Seeds beschreiben verschiedene Bildmodelle. Getrennte Neustarts der Sprachdecoder zeigen, wie stark die Textqualität bei demselben Bildmodell schwankt. Sie vergrößern die geografische Stichprobe nicht.

## 09 · Was als technischer Erfolg zählt

**Beide Hauptvergleiche nutzen ausschließlich die unveränderten Einzelbilder der vorab festgelegten Hauptstichprobe. Paarberichte, Abdecktest und Leserprüfung beantworten eigene Fragen.**

### Primärmaß F · Vollständig korrekter Einzelbericht

Ein Bericht erhält genau einen Punkt, wenn der unabhängige Auswerter c, r und Q sämtlich richtig erkennt, der Text endet und keine unzulässige oder widersprüchliche Aussage enthält. Andernfalls erhält er null. „Nicht eindeutig“ ist nur bei entsprechendem Messbefund richtig. Fehlende Modellausgaben zählen als null. Technisch abgebrochene Läufe müssen gemäß S. 14 vervollständigt werden.

| Hypothese | Vorab festgelegter Vergleich | Auslegung |
| --- | --- | --- |
| H1 · A gegen S | Das räumliche Raster steigert F gegenüber den Scores allein. Zusätzlich prüfen wir den Vorteil bei der korrekten Ortsangabe für eindeutige Referenzen. | Unterstützung verlangt auch diesen Ortsvorteil. Ein reiner Gewinn beim Abschreiben der Klasse reicht nicht. |
| H2 · B gegen A | Berechnete Befunde steigern F gegenüber dem direkten Decoder. Beide erhalten dieselben Aufgaben und dieselben textlichen Trainingsziele. | Möglicher Vorteil der gesamten Aufbereitung. Für die Formulierung allein vergleichen wir B mit C. |

### Zusätzliche Bedingung für H1

Auf allen Fällen mit eindeutigem Referenzquadranten bestimmen wir je Verfahren den Anteil zutreffender Ortsfelder. Fehlende, mehrdeutige und ungültige Ortsfelder zählen als falsch. Wir verlangen einen positiven mittleren Blockunterschied A minus S und mindestens 100 verschiedene Kartenbilder mit eindeutigem Befund in mindestens acht Blöcken. Für die Abdeckung zählt ein Bild, wenn wenigstens ein Bildmodell einen eindeutigen Befund liefert. Je Bericht gilt sein eigener Befund. Wir mitteln wie auf S. 11, lassen leere Gruppen aus und berichten die Nenner.

### Was wir immer danebenstellen

Klasse, Alternative und Ortsfeld einzeln, getrennt nach richtiger und falscher Bildprognose. Anteil eindeutiger Referenzen, fehlende Ausgaben, ungültige Sätze, zusätzliche Tatsachenbehauptungen und Widersprüche. Ausweisung je Bildmodell sowie über alle Decoderstarts. Eine hohe Quote kann sich auch aus vielen uneindeutigen Referenzen ergeben.

> **Entscheidungsbeispiel**
>
> Wenn A bei 42 % und S bei 30 % liegt, ist der Abstand groß. A hätte dennoch 58 % unvollständige oder falsche Berichte. Wir nennen immer beide Einzelquoten. Diese Zahlen sind reine Rechenbeispiele.

## 10 · Lässt sich die Aussage am Bild prüfen?

**Selbst ein perfekter Bericht über den letzten Rechenschritt kann als Erklärung der Bildentscheidung zu kurz greifen. Wir prüfen deshalb zusätzlich eine Reaktion, die im Sprachtraining nicht vorkommt. [L3–L5, L9]**

### Abdecktest auf zurückgehaltenen Bildern

Nach dem Speichern der Rohtexte decken wir in jedem Original des Haupttests nacheinander einen von vier gleich großen Bildquadranten ab. Die jeweilige 256 × 256 Pixel große Fläche erhält den konstanten ImageNet-Mittelwert, also null nach Normalisierung. Der ursprüngliche Gewinner c und der Zweite r bleiben für alle vier Vergleiche fest.

`Verlust(q) = (z[c] − z[r]) im Original minus (z[c] − z[r]) nach Abdecken von q`

Für den im Text benannten Quadranten vergleichen wir diesen Verlust mit dem Mittel der drei anderen. Ein positiver Wert bedeutet, dass die Abdeckung dort den Vorsprung stärker senkt oder weniger stark erhöht als im Mittel anderswo. Wir zeigen auch die vorzeichenbehaftete Änderung des Vorsprungs selbst. Zusätzlich prüfen wir die mathematische Referenzregion selbst. So unterscheiden wir eine schwache räumliche Referenz von einer fehlerhaften Verbalisierung.

Wir berichten den Mittelwert, den Anteil positiver Differenzen und die Abdeckung. Fehlende Ortsnennungen bleiben in der Abdeckung sichtbar. Verfahren vergleichen wir zusätzlich auf denselben Fällen mit konkreter Ortsnennung bei beiden. Der Eingriff ist künstlich. Er prüft weder eine exakte Gebäudekante noch eine vollständige Kausalgeschichte.

### Drei weitere Gegenproben

| Kontrolle | Vorab festgelegtes Vorgehen |
| --- | --- |
| Raster tauschen | Bei eindeutigem Q das Raster von A durch eines einer anderen Grundkarte mit gleichem Modell, gleicher Rangfolge c, r und anderem eindeutigem Q ersetzen. Spender per Hash wählen. Scores festhalten. Wechsel zum Spenderquadranten und unveränderte Nennungen zählen. Nur Diagnose, da die Kombination künstlich ist. |
| Befund ändern | Bei B und C nur den eindeutigen Quadranten zyklisch um eine Vierteldrehung versetzen. Prüfen, ob allein die erwartete Angabe folgt. Dies misst Bindung an die Eingabe, keine Bildtreue. |
| Eingriff allein | Ohne Bilder bei Position „Wechsel“, sonst „stabil“ melden. Die Regel aus Teil 1 separat pro Eingriff mit den aus Texten gelesenen Wechseln vergleichen. |

*Diese Kontrollen setzen geeignete Fälle voraus. Wenn kein passendes Gegenstück existiert, Fall zählen und aus dieser Diagnose auslassen. Keine dieser Kontrollen verändert Hauptwerte oder Modellwahl.*

## 11 · Wie wir die Ergebnisse bewerten

**Die Hauptvergleiche betreffen räumliche Blöcke. Drei Modellgewichte, mehrere Vorhaben und neue Trainingsstarts auf derselben Karte liefern keine entsprechend höhere Zahl unabhängiger Gebiete. [L7, L10, L11]**

### Gleiche Fälle und gleiches Gewicht für jeden Block

Zuerst bilden wir pro Bild den Mittelwert über drei Decoderstarts je Bildmodell und dann über die drei Bildmodelle. C wird einmal je Bildmodell gewertet. Danach mitteln wir über die sechs Bilder einer Grundkarte, über Grundkarten innerhalb desselben Blocks und zuletzt gleichgewichtet über Blöcke. Wir zeigen zusätzlich den ungegewichteten Mittelwert über Bilder und alle Blockwerte. Alle Differenzen sind gepaart. Für die mittleren Abstände zeigen wir beschreibende 95-%-Perzentilintervalle aus 10.000 gemeinsamen Ziehungen ganzer Blöcke mit Zurücklegen (Start 81426).

### Ein Kriterium für beide Hauptvergleiche

Pro Block berechnen wir d = F(A) − F(S) für H1 und d = F(B) − F(A) für H2. Als praktisch relevante Verbesserung gilt d > 0,05. Das entspricht mehr als einem zusätzlichen vollständigen Bericht je 20 Fälle. Die Schwelle ist eine Projektentscheidung. Gleichstand bei 0,05 zählt als Nichterfolg. Den ungekürzten Abstand publizieren wir immer.

Wir zählen die Blöcke K mit d > 0,05 unter n Testblöcken. Die Nullannahme je Vergleich ist eine Erfolgswahrscheinlichkeit von höchstens 50 % pro Block. Unter unabhängigen, vergleichbaren Blöcken berechnen wir die obere Binomialwahrscheinlichkeit P(X ≥ K) für n und p = 0,5. Die Bonferroni-Grenze je einseitigem Test ist 0,025 einschließlich. [L10–L11]

| Testblöcke | Mindestzahl Erfolge | Chance, diese Grenze bei 80 % tatsächlicher Erfolgswahrscheinlichkeit zu erreichen |
| --- | --- | --- |
| 12 | 10 von 12 | 55,8 % |
| 13 | 11 von 13 | 50,2 % |
| 20 | 15 von 20 | 80,4 % |

*Sensitivitätsrechnung unter dem Binomialmodell, keine Vorhersage des Projekterfolgs. Die diskrete Grenze erklärt, warum ein zusätzlicher Block die Chance im Beispiel senken kann. Bei räumlicher Restabhängigkeit und bei R dienen die Wahrscheinlichkeiten nur als Orientierung.*

### Wann wir eine Hypothese stützen

Erforderlich sind die Stichprobengrenzen auf S. 6, das obige Blockkriterium, ein mittlerer Vorteil über 5 Prozentpunkten und ein positiver Mittelwert nach Weglassen jedes einzelnen Blocks. Für H1 gilt zusätzlich S. 9. Mit R gilt ein Erfolg als Hinweis auf bekannten Karten. Verfehlt ein Vergleich die Kriterien, gilt er als „nicht gestützt“. Fehlen Voraussetzungen, bleibt er „offen“. Ein fehlender Vorteil belegt keine Gleichwertigkeit.

## 12 · Hilft der gelernte Text beim Prüfen?

**H3 ist eine eigenständige, optionale Pilotstudie. Sie vergleicht B mit C bei identischem Befund. Ob der Text flüssig klingt, wird getrennt von der tatsächlich gelösten Aufgabe bewertet. [L12]**

### Aufgabe und Auswahl

Eine Person sieht je Fall den Titel „Deckkraft von 48 % auf 36 % gesenkt“, das Kartenpaar und einen ungefilterten Bericht. Die Modellwerte bleiben verborgen. Bewertet wird der Nutzwert einschließlich möglicher Textfehler. Zwei Fragen sind zu beantworten. Hat sich die Einstufung geändert? Welche Klasse gab das Modell danach aus? Beide Antworten müssen mit dem gespeicherten Lauf übereinstimmen.

Geplant sind 24 freiwillige deutschsprachige Erwachsene, möglichst mit Verwaltungserfahrung, und zwölf Farbpaare aus zwölf Grundkarten. Je Bildmodell zwei Wechsel und zwei stabile Fälle, Decoderstart 17. Auswahl vor Sichtung der Texte nach Hash. Pro Grundkarte nur ein Fall. Zuerst Wechsel wählen, dann stabile Fälle, je Runde in der Reihenfolge 42, 123, 2026. Fehlen Fälle, bleibt der geplante Vergleich offen.

### Verblindung und Gegenbalancierung

Wir bilden je Bildmodell zwei Paare von Aufgaben, jeweils eine stabile und eine mit Wechsel. In Version 1 zeigen wir je Bildmodell den ersten stabilen und den ersten wechselnden Fall mit B, die übrigen mit C. Version 2 vertauscht B und C. Jede Person sieht jeden Fall genau einmal. Je zwölf Personen erhalten per blockierter Zufallszuteilung eine Version. Fallreihenfolge je Person zufällig.

Schrift, Platz und Zeitlimit sind gleich. Das Verfahren ist verdeckt. Wir geben vorab zwei Übungsfälle aus der Validierung und während der Messung keine Rückmeldung. 60 Sekunden je Aufgabe, „unklar“ oder Zeitüberschreitung zählt als falsch. Unvollständige Teilnahmen und Rückzüge protokollieren wir getrennt, ohne Ersatz nach Sichtung der Antworten.

### Vorab definierte Auswertung

Hauptwert je Person ist die Differenz der Anteile vollständig gelöster Aufgaben mit B und C. Wir mitteln zunächst innerhalb der Version, dann über beide Versionen. 10.000 Ziehungen mit Zurücklegen innerhalb der Version auf Personenebene liefern das zentrale 95-%-Perzentilintervall für diese zwölf Fälle. Dazu kommen Bearbeitungszeit, Verständlichkeit von 1 (sehr schwer) bis 5 (sehr leicht) und Ergebnisse pro Fall.

> **Grenze für einen positiven Hinweis**
>
> Nur bei 24 vollständigen Teilnahmen, einem Vorteil von mindestens fünf Prozentpunkten und einer Untergrenze über null sprechen wir von einem Hinweis zugunsten von B. Andernfalls bleibt H3 offen oder ungestützt. Ohne Leserprüfung berichten wir „nicht untersucht“. Der Pilot erlaubt keine Aussage über die gesamte Verwaltung.

*Freiwillige Einwilligung, anonyme Ergebnisdarstellung, keine echten Antragsdaten. Vor einer tatsächlichen Erhebung Rahmen und Informationsblatt festlegen. Diese Phase umfasst keine Rekrutierung.*

## 13 · Welche Fehler wir sichtbar machen

**Wir beurteilen immer die erste Antwort. Bei einer späteren Anzeige darf die geprüfte Vorlage einspringen. Jeden Ersatz kennzeichnen und zählen wir. Der ursprüngliche Fehler bleibt in der Statistik erhalten.**

### Paarberichte und Fehlermatrix

Für Farbe, Position und Hintergrund getrennt berichten wir die Quote vollständig korrekter Paartexte, beide Endpunkte und die Wechselerkennung. Maßgeblich ist die Vorhersage des Netzes. Die Häufigkeiten zählen wir je Modell und Decoderstart, berichten die Zähler und Nenner und mitteln die definierten Quoten gleichgewichtet. Ein fachlich falscher Wechsel kann korrekt beschrieben sein.

| Messgröße | Berechnung |
| --- | --- |
| Trefferquote bei Wechseln | Korrekt gemeldete Wechsel geteilt durch alle tatsächlichen Wechsel. Fehlende und unklare Meldungen bleiben im Nenner. |
| Präzision | Korrekt gemeldete Wechsel geteilt durch alle eindeutig gemeldeten Wechsel. Nenner null als „nicht definiert“ ausweisen. |
| Stabile Fälle | Korrekte Stabilitätsmeldungen und falsche Wechselmeldungen je durch alle tatsächlich stabilen Fälle teilen. Unklare Meldungen eigens zählen. |
| Abdeckung | Anteil mit eindeutigem, widerspruchsfreiem Wechselstatus. Die vollständige Matrix hat zwei Sollzeilen und drei Antwortspalten einschließlich „unklar“. |

### Diagnose an den 300 bekannten Grenzfällen

Bei 22 Fällen geht die Teilüberlappung im Raster verloren. In Teil 1 lauteten dort 8 von 66 Modellantworten korrekt „teilweise“, bei den übrigen 278 Fällen waren es 393 von 834. Daraus folgt keine Ursache. Wir trennen beide Gruppen, messen die Texttreue und zählen Klassenwechsel bei dünnerer Kontur (3 × 3 statt 5 × 5 für die Erosion). Die Diagnose fließt nicht in den Haupttest ein. [P2–P4]

### Unabhängige Prüfung der Sprachbewertung

Per Hash ziehen wir je Verfahren 30 Einzel- und 30 Paartexte, insgesamt 240. Bei Paaren zehn je Eingriff, bei Einzelbildern zehn je Bildmodell. Zwei Personen markieren unabhängig die gelesenen Felder und zusätzliche Behauptungen, ohne Methode oder Referenz zu sehen. Für den Vergleich mit dem Parser einigen sie sich anschließend auf eine Lesart. Offene Differenzen bleiben unentscheidbar.

Wir berichten Übereinstimmung der beiden Personen vor Einigung, Abweichungen des Parsers und die Richtung der Fehler. Zusätzlich lesen wir alle ungültigen Antworten oder bei mehr als 100 die ersten 100 nach Hash. Diese Zusatzstichprobe liefert keine Häufigkeitsschätzung. Ohne zwei Prüfende bleibt die Sprachbewertung vorläufig.

> **Fehlertoleranz des Auswerters**
>
> Bei mehr als 5 % abweichender Bestehensentscheidung unter den 30 Einzeltexten eines Verfahrens oder mehr als 5 % nicht klärbaren Fällen dort bleibt der zugehörige Hauptvergleich vorläufig. Keine stillen Parserreparaturen am Abschlusstest. Die 5 % entsprechen der Größe des angestrebten Vorteils.

## 14 · Wann die nächste Phase beginnen kann

**Das Design kann jetzt in technische Aufgaben übersetzt werden. Die Hauptmessung setzt einen protokollierten Prüfstand voraus. Ein negativer Versuchsausgang ist ein veröffentlichbares Ergebnis.**

| Zeitpunkt | Erforderlicher Nachweis | Bei Abweichung |
| --- | --- | --- |
| Vor dem Pilotlauf | Drei Gewichtsdateien und Manifest anhand der Prüfsummen identifizieren. Archivierte Vorhersagen für 900 reguläre und 300 schwierige Bilder je Modell exakt reproduzieren. | Abweichung klären. Ersatzmodell separat versionieren. |
| Vor dem Training | Kandidaten für den Abschlusstest festlegen. Auf Trainingskarten die Ausgabefelder, vier Satzmuster je Berichtstyp, Parser und C testen. Prüfen, dass weder GIS noch ID in Modellbatches gelangen. | Nur Trainings- und Entwicklungsdaten zur Reparatur verwenden. |
| Vor dem Abschlusstest | Versionen und Prüfsummen für Kartenliste, Modelle, Referenz, Textregeln und Auswertung sichern. Alle geplanten Starts und Abbrüche dokumentieren. | Bei fehlenden Läufen mit gleicher Konfiguration fortsetzen. Sonst nur Teilbefund. |
| Nach dem Test | Rohtexte und Messwerte zuerst unveränderlich sichern. Alle vorab bestimmten Vergleiche berichten. Fallbeispiele mit IDs und Auswahlregel belegen. | Fehler offenlegen. Änderungen nach Entsperrung als explorativ kennzeichnen. |

### Drei technische Mussprüfungen

1. Für alle 30 zulässigen Einzelfeld-Kombinationen und 27 Paarkombinationen muss der Auswerter die Vorlage C fehlerfrei zurücklesen. Auch widersprüchliche, verneinte und abgeschnittene Testtexte prüfen. Dem Parser bleiben die Sollwerte verborgen.

2. Die Summenidentität auf S. 4 und ein von Hand gerechnetes Quadrantenbeispiel müssen stimmen. Beim Modelllauf das letzte Raster direkt erfassen. Positive Grad-CAM-Bilder genügen dafür nicht.

3. Der SHA-256-Wert aller Modellparameter und BatchNorm-Puffer vor und nach der Merkmalsextraktion muss identisch sein. Alle vier Texte derselben Modellvorhersage zuordnen.

> **Regel für die Veröffentlichung**
>
> Für jeden Falltyp wählen wir die erste passende Berichts-ID nach Hash. Ein stabiler Farbfall und ein Wechsel illustrieren das Ergebnis. Falls verfügbar zeigen wir separat einen Textfehler und eine korrekt beschriebene Fehlklassifikation. Fallauswahl kennzeichnen. Falls es keinen Wechsel gibt, berichten wir genau das.

## 15 · Wie wir den Versuch wiederholen

**Dieser Plan definiert die fachlichen Entscheidungen vorab. Code, genaue Laufumgebung, endgültige Kartenliste und die maschinenlesbaren Sprachregeln werden vor der ersten Hauptmessung mit eigenen Prüfsummen festgehalten.**

### Identität der vorhandenen Modelle

*SHA-256 der ursprünglichen Gewichtsdateien und des entpackten Manifests aus Teil 1. Der Git-Stand enthält die archivierten Ergebnisse. Der exakte Commit des damaligen Trainings ist unbekannt. [P3–P4]*

| Referenz | Prüfwert |
| --- | --- |
| Seed 42 | `7ac2e65f0ddbbcf2dc780a29b51421c794f5f77c27d30462cd81621a610aa616` |
| Seed 123 | `28b6f80dd5cd12739099be61839cbd46716c91055dcd60d4a81451e456693b25` |
| Seed 2026 | `5c59ba3dc4c54e961d20ce1c722e441732ce2d1b36fe205cc4cc2689ce8e40aa` |
| Manifest | `c413d75f990f1a3399da8eb01baded0ed4791a8e9d44bc168036f5db4051ec97` |
| Git-Stand | `ad59ee406c1dfde015409a2befd112424fbdf66c` |

### Eindeutige Auswahl und Zufallszahlen

Für sortierte Auswahlen die UTF-8-Darstellung von [20261214, Zweck, Schlüssel] als kompaktes JSON ohne Leerzeichen bilden. Nach SHA-256 aufsteigend ordnen, dann nach Schlüssel. Schlüssel sind stabile Strings, etwa Block-ID, Kachelkoordinaten, Bild-ID oder eine vollständige Berichts-ID. Zweck und Schlüssel mit jeder Auswahl speichern. Bei geschichteten Ziehungen je Schicht separat sortieren.

Für zufällige Geometrien und Fenster die ersten acht Hash-Bytes als vorzeichenlose Big-Endian-Zahl für NumPy PCG64 verwenden. Zwecke für Block, Kachel, Geometrie, Fenster, Richtung, Spender, Leserfälle und Audit trennen. Für alle Ziehungen PCG64 verwenden. Start der Leser-Bootstraps 81427, der Zuteilung 81428. Softwarestände und konkrete Listen archivieren.

### Mindestdaten je Prüfzeile

Fall- und Block-ID, Grundkarte, Geometrie- und Bildhash, Eingriff und Parameter, Modellhash, Decoderstart, Verfahren und Berichtsart. Getrennt speichern wir Logits, Bias-Differenz, vier Summen, T, Sollfelder, GIS-Referenz, Rohtext, gelesene Felder, Fehlercodes und Abdeckung. Der Testdatenlader liefert ausschließlich die freigegebenen Eingaben.

*Laufzeit je Verfahren ab bereitgestellten Logits und Raster, einschließlich Feldberechnung für B und C. Batchgröße eins, 20 Aufwärmläufe, dann 100 Einzelaufträge nach Hash, GPU synchronisieren, Median und 90. Perzentil je Modell und Start. Trainingszeit einschließlich Validierung getrennt ausweisen.*

*Rechenbeispiel für die Sensitivitätsrechnung auf S. 11. Gesucht ist die kleinste Zahl k mit Summe der Binomialwahrscheinlichkeiten von k bis n bei p = 0,5 höchstens 0,025. Für dieselbe Grenze unter p = 0,8 ergibt sich die dargestellte Sensitivität.*

*Fehlerprotokoll mit Datum, Ursache, betroffenen Fällen, Version vor und nach der Änderung und Kenntnisstand über Testwerte. Bei Änderung der Hypothesen oder Hauptmetrik neue Version vor einem neuen, ungesehenen Test.*

## 16 · Daten und methodische Grundlagen

**Die Quellen begründen das Vorgehen. Fallzahlen, Schwellen und Regeln für die Entscheidung sind projektspezifische Festlegungen. Die Kurztitel verlinken auf die jeweilige Quelle.**

### Projekt 1   /   Lycidas91 · applied-ai-public-administration

**P1 · Bildklassifikation und Merkmalszugriff**  
[Training](https://github.com/Lycidas91/applied-ai-public-administration/blob/ad59ee406c1dfde015409a2befd112424fbdf66c/experiments/01-flood-hazard-map-classification/src/train.py) · [Erklärverfahren](https://github.com/Lycidas91/applied-ai-public-administration/blob/ad59ee406c1dfde015409a2befd112424fbdf66c/experiments/01-flood-hazard-map-classification/src/explainability.py)

**P2 · Karten und Eingriffe**  
[Erzeugung](https://github.com/Lycidas91/applied-ai-public-administration/blob/ad59ee406c1dfde015409a2befd112424fbdf66c/experiments/01-flood-hazard-map-classification/src/generate_dataset.py) · [Vergleiche](https://github.com/Lycidas91/applied-ai-public-administration/blob/ad59ee406c1dfde015409a2befd112424fbdf66c/experiments/01-flood-hazard-map-classification/src/robustness.py) · [Herkunft](https://github.com/Lycidas91/applied-ai-public-administration/blob/ad59ee406c1dfde015409a2befd112424fbdf66c/experiments/01-flood-hazard-map-classification/results/evidence/dataset/provenance.json)

**P3 · Archivierte Messdaten**  
[Prüfsummen](https://github.com/Lycidas91/applied-ai-public-administration/blob/ad59ee406c1dfde015409a2befd112424fbdf66c/experiments/01-flood-hazard-map-classification/results/evidence/file_manifest.json) · [Ergebnisse der drei Läufe](https://github.com/Lycidas91/applied-ai-public-administration/tree/ad59ee406c1dfde015409a2befd112424fbdf66c/experiments/01-flood-hazard-map-classification/results/evidence/)

**P4 · Erneute Auswertung aus Teil 1**  
[Modellidentität und Grenzen](https://github.com/Lycidas91/applied-ai-public-administration/blob/ad59ee406c1dfde015409a2befd112424fbdf66c/experiments/01-flood-hazard-map-classification/results/re-evaluation.md)

### Erklärungstexte und Modelltreue

**L1 · Hendricks et al. (2016)**  
[Generating Visual Explanations](https://arxiv.org/abs/1603.08507)

**L2 · Jacovi & Goldberg (2020)**  
[Towards Faithfully Interpretable NLP Systems](https://aclanthology.org/2020.acl-main.386/)

**L3 · Wojciechowski, Lango & Dušek (2024)**  
[Faithful and Plausible Natural Language Explanations for Image Classification](https://aclanthology.org/2024.findings-emnlp.130/)

**L4 · Hase et al. (2020)**  
[Leakage-Adjusted Simulatability](https://aclanthology.org/2020.findings-emnlp.390/)

**L5 · Atanasova et al. (2023)**  
[Faithfulness Tests for Natural Language Explanations](https://aclanthology.org/2023.acl-short.25/)

### Bildmerkmale, Geografie und Modellarchitektur

**L6 · Zhou et al. (2016)**  
[Learning Deep Features for Discriminative Localization](https://arxiv.org/abs/1512.04150)

**L7 · Roberts et al. (2017)**  
[Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure](https://doi.org/10.1111/ecog.02881)

**L8 · Vaswani et al. (2017)**  
[Attention Is All You Need](https://arxiv.org/abs/1706.03762)

**L9 · Adebayo et al. (2018)**  
[Sanity Checks for Saliency Maps](https://proceedings.neurips.cc/paper/2018/hash/294a8ed24b1ad22ec2e7efea049b8737-Abstract.html)

### Statistische Auswertung und Leserprüfung

**L10 · Cameron & Miller (2015)**  
[A Practitioner's Guide to Cluster-Robust Inference](https://doi.org/10.3368/jhr.50.2.317)

**L11 · NIST / Dataplot**  
[Sign Test](https://itl.nist.gov/div898/software/dataplot/refman1/auxillar/signtest.htm)

**L12 · Bansal et al. (2021)**  
[Does the Whole Exceed its Parts? The Effect of AI Explanations on Complementary Team Performance](https://doi.org/10.1145/3411764.3445717)

*Die Blockregel auf S. 11 nutzt die Binomialverteilung. Werte genau an der Schwelle zählen als Nichterfolg. Beim klassischen Vorzeichentest in L11 werden Bindungen ausgelassen.*
