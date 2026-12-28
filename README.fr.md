# Agent Sprite Forge

Langues : [English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Français](./README.fr.md)

> Ce document est un résumé en français. La version anglaise, [README.md](./README.md), fait référence et reste la source à jour ; la documentation détaillée est en anglais.

<p align="center">
  <img src="./src/banner.png" alt="Bannière Agent Sprite Forge" width="900" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
</p>

<p align="center">
  <strong>Des skills pour agents IA qui transforment une demande en art 2D de jeu : personnages, mouvements, cartes et jeux jouables dans le navigateur.</strong>
  <br />
  Pour Claude Code, Codex, Grok et Antigravity. <a href="#un-abonnement-ia-suffit">Un abonnement IA suffit</a>, et aucune clé API n'est nécessaire.
</p>

<p align="center">
  <a href="#un-abonnement-ia-suffit">Quel AI ?</a> ·
  <a href="#démarrage-rapide">Démarrage rapide</a> ·
  <a href="#ce-que-ça-produit">Ce que ça produit</a> ·
  <a href="#comment-demander">Comment demander</a> ·
  <a href="#jeux-réalisés-avec">Jeux réalisés avec</a> ·
  <a href="#toutes-les-pages">Toutes les pages</a> ·
  <a href="./CHANGELOG.md">Journal des modifications</a>
</p>

<p align="center">
  <img src="./src/playable/giant.webp" alt="Une renarde épéiste envoie trois feux de renard sur un géant de pierre ; son bras casse avec le pilier qu'il tenait, il crache alors du feu bleu, et elle saute par-dessus pour riposter" width="410" />
  <img src="./src/playable/street.webp" alt="Un jeune livreur en imperméable jaune court dans une rue portuaire un soir de pluie et combat des grenouilles et un fantôme de lanterne avec son parapluie" width="410" />
  <br />
  <img src="./src/playable/painter-day.webp" alt="Une petite peintre au chapeau de paille et au grand pinceau traverse un pont de bois sous une cascade, peint un sentier dans une prairie et avance dans les hautes herbes qui s'écartent sur son passage" width="410" />
  <img src="./src/playable/painter-night.webp" alt="Dans une forêt sombre, la peintre dessine de la lumière aux pieds de fleurs-lanternes ; elles s'ouvrent et brillent, et les couleurs reviennent autour d'elles" width="410" />
  <br />
  ▶ Films : <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">les nouveautés de la v1.1 (75 s)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">ce que chaque IA sait faire (66 s)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">les trois jeux ci-dessus (1 min 43)</a>
</p>

<p align="center">
  <strong>Une version sans installation ?</strong> Nous réfléchissons à une version navigateur : décrivez un personnage, récupérez-le avec tous ses mouvements. <a href="https://asf.suixu.ai/?from=readme-fr"><strong>L'utiliseriez-vous ? 3 questions →</strong></a>
  <br />
  <strong>Vous voulez intégrer ASF à votre produit ?</strong> Nous pouvons l'adapter et le maintenir pour vous. <a href="https://x.com/0x0funky"><strong>Parlez-nous sur X</strong></a> ou écrivez à <a href="mailto:hello@suixu.ai"><strong>hello@suixu.ai</strong></a>.
</p>

## Un abonnement IA suffit

Codex, Grok ou Antigravity peuvent chacun faire le travail seul. Claude Code dirige très bien mais ne sait pas peindre : il lui faut l'un d'eux à ses côtés.

Ici, quatre configurations ont reçu le même sprite fini et la même demande, un coup de pied sauté. Elles n'avaient que les guides d'ASF à leur disposition :

<p align="center">
  <img src="./src/which-ai/fighters.webp" alt="Une combattante à la longue natte turquoise saute et coupe un poteau de paille en deux, quatre fois de suite : par Codex, par Grok, par Claude avec Codex, et par Claude avec Codex et Grok ; d'abord à la vitesse du jeu, puis au ralenti" width="820" />
</p>

