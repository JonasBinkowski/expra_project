1. Python downloaden: https://www.python.org/downloads/ 
2. In den Ordner ExpraExperiment navigieren
3. Rechtsklick und "in terminal öffnen" drücken -> schwarzes terminal fenster öffnet sich
4. "python --version" eingeben und Enter drücken -> jetzt müsste eine python versionsnummer angezeigt werden. Wenn nicht ist irgendwas mit dem download schief gelaufen
5. Pandas installieren (fürs Datenmanagment nötig). Im Terminal "pip install pandas" eingeben und Enter drücken. Nach kurzer zeit sollte etwas in Richtung installation abgeschlossen o.ä. stehen.
6. Experiment starten. "python chatbot_expra.py" eingeben und Enter drücken. Das Experiment sollte jetzt starten. Schließen des Fensters beendet das Programm. Über den Befehl kann es jederzeit neu gestartet werden. Im results Ordner werden die Ergebnisse aus Phase 2 und 3 automatisch gespeichert mit einem Datums + Zeitstempel + Versuchspersonen ID.


Die Dateien answers.xlsx, story_1.txt, story_2.txt, word_list.csv und config.json werden vom Programm automatisch genutzt. Der Inhalt kann zu Anpassungszwecken einfach geändert werden. In der config Datei kann der Zeitraum für die erste Lernphase und die beiden Distraktor Phasen festgelegt werden (in Sekunden). 