---
title: "Wie bringt ein Indie-Entwickler, der nicht programmieren kann, die KI zum Arbeiten?"
date: 2026-06-29T16:48:11-05:00
draft: false
tags:
  - KI
  - Design
slug: directing-ai-for-indie-devs
source_hash: 1a6c463e27f694c9be4a9b60537ff951b825d1811c01e5c2859dea1b4584273b
translated_from: zh-cn
review_status: needs-human-review
---
Als Indie-Entwickler, der weder etwas von Entwicklung noch von Code versteht, habe ich für die Kommunikation mit der KI ein paar Tricks, die ich gern teilen möchte.

Wenn du früher schon Chef oder Führungskraft warst und ein Business-Team geleitet hast, hilft dir diese Erfahrung sehr bei der Kommunikation mit der KI. Denn oft verstehen Chefs, Führungskräfte oder Business-Verantwortliche nichts von Technik. Wie sollen sie dann mit den Technikern reden?

Der Kern ist: **Du musst deine Absicht klar vermitteln, den Umsetzungsprozess verstehen, klare Abnahmekriterien für das Endergebnis festlegen und die wichtigsten Daten im Griff haben.**

Wenn man das auf die KI überträgt, lässt es sich meiner Meinung nach in die folgenden Punkte aufteilen.

## 1. Die Anforderungen aus Sicht der Nutzer klar beschreiben

Wenn du mit der KI zusammenarbeitest, geh von der Perspektive der Nutzer aus, erklär klar deine Absicht und deine Anforderungen und beschreib sie so objektiv wie möglich.

Sag zum Beispiel nicht nur: „Mach mir eine Login-Seite.“

Du kannst sagen: „Ich möchte, dass sich die Nutzer nach dem Öffnen der Seite mit ihrer E-Mail-Adresse anmelden können; wenn sie etwas falsch eingeben, sollen sie eine Fehlermeldung sehen; auf einem Handybildschirm dürfen Buttons und Eingabefelder nicht aneinanderkleben.“

Es macht nichts, wenn du keinen Code verstehst, aber **du musst unbedingt verstehen, wie die Nutzer es benutzen werden**.

## 2. Die KI wiederholen lassen

Lass die KI wiedergeben, wie sie deine Absicht verstanden hat. Das ist auch im Management ein kleiner Trick: Wenn du eine Aufgabe vergibst, lässt du deine Mitarbeiter oder Teammitglieder deine Absicht am besten noch einmal wiederholen, damit es kein Missverständnis gibt.

Auch wenn ich mit meinen Vorgesetzten zusammenarbeite, sage ich oft: „Chef, hast du das gerade so gemeint? Verstehe ich das richtig?“

Genau das ist ein Abstimmungsprozess.

## 3. Sich zuerst von der KI interviewen lassen

Oft können wir die Anforderungen am Anfang gar nicht klar formulieren. Gerade Leute, die keinen Code verstehen, beschreiben schnell nur eine vage Idee und wissen nicht, welche Details die Entwicklung beeinflussen.

Dann kannst du es umdrehen und dich zuerst von der KI interviewen lassen.

Du kannst zum Beispiel sagen: „Stell mir erst Fragen, so wie ein PM und ein Entwickler es tun würden. Wenn du die Funktion gut genug verstanden hast, fass alles für mich in einer Entwicklungsbeschreibung zusammen.“

Der Vorteil dabei ist: **Du musst nicht gleich am Anfang den perfekten Prompt schreiben**. Du musst nur Fragen beantworten und lässt dir von der KI helfen, aus deiner vagen Idee nach und nach klare Anforderungen zu machen.

## 4. Mit ASCII, Flussdiagrammen und Screenshots abgleichen

Das habe ich schon oft erwähnt: Ich finde, ASCII ist eine sehr gute, sehr günstige und schnelle Methode, um Anforderungen und Ideen abzugleichen.

Aber es muss nicht nur ASCII sein. Flussdiagramme, Screenshots von Seiten, von Designentwürfen, von Fehlermeldungen: All das kann Material sein, mit dem du dich mit der KI abstimmst.

Gerade für Leute, die keinen Code verstehen, gilt: **Ein Screenshot ist oft genauer als hundert Sätze Beschreibung.**

VibeCap zum Beispiel, an dem ich gerade arbeite, ist genau für dieses Szenario gemacht: auf macOS schnell einen Screenshot machen, etwas markieren und ihn dann direkt in KI-Tools wie ChatGPT, Claude oder Cursor einfügen. Es ist kein kompliziertes Entwicklertool, aber es löst ein sehr reales Problem: Wie bekommst du die Oberfläche, die Fehlermeldung, das Detail, das du gerade siehst, am schnellsten zur KI?

