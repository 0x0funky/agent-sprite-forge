# Agent Sprite Forge

Langues : [English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Français](./README.fr.md)

> Résumé en français, tenu à jour avec le README anglais. En cas de différence, la [version anglaise](./README.md) fait foi.

<p align="center">
  <img src="./src/banner.png" alt="Bannière Agent Sprite Forge" width="900" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
</p>

<p align="center">
  <strong>Des skills d'agent qui transforment une demande en art 2D pour jeux : personnages, mouvements, cartes, et des jeux entiers jouables dans le navigateur.</strong>
  <br />
  Pour Claude Code, Codex, Grok et Antigravity. <a href="#un-seul-abonnement-ia-suffit">Un seul abonnement IA suffit</a>, et aucune clé API n'est nécessaire.
</p>

<p align="center">
  <a href="#un-seul-abonnement-ia-suffit">Quelle IA ?</a> ·
  <a href="#démarrage-rapide">Démarrage rapide</a> ·
  <a href="#ce-que-ça-fabrique">Ce que ça fabrique</a> ·
  <a href="#quoi-demander">Quoi demander</a> ·
  <a href="#jeux-réalisés-avec">Jeux</a> ·
  <a href="#toutes-les-pages">Toutes les pages</a> ·
  <a href="./CHANGELOG.md">Journal des changements</a>
</p>

<p align="center">
  <img src="./src/playable/giant.webp" alt="Une épéiste renarde envoie trois feux de renard sur un géant fait d'une lanterne de pierre ; son bras se brise avec le pilier qu'il tenait, alors il crache du feu bleu à la place, et elle saute par-dessus et contre-attaque" width="410" />
  <img src="./src/playable/street.webp" alt="Un garçon coursier en ciré jaune court le long d'une rue de port une nuit de pluie et combat des grenouilles et un fantôme lanterne avec son parapluie, devant une maison de thé et une boutique à auvent rayé" width="410" />
  <br />
  <img src="./src/playable/painter-day.webp" alt="Une petite peintre au chapeau de paille et au grand pinceau traverse un pont de bois sous une cascade, peint un chemin dans une prairie et entre dans de hautes herbes qui s'écartent devant elle" width="410" />
  <img src="./src/playable/painter-night.webp" alt="Dans une forêt sombre, la peintre dessine de la lumière au pied de fleurs lanternes ; elles s'ouvrent et brillent, et les couleurs reviennent autour d'elles" width="410" />
  <br />
  ▶ Films : <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">les nouveautés de la v1.1 (75 s)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">ce que chaque IA sait faire (66 s)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">les trois jeux ci-dessus (1 min 43 s)</a>
</p>

<p align="center">
  <strong>Vous le voulez sans l'installation ?</strong> Nous réfléchissons à une version navigateur : décrivez un personnage, récupérez-le avec tous ses mouvements. <a href="https://asf.suixu.ai/?from=readme-fr"><strong>Vous l'utiliseriez ? 3 questions →</strong></a>
  <br />
  <strong>Vous utilisez ASF dans votre produit ?</strong> Nous pouvons l'adapter et le maintenir pour vous. <a href="https://x.com/0x0funky"><strong>Parlez-nous sur X</strong></a> ou écrivez à <a href="mailto:hello@suixu.ai"><strong>hello@suixu.ai</strong></a>.
</p>

## Un seul abonnement IA suffit

Codex, Grok ou Antigravity peuvent chacun le faire seuls. Claude Code dirige très bien mais ne sait pas peindre, il lui en faut donc un des trois à côté.

Ici, quatre configurations ont reçu le même sprite terminé et la même demande, un coup de pied sauté. Elles n'avaient que les guides d'ASF pour s'appuyer :

<p align="center">
  <img src="./src/which-ai/fighters.webp" alt="Une combattante à la longue tresse turquoise saute et casse un poteau de paille d'un coup de pied, quatre fois de suite : par Codex, par Grok, par Claude avec Codex, et par Claude avec Codex et Grok ; d'abord à vitesse de jeu, puis lentement" width="820" />
</p>

| Vous avez | Qui fait quoi | Ce coup de pied et cette course ont pris |
|---|---|---|
| **Codex** | Il dirige et il peint. | 6 images, 13 minutes |
| **Grok** | Il dirige, et son modèle vidéo la fait bouger. | 3 clips, 22 minutes |
| **Claude Code + Codex** | Claude dirige, Codex peint. | 12 images, 101 minutes |
| **Claude Code + Codex + Grok**<br />notre choix | Un clip Grok montre le mouvement, Codex peint chaque dessin, Claude dirige et vérifie. | 13 images et 2 clips, 65 minutes |
| **Antigravity** | Il dirige et il peint. Nous l'avons essayé sur [un autre personnage](./docs/which-ai.md#the-same-robot). | 2 images, 23 minutes ; puis son quota d'images s'est épuisé |

