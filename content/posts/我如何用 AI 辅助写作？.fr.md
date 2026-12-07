---
title: "Comment j'utilise l'IA pour m'aider à écrire ?"
date: 2026-05-04T10:05:00-06:00
draft: false
tags:
  - IA
slug: "how-i-use-ai-to-assist-my-writing"
source_hash: 92cfe2c30c66f5b04a19aeeca960caacc358df403253e86be0bbc63e664b6b0a
translated_from: zh-cn
review_status: needs-human-review
---
Ma spécialité, c'est le design, et j'ai aussi suivi une vraie formation en arts plastiques ; au fond, je suis plutôt quelqu'un qui pense en images. Mais très souvent, plus que les images, il me semble que je préfère les mots. Même si, enfant, écrire mon journal m'a fait souffrir le martyre, à la fac, surtout, si mes souvenirs sont bons, en 2001, quand les blogs commençaient tout juste à apparaître, j'ai adoré cette forme : écrire des articles sur Internet, publier certaines de mes réflexions.

De 2001 à aujourd'hui, ça fait 25 ans — et je n'ai jamais arrêté.

Au passage, il y a un mot que je déteste particulièrement : « petite rédaction ». Émotionnellement, je trouve que ce mot, « petite rédaction », est une insulte à l'écriture.

Non seulement je ne rejette pas les outils d'IA pour écrire, mais au contraire, j'adore écrire avec l'IA. En revanche, je rejette totalement le fait de générer directement des articles avec l'IA, surtout de générer des documents qu'on n'a même pas envie de lire ni de vérifier soi-même, et qu'on balance directement aux autres : ce genre de comportement, je ne le supporte pas.

Donc, pour écrire avec l'IA, j'ai quelques limites et quelques principes :

1. L'idée créative ou la pensée centrale doit être la vôtre, pas générée par l'IA ; sinon, je trouve que ça n'a aucun sens.
2. La structure de base, la charpente de l'article, et la « chair » du texte doivent être produites par vous-même, pas déléguées à l'IA.
3. Pour le style et la forme finale, je ne veux pas de traces d'IA. Par exemple, si vous avez à la base un style d'écriture particulier, après être passé par l'IA, vous devez toujours garder ce style.

Bref, l'IA doit vous aider ou vous assister dans l'écriture, et non écrire à votre place.

Voici quelques expériences et méthodes que je partage, sur la façon dont j'écris avec des outils d'IA.

### J'ai une liste d'articles à écrire
Comme pour d'autres métiers spécialisés peut-être, un des plus grands défis de l'écriture, c'est de ne pas savoir quoi écrire, surtout quand il faut écrire au pied levé et qu'on n'a aucune idée.