![Screenshot der VibeCap-Startseite](https://vibecap.dev/hero-screenshot.png)

Für nicht-technische Indie-Entwickler ist so eine Screenshot-Funktion eigentlich sehr wichtig. Denn du kannst vielleicht nicht genau beschreiben, wo im Code der Fehler liegt, aber du kannst direkt einkreisen, „wo es falsch aussieht“, und das der KI geben.

## 5. Der KI ein klares Kriterium geben, wann etwas fertig ist

**Gib der KI nicht nur eine Aufgabe, sondern sag ihr auch, wann sie fertig ist.**

Du kannst zum Beispiel sagen: „Wenn diese Funktion fertig ist, muss sie folgende Bedingungen erfüllen: Die Seite lässt sich öffnen, die Buttons lassen sich anklicken, bei Fehlern gibt es einen Hinweis, auf dem Handy verzieht sich nichts.“

Das ist ganz ähnlich wie beim Führen eines Teams. Du kannst nicht nur sagen: „Mach das gut.“ Du musst dem anderen sagen, „ab wann es gut ist“.

Bei der KI ist es genauso. Je klarer die Kriterien sind, die du vorgibst, desto weniger erfindet sie unterwegs eigenmächtig eine neue Richtung.

## 6. Zuerst eine minimale lauffähige Version bauen

Lass die KI nicht gleich am Anfang ein komplettes Produkt bauen.

Besser ist es so: Zuerst eine minimale Version bauen, die sich öffnen lässt, in der man klicken kann und den grundlegenden Ablauf sieht. Wenn diese Version läuft, kommen Schicht für Schicht mehr Funktionen dazu, mehr Styles, mehr Details.

Für Leute, die keinen Code verstehen, ist das besonders wichtig. Denn wenn du die KI gleich am Anfang Login, Bezahlung, Datenbank, UI, Backend und Berechtigungen auf einmal machen lässt und am Ende etwas schiefgeht, weißt du überhaupt nicht, welcher Teil kaputt ist.

**Lass sie erst etwas Kleineres machen, ein Stück zum Laufen bringen, und dann geh zum nächsten Schritt.**

## 7. Immer nur ein Problem auf einmal ändern

Wenn du mehrere Probleme siehst, bist du schnell dabei, der KI alles auf einmal hinzuwerfen: „Das hier stimmt nicht, das da auch nicht, und optimier nebenbei auch noch das hier.“

Aber meine Erfahrung ist: So wird es schnell mit jeder Änderung chaotischer.

Sicherer ist es, **immer nur ein Problem auf einmal zu ändern**. Zum Beispiel erst die verrutschten Buttons auf dem Handy reparieren; wenn das passt, die Textstile reparieren; wenn das wieder passt, die Interaktionslogik ändern.

Das ist nicht ineffizient, sondern senkt die Wahrscheinlichkeit, dass dir alles entgleitet.

## 8. Rechtzeitig eingreifen und stoppen

Bring die KI dazu, aus ihren festgefahrenen Mustern auszubrechen. Wenn ich zum Beispiel eine Aufgabe zwei, drei Stunden oder sogar vier, fünf Stunden laufen lasse und immer noch nicht das gewünschte Ergebnis habe, halte ich die KI an und gebe ihr ein paar Prompt-Schlüsselwörter.

Zum Beispiel First Principle (Denken in ersten Prinzipien) oder Critical Thinking (kritisches Denken), damit sie die Aufgabe neu ordnet und zerlegt, die grundlegendsten Elemente findet und ganz von unten Stück für Stück alles überprüft.

Wenn ich diese beiden Schlüsselwörter einwerfe, wirken sie, finde ich, tatsächlich Wunder.

Mit der Zeit habe ich allerdings gemerkt, dass man besser nicht vier, fünf Stunden wartet, bevor man eingreift. Besser ist es, **vorher eine Grenze festzulegen**: Wenn sich etwas zweimal hintereinander nicht reparieren lässt oder dasselbe Problem immer wieder auftaucht, erst mal anhalten, die KI das Problem noch einmal wiedergeben und die Ursachen zerlegen lassen, und dann weitermachen.

## 9. Von der KI Belege verlangen

Noch etwas ist sehr wichtig: **Verlang von der KI Belege.**

Die KI wird leicht faul und gibt auch leicht Antworten, die bloß Vermutungen sind. Gerade wenn du beim AI coding ein Problem eingrenzen willst, lass sie nicht nur sagen: „Ich glaube, das Problem könnte hier liegen.“

Du kannst direkt von ihr verlangen: „Bitte belege das auf Code-Ebene. Sag mir, welche Datei, welcher Logikabschnitt, welche Bedingung dieses Problem verursacht.“

Auch wenn ich diesen Code am Ende gar nicht verstehe: Mit dieser Forderung wird die KI nicht mehr so leicht faul. Sie geht zumindest einen Schritt weiter, liest wirklich den Code und gibt mir nicht einfach aus dem Bauch heraus eine Rückmeldung.

Für jemanden, der keinen Code versteht, sind Belege nicht dafür da, dass ich den Code selbst prüfe, sondern dafür, **die KI zu zwingen, ihre Arbeit erst mal gründlich zu machen**.

## 10. Die KI recherchieren lassen und sich an ausgereiften Lösungen orientieren

Wenn die KI eine Lösung ausarbeiten soll, kannst du sie zuerst dazu recherchieren lassen, in der Forschung und in der Branche. Sie kann sich auch an ausgereiften, aktiv gepflegten Projekten auf GitHub orientieren.

Aber hier sollte man meiner Meinung nach ein bisschen vorsichtig sein: Ein hohes Ranking oder viele Stars heißen nicht, dass ein Projekt auch zu deinem passt. Du kannst die KI nebenbei ein paar Dinge prüfen lassen: ob das Projekt in letzter Zeit gepflegt wurde, ob die License passt, ob Issues lange liegen bleiben, ob es Tests gibt und ob es zu deinem aktuellen Tech-Stack passt.

Ich merke, dass die KI manchmal ziemlich schnell faul wird, oder anders gesagt: dass sie gern auf eigene Faust sogenannte Innovationen einbaut. Aber für den Schwierigkeitsgrad meines aktuellen Projekts brauche ich von der KI vorerst nicht so viel Innovation. Die vorhandenen Ressourcen und Open-Source-Projekte reichen mir in vielen Bereichen schon völlig aus.

Für Indie-Entwickler, die keinen Code verstehen, gilt also: **Das Wichtigste ist nicht, programmieren zu lernen, sondern zu lernen, die KI wie eine klar denkende Führungskraft anzuleiten**: das Ziel klar benennen, genug Kontext geben, in kleine Schritte zerlegen, Abschlusskriterien festlegen und sie rechtzeitig zurückholen, wenn sie vom Kurs abkommt.