| Vous avez | Qui fait quoi | Ce coup de pied et une course ont pris |
|---|---|---|
| **Codex** | Il dirige et peint. | 6 images, 13 minutes |
| **Grok** | Il dirige, et son modèle vidéo le met en mouvement. | 3 clips, 22 minutes |
| **Claude Code + Codex** | Claude dirige, Codex peint. | 12 images, 101 minutes |
| **Claude Code + Codex + Grok**<br />notre choix | Un clip Grok montre le mouvement, Codex peint chaque dessin, Claude dirige et vérifie. | 13 images et 2 clips, 65 minutes |
| **Antigravity** | Il dirige et peint. Nous l'avons essayé sur [un autre personnage](./docs/which-ai.md#the-same-robot). | 2 images, 23 minutes ; puis son quota d'images était épuisé |

Une seule phrase suffit aussi. Chacune de ces deux loutres, le sprite et le coup de hache, a été réalisée par un seul AI à partir de : *« A stout otter lumberjack in a checked shirt with a big axe, true pixel art for a side-view action game: standing and breathing, and one heavy blow with the axe. »*

<p align="center">
  <img src="./src/which-ai/otters.webp" alt="Deux loutres bûcherons en chemise à carreaux fendent une bûche à la hache : celle de Codex est large et porte une casquette jaune, celle de Grok est fine et tête nue" width="820" />
  <br />
  <sub>Codex : 5 images, 13 minutes. Grok : 6 images et un clip, 30 minutes.</sub>
</p>

<sub>Un essai chacun : cela montre ce que chaque configuration sait faire, ce n'est pas un classement. Le décor, les poteaux, la lumière, les effets du coup et le ralenti ont été ajoutés par nous.</sub>

**Pour obtenir notre choix**, connectez-vous aux CLI Codex et Grok sur le même ordinateur, puis dites dans Claude Code :

```text
Use $video2dsprite and $generate2dsprite on my finished sprite hero.png: [the move, from the
wind-up to the way back to standing]. Take the movement from a Grok clip, then have Codex paint
every drawing clean on the sprite's own dots. Show me the frames you chose before you paint.
```

[Ce que chaque AI sait faire et ne sait pas faire, le fonctionnement de notre choix, tous les chiffres et les points faibles (en anglais) →](./docs/which-ai.md)

## Démarrage rapide

**1. Installer.** Dans Claude Code, comme plugin :

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Dans Codex, Grok ou Antigravity :

```bash
git clone https://github.com/0x0funky/agent-sprite-forge.git
cd agent-sprite-forge
python -m pip install -r requirements.txt
python tools/install_skills.py --apply --host codex    # Grok : --host grok   Antigravity : --host agents
```

**2. Ouvrez une nouvelle session** et dites ce que vous voulez. L'agent peint avec le CLI Codex, Antigravity ou Grok auquel vous êtes connecté ; les [clés API](./docs/routes-and-keys.md#setting-api-keys) sont facultatives.

