# Brief design : Accès aux soins aux États-Unis (SAÉ dataviz 501)

## 1. Esthétique
Famille visuelle : **éditorial data-journalisme**.
Mots-clés d'ambiance : grand article de presse en ligne, titres forts, texte qui raconte,
graphiques intégrés au fil de la lecture, sobriété crédible, chiffres mis en scène.

## 2. Références
Bibliothèque d'inspiration (http://100.91.187.18:8091). Ce qu'on retient :

- **Red Bulletin — Tenerife, Adventure Island** : un titre qui devient décor ; une carte
  illustrée sert de sommaire cliquable (ici : la carte des États comme navigation).
- **Primero** : manifeste qui se révèle mot par mot au défilement, deux graisses dans la
  même phrase (mots importants en gras), calme, un bleu cobalt, du grain.
- **Next Art AI** : interface blanche et légère, le contenu (ici les graphiques) fait le
  travail visuel, un seul accent vif réservé à l'interface.

## 3. Intention
- Objectif de la page : montrer qui, aux États-Unis, reste à l'écart des soins (couverture,
  renoncement pour raison de coût, suivi médical), selon l'État et le milieu social.
- Cible : **tout le monde**. Double niveau de lecture : récit guidé et sans jargon pour le
  grand public ; profondeur pour le jury SAÉ et les curieux (filtres, tableaux, méthodologie,
  API).
- Action attendue : lire l'accroche, puis explorer la carte des États et les inégalités.
- Ton des textes : journalistique, factuel, phrases courtes, chiffres arrondis et sourcés.

## 4. Garde-fous
Toujours :
- **Graphiques prioritaires** : la décoration ne passe jamais devant la lisibilité ; couleurs
  de données validées (skill dataviz), fond calme derrière les graphiques ; l'accent
  d'interface n'est jamais une couleur de données.
- **Mode clair et sombre** conçus tous les deux (couleurs choisies, pas d'inversion
  automatique).
- **Accessibilité AA** : contrastes, navigation au clavier, tableau de données sous chaque
  graphique, `prefers-reduced-motion` respecté.
- Données réelles (BRFSS 2024, pondérées), source citée.

Jamais :
- Les interdits communs de `~/.claude/design-genius/templates/guardrails.md` (Inter, Roboto,
  Arial par défaut, dégradés violet/bleu, grilles de cartes identiques, emojis en icônes, hero
  centré générique, ombres floues et verre dépoli systématiques, textes creux, animations
  gratuites).
- Graphique décoratif sans valeur lisible, double axe, arc-en-ciel.

## Stack
- [x] **Django** (gabarits existants de l'app `soins`) : la SAÉ impose une application web
  en Python. Astro et Next.js écartés.
- Prototypes de l'entonnoir dans `design-lab/` (HTML statique, hors build et hors image Docker).
