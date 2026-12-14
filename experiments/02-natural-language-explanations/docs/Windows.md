# Originalmodelle unter Windows prüfen

Die Prüfung läuft lokal in der Python-Umgebung aus Teil 1. Sie liest die ursprünglichen Karten, Masken und Modellgewichte. Es gibt keinen Upload und kein neues Training. Für den Vergleich mit GitHub sind die Referenzdateien aus dem neuen Download erforderlich.

## Mit der vorhandenen Python-Umgebung

1. Das vollständige Repository vom Entwicklungsbranch herunterladen und in einen **neuen Ordner** entpacken. Eine bestehende Installation von Teil 1 kann unverändert bleiben.
2. Im neuen Ordner unter `experiments/02-natural-language-explanations` die Datei **Pruefung_starten.cmd** öffnen. Bei einer virtuellen Python-Umgebung am besten aus der bereits für Teil 1 aktivierten PowerShell starten.
3. Im Dialog den bisherigen Projektordner oder dessen Unterordner `experiments/01-flood-hazard-map-classification` auswählen. Dort müssen sich die früher erzeugten Ordner `data/generated` und `results/full` befinden. Liegen die Originale bereits direkt im benachbarten Ordner von Teil 1, entfällt die Auswahl.
4. Nach dem Durchlauf den neuesten Bericht unter `experiments/02-natural-language-explanations/results/local` öffnen. Er heißt `preflight-…json`. Für die weitere Prüfung genügt dieser Bericht. Die Gewichte und Karten bleiben auf dem Rechner.

## Wahlweise mit PowerShell

Im neuen Versuchsordner mit Python 3.11 und der Umgebung von Teil 1 starten.

```powershell
python -m src.preflight --choose --report
```

Alternativ lässt sich der Pfad zum bisherigen Versuchsordner direkt angeben. Im Beispiel ist der Laufwerks- und Ordnername durch den tatsächlichen Pfad zu ersetzen.

```powershell
python -m src.preflight --original "D:\Projekte\experiments\01-flood-hazard-map-classification" --report
```

## Den Bericht lesen

- **local_replay_passed = true** bedeutet, dass die ursprünglichen Dateien und alle drei Modelle die Prüfung bestanden haben. 900 reguläre und 300 schwierige Fälle je Modell müssen exakt dieselbe Klasse wie früher ergeben. Kleine Scoreabweichungen werden separat ausgewiesen.
- Bei **missing** zuerst die Ordnerwahl anhand der [Dateiliste](../data/README.md) prüfen. Im normalen GitHub-Download fehlen die ursprünglichen Modellgewichte und Karten.
- Bei **mismatch** das Original aus der damaligen Sicherung suchen. Die Prüfsummen schützen den Vergleich mit Teil 1. Eine neu heruntergeladene Grundkarte kann andere Dateibytes enthalten.
- Bei **class_mismatch** enthalten die Felder `first_mismatches` die ersten betroffenen Bildkennungen. Den Bericht aufheben und die Abweichungen vor einer weiteren Auswertung prüfen.
- Bei zu wenig Grafikspeicher den PowerShell-Aufruf um `--batch-size 4` oder `--device cpu` ergänzen. Die ursprüngliche Auswertung nutzte Batchgröße 16.
- Falls Python oder ein Modul fehlt, die Python-3.11-Umgebung von Teil 1 aktivieren. Der [Installationshinweis](../README.md#run-the-checks) beschreibt die Abhängigkeiten.

Die Option `--archive-only` prüft ausschließlich die öffentlichen Referenzen. Sie ersetzt die Prüfung mit den Originaldateien nicht.
