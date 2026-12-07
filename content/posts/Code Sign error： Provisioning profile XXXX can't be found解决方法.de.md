---
title: "Code Sign error: Provisioning profile XXXX can't be found – Lösung"
date: 2011-11-21T08:29:39+00:00
draft: false
tags:
  - iOS
slug: fix-code-sign-error-provisioning-profile-cant-be-found
source_hash: 2db7bcde5e698e3c814cf6f5784d8f4c63b771852b3ac49ca86e614f02a287ef
translated_from: zh-cn
review_status: needs-human-review
---
Ich habe neulich mit Xcode eine App auf einem echten Gerät getestet. Weil ein neues device dazugekommen war, musste ich das provision aktualisieren. Altes provision gelöscht, neues provision heruntergeladen, installiert, und dann kam der Fehler:
Code Sign error: Provisioning profile XXXX can't be found
Per google habe ich eine [Methode](http://www.cnblogs.com/baryon/archive/2010/05/06/1728968.html) gefunden, aber das Herunterladen des Texteditors war quälend langsam. Also habe ich selbst diese Methode gefunden, sie funktioniert, und zwar so:
Im project zu Build Settings gehen, auf die Option code signing indentity klicken, auf „other...“ klicken und im Eingabefeld den alten provision identifier (eine Nummernfolge) durch den neuen ersetzen, fertig.
Hinweis: Den provision identifier findest du im organizer.
