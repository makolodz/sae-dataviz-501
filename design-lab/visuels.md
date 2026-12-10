# Étape 3 : pistes de visuels (variante B3 « Carte et fiche »)

Le visuel se place **derrière le titre « SANS ASSURANCE » uniquement**, jamais derrière la
carte ni la fiche (garde-fou : les graphiques passent avant la décoration). Tester dans
`variantes/b3-carte-fiche.html` avec le sélecteur « Visuel » en bas à droite, ou
`?visuel=1|2|3` dans l'adresse.

## Piste 1 : courbes de niveau (dessinée par code)
Lignes topographiques fines, encre marine à 16 %, centrées à droite du titre et effacées
vers le bas. Lien avec l'idée d'atlas ; aucune image à charger ; s'adapte au mode sombre.

## Piste 2 : vagues gravées (dessinée par code)
Trente-quatre lignes ondulées superposées, façon gravure, sous le titre. Écho direct aux
ornements de vagues de la référence Red Bulletin. Aucune image à charger.

## Piste 3 : photo documentaire (à générer ou à sourcer)
Bandeau photo pleine largeur derrière le titre, passé en bichromie marine et crème pour
rester dans la palette. Le titre passe en crème par-dessus. Emplacement provisoire en place.

Prompts prêts à l'emploi (générateur d'images) :

1. « Documentary photograph, empty waiting room of a small rural health clinic in Texas,
   rows of plastic chairs, fluorescent light, late afternoon, shot on 35mm film, soft grain,
   muted colors, no people, no text, wide 21:9 composition with empty space on the left »
2. « Documentary photograph, pharmacy counter seen from the customer side, a price sign
   out of focus, hand holding a prescription bag, shallow depth of field, 35mm film grain,
   natural light, no readable text, no logos, wide 21:9 »
3. « Aerial documentary photograph of a two-lane road crossing dry plains toward a distant
   small town with a water tower, American Southwest, golden hour, film grain, wide 21:9,
   generous negative space in the upper half »

Traitement à appliquer : bichromie (ombres `#10213f`, hautes lumières `#f3eee3`), grain
léger, contraste réduit pour que le titre reste lisible (contraste AA du titre à vérifier).

Pour une vraie photo plutôt qu'une image générée : banques sous licence libre (Unsplash,
Pexels) avec les mots-clés « rural clinic waiting room », « pharmacy counter », « Texas
highway » ; noter l'auteur et la licence dans la page Méthodologie.

## Retenu : piste 3, photo sourcée
- Photo : salle d'attente d'une clinique, vide. Auteur **smallbox**, Unsplash
  (https://unsplash.com/fr/photos/fauteuils-rembourres-marron-et-blanc-FFA8yd4OynY),
  Licence Unsplash. Fichier `img/salle-attente.jpg` (2400 × 1800, 602 Ko). Crédit à reprendre
  dans la page Méthodologie.
- Bichromie par filtre SVG : mode clair `#0b1830` → `#53668f` (titre crème, contraste ≥ 4,95:1) ;
  mode sombre `#adb7c7` → `#f3eee3` (titre marine, contraste ≥ 8,9:1).
- Recadrage panoramique centré sur les chaises (`object-position: 78% 80%`).
- À l'intégration : version allégée (WebP ~1600 px de large).

## Recommandation initiale
Piste 1 ou 2 : aucune image à charger, nettes à toutes les tailles, cohérentes avec
l'idée d'atlas, et sans risque de photo « illustrative » qui ferait croire à un cas réel.
La piste 3 ajoute de l'émotion mais demande une image sourcée et un traitement soigné.