Une phrase suffit aussi. Chacune de ces deux loutres, sprite et coup, a été faite par une seule IA à partir de *« A stout otter lumberjack in a checked shirt with a big axe, true pixel art for a side-view action game: standing and breathing, and one heavy blow with the axe. »*

<p align="center">
  <img src="./src/which-ai/otters.webp" alt="Deux loutres bûcheronnes en chemise à carreaux fendent une bûche à la hache : celle de Codex est massive et porte une casquette jaune, celle de Grok est fine et tête nue" width="820" />
  <br />
  <sub>Codex : 5 images, 13 minutes. Grok : 6 images et un clip, 30 minutes.</sub>
</p>

<sub>Un essai chacun, donc ceci montre ce que chaque configuration sait faire et n'est pas un classement. La scène, les poteaux et les bûches, la lumière, les effets de coup et le ralenti ont été ajoutés par nous.</sub>

**Pour utiliser notre choix**, connectez-vous aux CLI Codex et Grok sur le même ordinateur et dites ceci dans Claude Code :

```text
Use $video2dsprite and $generate2dsprite on my finished sprite hero.png: [the move, from the
wind-up to the way back to standing]. Take the movement from a Grok clip, then have Codex paint
every drawing clean on the sprite's own dots. Show me the frames you chose before you paint.
```

[Ce que chaque IA sait et ne sait pas faire, comment notre choix fonctionne, et chaque essai avec ses points faibles (en anglais) →](./docs/which-ai.md)

## Démarrage rapide

**1. Installez.** Dans Claude Code, comme plugin :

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