En fait, je suis quelqu'un qui a pas mal d'idées, mais il y a toujours des moments sans inspiration. Plus tard (c'était aussi il y a plus de dix ans), j'ai pris une habitude : quand j'ai une idée, je la note d'abord. Parfois c'est un titre d'article, parfois une idée centrale. Comme ça, je peux tenir à jour, sur la durée, une liste d'articles que je veux écrire.



### J'utilise la saisie vocale
Certains disent que taper au clavier va contre la nature humaine ; je suis tout à fait d'accord. Ça doit faire deux ou trois ans que j'ai commencé à utiliser la fonction de transcription vocale de WeChat pour saisir du texte.

Aujourd'hui, j'utilise un outil qui s'appelle Typeless, vraiment très pratique. À la fin de la période d'essai, j'avais l'impression qu'il me manquait un outil très important, alors j'ai craqué et j'ai pris un abonnement d'un an.

Avec la saisie vocale, je fais rapidement un plan de base de l'article, puis je dicte chaque partie, une par une.

### J'ai un processus de révision par l'IA, fait sur mesure
C'est une étape assez centrale dans mon usage de l'IA : comment faire en sorte que l'IA corrige et peaufine le texte à partir de ce que j'ai saisi au départ, sans changer ce que je voulais dire.

Au début, je créais dans ChatGPT un project consacré à la révision de mes textes, puis j'y écrivais des Prompt et des Instructions pour poser quelques contraintes simples.

Par exemple :
1. Ne pas changer mon sens d'origine
2. Corriger uniquement les fautes de frappe
3. Corriger les fautes de grammaire et les enchaînements

Mais ce genre de correction reste assez limité. Plus tard, en utilisant Cursor et Claude Code, j'ai commencé à essayer de passer par des Rules et des Skills.

Les Rules et les Skills, on n'a pas besoin de les écrire soi-même.

En fait, je laisse l'IA écrire ces Rules et ces Skills de révision, dans le meilleur rôle qu'elle se donne pour moi. Mais je lui ai fourni une chose très importante : j'ai fait lire à l'IA près de 300 de mes anciens billets de blog, articles et journaux, et je lui ai d'abord demandé de résumer, à partir de ce que j'ai écrit, mon style d'écriture, mes points forts, et certaines « imperfections » qui ne sont pas vraiment des défauts.

Quand l'IA révise mes textes, je veux qu'elle fasse les deux choses suivantes :

Corrections de base : corriger les problèmes d'écriture élémentaires, comme les fautes de frappe ou la fluidité.

Alignement du style : le texte révisé doit correspondre à mes habitudes de langage et à mon style d'écriture, et même garder volontairement une partie des imperfections de mon écriture.

Enfin, j'ai regroupé toutes ces exigences dans un ensemble de Rules et de Skills.

À chaque fois, tout ce que j'ai à faire, c'est de déposer le texte dicté directement dans l'éditeur, sous forme de document MD.

À ce moment-là, l'IA lance ce Skill selon les règles, et finit par me produire un article révisé. En gros, cet article correspond déjà très bien à ce que je veux ; souvent, je n'ai même plus besoin de relire en détail ce qu'elle a modifié.


### J'ai un processus de publication automatique
En ce moment, j'utilise Obsidian pour écrire et publier mes articles. Pour être honnête, je n'aime pas trop Obsidian, parce que c'est un peu compliqué ; je préfère des produits plus simples, plus ciblés, comme Bear Note.

Mais j'ai choisi Obsidian pour plusieurs raisons :
1. C'est gratuit (Bear Note coûte environ 128 yuans par an)
2. Même s'il est gratuit, il peut se synchroniser automatiquement avec iCloud. Il suffit de créer le dossier des articles dans iCloud, et les articles se synchronisent automatiquement sur le MacBook et l'iPhone
3. Obsidian prend en charge les commandes Git, donc on peut faire certaines opérations Git (par exemple, des opérations de publication)

Chaque fois que j'ai fini un article, je fais un Git Push dans Obsidian. Et l'article est publié, sur mon blog officiel.

Je peux aussi, sur mon téléphone ou mon ordinateur, aller copier l'article dans le dossier Obsidian pour le publier sur Xiaohongshu ou sur le compte WeChat officiel.


### J'ai un processus de traduction automatique en anglais
Comme je vis aux États-Unis, et que mon développement logiciel en indépendant touchera à l'avenir des marchés dans d'autres langues, j'ai aussi besoin de faire du contenu en anglais.

De la même manière, j'ai créé avec Claude Code des Rules et des Skills de traduction automatique. Quand j'ai fini un article en chinois dans Obsidian et que je clique sur Git Push, le système appelle à distance l'API d'OpenAI, le traduit automatiquement en anglais, puis le publie sur mon Blog.

Mais pour l'instant, ce processus se limite à la publication sur le Blog ; il ne publie pas en plus sur des plateformes comme Xiaohongshu ou le compte WeChat officiel.

Ce Skill de traduction est d'ailleurs assez intéressant. D'abord, il doit traduire à partir de la version chinoise finale ; ensuite, il doit respecter les habitudes de langage des locuteurs natifs ; et puis, mes articles couvrent des sujets assez variés, la vie, la tech, l'investissement et la foi : je veux qu'il ait un certain niveau d'expertise dans chaque domaine, que le vocabulaire spécialisé corresponde à ce qu'on attend dans le métier.

Ensuite, je lui ai encore fait lire beaucoup de mes anciens articles, pour qu'il connaisse mon parcours. Par exemple, je viens de Chine : quand un texte parle du « pays », il doit savoir que ce « pays » désigne la Chine continentale. Grâce à ce genre d'informations, sa traduction colle autant que possible à mon parcours.

Bien sûr, c'est ce que j'ai pour l'instant ; en réalité, on peut continuer à l'optimiser et à l'itérer.


### Ce que je vais essayer très bientôt

Chaque jour, j'ai plein d'idées, plein de bouts de contenu, mais les mettre en ordre prend pas mal de temps. Ce que je voudrais, c'est sortir mes idées librement, et laisser l'IA les organiser pour moi. Quand ça atteint un certain degré d'aboutissement, l'IA pourrait directement en faire un article, ou un contenu pour les réseaux, et le publier.

L'IA pourrait m'aider à juger quel genre d'article convient à quelle plateforme. Par exemple, un article sur la psychologie publié sur Xiaohongshu verra forcément sa visibilité bridée.

J'ai l'intention de faire vivre mon compte sur Twitter, donc j'ai une idée : l'IA pourrait se définir, pour moi, le meilleur rôle de responsable de la croissance sur les réseaux sociaux, et établir certains critères de contenu. Le processus serait le suivant :

1. Récupérer régulièrement, dans tout ce que j'ai noté (que ce soient des articles déjà aboutis ou des bribes d'idées éparses), les contenus qui conviennent.
2. Générer directement, selon une chronologie (par exemple aujourd'hui, cette semaine, ce mois-ci), le matériel à publier sur Twitter.
3. Je n'ai plus qu'à cliquer une fois pour publier, ou on peut même passer à la publication automatique.

Bien sûr, d'après ce que j'ai vu pour l'instant, l'API de publication de Twitter est payante, il faudra quand même dépenser un peu d'argent.