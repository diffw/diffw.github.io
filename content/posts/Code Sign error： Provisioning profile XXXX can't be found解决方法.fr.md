---
title: "Code Sign error: Provisioning profile XXXX can't be found — la solution"
date: 2011-11-21T08:29:39+00:00
draft: false
tags:
  - iOS
slug: fix-code-sign-error-provisioning-profile-cant-be-found
source_hash: 2db7bcde5e698e3c814cf6f5784d8f4c63b771852b3ac49ca86e614f02a287ef
translated_from: zh-cn
review_status: needs-human-review
---
Récemment, je testais une app sur un vrai appareil avec Xcode ; comme j'avais ajouté un device, il fallait mettre à jour la provision. J'ai supprimé l'ancienne provision, téléchargé la nouvelle provision, et après l'installation, j'ai eu cette erreur :
Code Sign error: Provisioning profile XXXX can't be found
En cherchant sur google, j'ai trouvé une [méthode](http://www.cnblogs.com/baryon/archive/2010/05/06/1728968.html), mais le téléchargement de l'éditeur de texte était désespérément lent, alors j'ai trouvé cette méthode moi-même, elle marche, la voici :
Allez dans le project, Build Settings, cliquez sur l'option code signing indentity, cliquez sur « other... », et remplacez l'ancien provision identifier (une suite de numéros) dans le champ d'édition par le nouveau, et c'est bon.
À noter : le provision identifier se trouve dans l'organizer.