**3. Seulement pour certaines choses :** les clips demandent [ffmpeg](https://ffmpeg.org/) 5.1 ou plus récent ; les combats HD-2D et les jeux de plateforme à défilement latéral demandent [Blender](https://www.blender.org/download/) 4.2 ou plus récent (gratuit). [Toutes les exigences](./docs/tools.md#requirements) (en anglais)

<a id="new-in-v11-moves-from-words-things-that-turn-eight-directions"></a>

## Ce que ça fabrique

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/fox.webp" alt="Une épéiste aux cheveux blancs et aux oreilles de renard s'accroupit sur une passerelle de bois dans une bambouseraie sous la pleine lune, saute et abat son épée ; puis le même saut encore, plus lentement" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md#how-a-move-is-painted">Des mouvements à partir de mots</a></strong>
      <br />
      <sub>Dites ce qui se passe ; le modèle d'image conçoit les dessins clés et ce qui se trouve entre eux. Aucun clip vidéo, aucun squelette.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/motion/things.webp" alt="Un chariot de nourriture à auvent rayé et un puits au toit rouge tournent sur une place pavée pendant qu'une lampe les entoure ; tous deux éclatent en morceaux et se reforment" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md#how-a-thing-is-made">Des objets qui tournent, prennent la lumière et se brisent</a></strong>
      <br />
      <sub>Une peinture devient 32 côtés et un tas de morceaux.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/ways.webp" alt="Le même jeune forgeron au foulard rouge huit fois en anneau, marchant dans huit directions à la fois, pendant qu'une lampe tourne parmi eux" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md">Huit directions</a></strong>
      <br />
      <sub>Petits personnages pour les cartes vues du dessus, debout et en marche.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/painter-grass.webp" alt="La peintre chasse une loutre dans de hautes herbes qui s'écartent devant elle, devant des balles de foin, des lupins et un arbre avec un cerf-volant accroché" width="400" />
      <br />
      <strong><a href="./docs/playable-games.md">Des cartes vivantes et des jeux jouables</a></strong>
      <br />
      <sub>Combats HD-2D, défilements latéraux avec une vraie profondeur, cartes avec vent, eau et lampes. Chacun est un seul fichier HTML.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/v040/aria-in-scene.gif" alt="Aria court dans une prairie générée, s'arrête pour un coup d'estoc et repart en courant" width="400" />
      <br />
      <strong><a href="./docs/sprite-sets.md">Un ensemble entier à partir d'une seule image</a></strong>
      <br />
      <sub>Vous approuvez une image ; attente, marche, course, attaque, saut et blessure suivent, un clip chacun. HD ou pixel.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/pixel-v07/cast.gif" alt="Une gardienne de sanctuaire au katana, une épéiste errante, Forge Bot avec son marteau et un esprit tanuki au chapeau de paille se tiennent sur un champ de bataille au coucher du soleil et attendent : leurs corps montent et descendent d'un pixel pendant que cheveux, rubans, antenne et queue se balancent" width="400" />
      <br />
      <strong><a href="./docs/pixel-styles.md">De vrais pixels à partir d'images IA</a></strong>
      <br />
      <sub>De vrais sprites 1x sur une seule grille, dans le style d'une image que vous aimez.</sub>
    </td>
  </tr>
</table>

Aussi : des [cartes](./docs/maps.md) avec collision pour Tiled, Godot 4 et LDtk, et des icônes, accessoires et effets.

## Quoi demander

Remplissez les crochets avec votre propre monde ; l'agent demande ce qui manque.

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

1. **Vous dites ce que vous voulez.** L'agent demande ce qui manque et planifie la taille, la vue et le mouvement.
2. **Une IA le dessine**, celle que vous avez déjà. Vous approuvez la première image avant que quoi que ce soit soit construit dessus.
3. **Les outils mesurent et réparent** : fond, grille de pixels, taille, couleurs, timing, pieds qui ne doivent pas glisser. Seul le mauvais dessin est repeint.
4. **Vous obtenez des fichiers pour votre moteur** : images et planches PNG avec timing, Aseprite, Godot 4, WebM et MP4 pour le web, Tiled et LDtk pour les cartes, un fichier HTML pour une page jouable.

Trois choses à savoir. Regardez vous-même les mains et les visages : les outils ne peuvent pas les juger. Les pages jouables sont des pages web, pas des projets de moteur, et ont été essayées dans Chrome et Edge sur un seul PC Windows. Et ce qui est prouvé, et ce qui ne l'est pas, se trouve dans les [limitations connues](./docs/known-limitations.md) (en anglais).

## Jeux réalisés avec

Les trois en haut sont les nôtres : un combat de boss HD-2D, un défilement latéral dans une rue de port un soir de pluie, et une carte vivante avec une petite histoire ([comment ils ont été faits](./docs/playable-games.md)). Les vôtres ne leur ressembleront pas, parce qu'ASF n'a [aucun style propre](./docs/playable-games.md#your-world-not-ours).

<p align="center">
  <a href="./docs/showcase.md"><img src="./src/which-ai/earlier.webp" alt="Trois pièces plus anciennes : un mage renard entre des rochers de lave incandescents, une carte de tower defense avec une rivière, un petit groupe face à un dragon de glace dans un château en ruines" width="820" /></a>
  <br />
  <a href="./docs/showcase.md">Jeux et pièces des versions précédentes →</a>
</p>

## Toutes les pages

| Page | Ce qu'elle contient |
|---|---|
| [Which AI do you have?](./docs/which-ai.md) | Toutes les comparaisons, avec chiffres et points faibles (en anglais à partir d'ici) |
| [Moves from words, things that turn, eight directions](./docs/moves-things-directions.md) | Nouveau dans la v1.1 |
| [From one hero to a playable game](./docs/playable-games.md) | Nouveau dans la v1.0 : combats HD-2D, défilements latéraux, cartes vivantes |
| [Pixel styles](./docs/pixel-styles.md) | Vrais pixels (v0.7), styles pixel (v0.6), hibit et ses effets (v0.5) |
| [One still, a whole set of actions](./docs/sprite-sets.md) | La voie par clips (v0.4), pas à pas, et les exports moteur |
| [Maps](./docs/maps.md) | Types de cartes, vérifications, exports |
| [Routes, providers and API keys](./docs/routes-and-keys.md) | Quels modèles d'image et de vidéo sont utilisés, dans quel ordre ; clés ; dépenses |
| [Install, skills, tools, requirements](./docs/tools.md) | Tout ce qu'il y a dans la boîte |
| [Suggested prompts](./docs/prompts.md) | À copier |
| [Games and pieces from earlier releases](./docs/showcase.md) | Prototypes, planches d'effets, art dessiné par code |
| [Live tests](./docs/validation-2026-12-27.md), [older ones](./docs/validation-2026-10-06.md), [known limitations](./docs/known-limitations.md) | Ce qui a été essayé et ce qui ne l'a pas été |

## Licence et crédits

**Licence :** MIT, voir [LICENSE](./LICENSE). Elle couvre le code et la documentation de ce dépôt, pas ce que vous générez avec : les images et vidéos d'un modèle IA sont soumises aux conditions de ce fournisseur. Ne décalquez pas et ne demandez pas par prompt des personnages ou des personnes qui ne vous appartiennent pas.

**Tiers :** la voie facultative d'effets pixel exécute [pixelfx](https://github.com/patch-gg/pixelfx) par Patch, un projet MIT séparé que vous clonez vous-même ; il n'est pas inclus ici. Chaque rendu écrit un `CREDITS.txt` : gardez-le avec les images et créditez pixelfx dans votre jeu. pixelfx crédite à son tour les VFX pixel art de Sprite Fusion par Hugo Duprez (MIT) et Hollow Crown par rehan-remade (MIT). Les effets de nos images hibit sont crédités dans [CREDITS-pixelfx.txt](./src/hibit/CREDITS-pixelfx.txt). Tous les détails : [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).

## Historique des étoiles

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Graphique de l'historique des étoiles" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>