**3. Uniquement pour certains usages :** les clips ont besoin de [ffmpeg](https://ffmpeg.org/) 5.1 ou plus ; les batailles HD-2D et les jeux à défilement latéral ont besoin de [Blender](https://www.blender.org/download/) 4.2 ou plus (gratuit). [Toutes les exigences](./docs/tools.md#requirements)

<a id="ce-que-ça-produit"></a>

## Ce que ça produit

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/fox.webp" alt="Une épéiste aux cheveux blancs et aux oreilles de renard s'accroupit sur une passerelle de bois dans une bambouseraie sous la pleine lune, saute et abat son épée ; puis le même saut, au ralenti" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md#how-a-move-is-painted">Des mouvements à partir de mots</a></strong>
      <br />
      <sub>Dites ce qui se passe ; le modèle d'image dessine les images clés et ce qui les sépare. Sans clip vidéo ni squelette.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/motion/things.webp" alt="Un chariot de nourriture à l'auvent rayé et un puits au toit rouge tournent sur une place pavée pendant qu'une lampe les entoure ; tous deux éclatent en morceaux puis se rassemblent" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md#how-a-thing-is-made">Des objets qui tournent, reçoivent la lumière et se brisent</a></strong>
      <br />
      <sub>Une seule peinture devient 32 faces et un tas de morceaux.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/ways.webp" alt="Le même jeune forgeron au foulard rouge, huit fois en cercle, marchant dans huit directions à la fois, pendant qu'une lampe fait le tour" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md">Huit directions</a></strong>
      <br />
      <sub>De petits personnages pour les cartes vues de dessus, debout et en marche.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/painter-grass.webp" alt="La peintre poursuit une loutre dans les hautes herbes qui s'écartent devant elle, près de bottes de foin, de lupins et d'un arbre où est coincé un cerf-volant" width="400" />
      <br />
      <strong><a href="./docs/playable-games.md">Des cartes vivantes et des jeux jouables</a></strong>
      <br />
      <sub>Batailles HD-2D, jeux à défilement latéral avec une vraie profondeur, cartes avec vent, eau et lanternes. Chacun est un seul fichier HTML.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/v040/aria-in-scene.gif" alt="Aria court sur une prairie générée, s'arrête pour un coup d'épée puis repart en courant" width="400" />
      <br />
      <strong><a href="./docs/sprite-sets.md">Toute une série à partir d'une seule image</a></strong>
      <br />
      <sub>Vous approuvez une image ; les actions idle, marche, course, attaque, saut et blessure suivent, un clip chacune. HD ou pixel.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/pixel-v07/cast.gif" alt="Un gardien de sanctuaire au katana, une épéiste vagabonde, Forge Bot avec son marteau et un esprit tanuki au chapeau de paille se tiennent sur un champ de bataille au coucher du soleil et attendent" width="400" />
      <br />
      <strong><a href="./docs/pixel-styles.md">De vrais pixels à partir d'images IA</a></strong>
      <br />
      <sub>De vrais sprites 1x sur une seule grille, dans le style d'une image que vous aimez.</sub>
    </td>
  </tr>
</table>

Aussi : des [cartes](./docs/maps.md) avec collisions pour Tiled, Godot 4 et LDtk, ainsi que des icônes, des objets et des effets.

## Comment demander

Remplacez le contenu des crochets par votre univers ; l'agent demande ce qui manque.

```text
Use $generate2dsprite to make a master still of [who] for a 2D [kind of game], side view, facing
right. Show me three takes. Then use $video2dsprite to turn the one I approve into idle, run,
attack and hurt, and export it for Godot.
```

```text
Use $generate2dsprite on my finished sprite hero.png and let the image model design an attack
from key drawings, no video clip: [what happens, from the wind-up to the way back to standing,
and what each hand does]. Show me the six key drawings before you go on.
```

```text
Use $generate2dsprite to make [two or three things] that turn, take light and break, in the
manner of style.png, as my game sees them from above at a slant.
```

```text
Use $generate2dmap to make a living map from above that I can walk through in the browser: [a
place], [when], made of [two or three materials]. Only there one finds [three things].
```

```text
Use $generate2dmap to make an HD-2D boss battle I can play in the browser: [who] against [what],
in [where and when]. [Which parts of it] can break off, and then it fights in another way. First
show me four manners to choose from.
```

[Plus de prompts →](./docs/prompts.md)

## Comment ça marche

1. **Vous dites ce que vous voulez.** L'agent demande ce qui manque et planifie taille, vue et mouvement.
2. **Un AI le dessine**, celui que vous avez déjà. Vous approuvez la première image avant que tout le reste soit construit.
3. **Les outils mesurent et réparent** : fond, grille de pixels, taille, couleurs, timing, pieds qui ne doivent pas glisser. Seul le mauvais dessin est repeint.
4. **Vous obtenez des fichiers pour votre moteur** : images PNG et planches avec timing, Aseprite, Godot 4, WebM et MP4 pour le web, Tiled et LDtk pour les cartes, une page HTML à jouer pour les pages jouables.

Trois choses à savoir. Regardez les mains et les visages vous-même : les outils ne savent pas les juger. Les pages jouables sont des pages web, pas des projets de moteur, et n'ont été essayées que dans Chrome et Edge sur un PC Windows. Ce qui est prouvé, et ce qui ne l'est pas, figure dans les [limites connues](./docs/known-limitations.md).

## Jeux réalisés avec

Les trois du haut sont les nôtres : une bataille de boss HD-2D, un jeu à défilement latéral dans une rue portuaire pluvieuse, et une carte vivante avec une petite histoire ([comment ils ont été faits](./docs/playable-games.md)). Les vôtres ne leur ressembleront pas, car ASF n'a [pas de style propre](./docs/playable-games.md#your-world-not-ours).

<p align="center">
  <a href="./docs/showcase.md"><img src="./src/which-ai/earlier.webp" alt="Trois réalisations antérieures : une mage renarde entre des rochers de lave, une carte de tower defense traversée par une rivière, un petit groupe face à un dragon de glace dans un château en ruine" width="820" /></a>
  <br />
  <a href="./docs/showcase.md">Jeux et réalisations antérieurs →</a>
</p>

## Toutes les pages

| Page | Contenu |
|---|---|
| [Quel AI avez-vous ?](./docs/which-ai.md) | Toutes les comparaisons, avec chiffres et points faibles |
| [Des mouvements à partir de mots, des objets qui tournent, huit directions](./docs/moves-things-directions.md) | Nouveau dans la v1.1 |
| [D'un héros à un jeu jouable](./docs/playable-games.md) | Nouveau dans la v1.0 : batailles HD-2D, jeux à défilement latéral, cartes vivantes |
| [Styles de pixels](./docs/pixel-styles.md) | Vrais pixels (v0.7), pixel looks (v0.6), hibit et ses effets (v0.5) |
| [Une seule image, toute une série d'actions](./docs/sprite-sets.md) | La méthode par clips (v0.4), pas à pas, et les exports moteur |
| [Cartes](./docs/maps.md) | Types de cartes, vérifications, exports |
| [Routes, fournisseurs et clés API](./docs/routes-and-keys.md) | Quels modèles d'image et de vidéo sont utilisés, dans quel ordre ; clés ; dépenses |
| [Installation, skills, outils, exigences](./docs/tools.md) | Tout ce qui est inclus |
| [Prompts suggérés](./docs/prompts.md) | À copier |
| [Jeux et réalisations des versions précédentes](./docs/showcase.md) | Prototypes, planches d'effets, art dessiné par code |
| [Tests en direct](./docs/validation-2026-12-27.md), [plus anciens](./docs/validation-2026-10-06.md), [limites connues](./docs/known-limitations.md) | Ce qui a été essayé et ce qui ne l'a pas été |

## Licence et crédits

**Licence :** MIT, voir [LICENSE](./LICENSE). Elle couvre le code et la documentation de ce dépôt, pas ce que vous générez avec : les images et vidéos d'un modèle d'IA relèvent des conditions de ce fournisseur. Ne calquez pas et ne demandez pas dans un prompt des personnages ou des personnes que vous ne possédez pas.

**Tiers :** la route optionnelle d'effets pixel exécute [pixelfx](https://github.com/patch-gg/pixelfx) de Patch, un projet MIT distinct que vous clonez vous-même ; il n'est pas inclus ici. Chaque rendu écrit un `CREDITS.txt` : gardez-le avec les images et créditez pixelfx dans votre jeu. pixelfx crédite à son tour Sprite Fusion's pixel-art VFX de Hugo Duprez (MIT) et Hollow Crown de rehan-remade (MIT). Les effets de nos images hibit sont crédités dans [CREDITS-pixelfx.txt](./src/hibit/CREDITS-pixelfx.txt). Tous les détails : [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).

## Évolution des étoiles

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Graphique de l'évolution des étoiles" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>
