# Fabriquer un effet VST3 depuis le studio SCMixer

## Renforcer une basse avec LowEnd Boost

Insérez [LowEnd Boost](LowEnd%20Boost/model.json) sur une piste stéréo. L’ancien [LowEnd](LowEnd/model.json) reste disponible pour les projets qui utilisent le profil Tight Kick. Ce profil accentue l’attaque et atténue les notes tenues.

1. Lancez une boucle avec la basse ou la grosse caisse. Si le signal frôle déjà 0 dBFS, réduisez le niveau **avant** le plugin de 6 à 9 dB.
2. Balayez **Frequency** de 30 à 200 Hz. Essayez 50 Hz pour le sous-grave, 80 Hz pour le poids de la basse ou 110 Hz pour son corps.
3. Ajustez **Boost** de 0 à +12 dB. Le réglage initial ajoute 6 dB à 80 Hz si le niveau le permet. Revenez à 0 dB pour comparer.
4. Montez **Focus** pour cibler une note, baissez-le pour élargir le renfort. Le facteur Q va de 0,5 à 4 et démarre à 1,4.

Le filtre en cloche renforce les fréquences présentes dans la piste. La protection mesure les deux canaux et réduit uniquement le renfort ajouté si une crête menace de dépasser 0,98 en amplitude. Elle maintient la réduction pendant 50 ms puis la relâche progressivement. Elle ne corrige ni un signal déjà saturé ni les crêtes interéchantillons. Sur un mix très fort, elle peut rendre le renfort presque inaudible.

## LowEnd Extended

Le modèle [LowEnd Extended](LowEnd%20Extended/model.json) reprend le Low End Faust
de SC-DSP #12 avec huit paramètres et le profil Deep Bass existant. Punch et
Sustain vont de −36 à +36 dB, le seuil de −72 à 0 dB et le ratio de 1:1 à
100:1. La réduction de compression n'est plus plafonnée à 12 dB. La sortie
flottante n'est pas protégée ni écrêtée ; le réglage de niveau reste manuel.
Il s'agit d'une identité VST3 distincte, car les anciens états normalisés
n'ont pas les mêmes domaines physiques. Les anciens LowEnd et LowEnd Boost
restent inchangés et conservent leur révision de source dans le workflow.
Le modèle Extended utilise le même générateur et moteur Faust ; aucun code
de traitement n'est ajouté dans Builder. Le test hôte vérifie les domaines
publiés et le dépassement de 0 dBFS via l'automation aux trois fréquences,
puis le Validator officiel est exécuté comme pour tout autre modèle.

## LowEnd Boost Extended

[LowEnd Boost Extended](LowEnd%20Boost%20Extended/model.json) reprend la même cloche Faust stéréo sans calcul de protection, depuis SC-DSP #13. Frequency 20–500 Hz, Boost 0–36 dB et Focus 0,5–4 ; valeurs initiales 80 Hz, +6 dB, Q 1,4. Aucun gain caché ni plafond de sortie : les crêtes flottantes peuvent dépasser 0 dBFS. Le voyant CLIP de la maquette avertit sur la sortie, sans changer le signal. Les trois modèles historiques gardent leurs identités et leurs révisions. Le banc hôte vérifie les domaines physiques et le gain maximal automatisé à 44,1/48/96 kHz, puis le Validator officiel est exécuté.

## Nommage

Une définition exportée suffit. Le dossier reprend exactement le nom du modèle. Choisir un nom stable de 1 à 60 caractères, commençant par une lettre ou un chiffre ASCII. Les espaces internes, tirets et caractères de soulignement sont autorisés. Les noms de périphériques Windows sont réservés.

## Depuis le studio

1. Dans **Presets → Éditeur de chaîne VST3**, nommer le circuit et choisir une base vide ou une copie. Créer les transits et relier l’entrée hôte aux transits puis à la sortie. Vérifier les destinations pour éviter de conserver involontairement un chemin direct en parallèle. Ajouter les effets dans les transits et y régler leurs paramètres et modulations. Dans **Studio graphique**, placer les commandes et enregistrer la maquette. Les valeurs de départ restent celles de la chaîne.
2. Dans Exporter, vérifier le dépôt et la branche. Pour conserver un modèle confidentiel, utiliser une copie privée. Le jeton du studio doit pouvoir lancer les Actions.
3. Choisir **Déposer ou mettre à jour le modèle et compiler le VST3**. La définition est transmise par la même compression que les portables. La limite du studio est de 60 000 caractères compressés et encodés. Builder limite la décompression à 8 Mio.
4. Suivre la demande dans les Actions du dépôt. Le job de fabrication ne peut que lire le dépôt. Après validation, le job de sauvegarde écrit uniquement `vst/<nom>/model.json` avec le jeton du workflow. Une branche protégée ou modifiée entre-temps peut refuser le dépôt. Aucun push forcé. Vérifier le résultat des deux jobs.
5. Extraire le dossier complet `<nom>.vst3` de l’artefact Windows x64 dans le dossier VST3 de l’hôte et relancer son analyse. Ouvrir l’éditeur du plugin pour retrouver la maquette de l’atelier. Conserver le sous-dossier `Contents/x86_64-win/Studio` avec son exécutable et ses bibliothèques Qt.

### Signal de commande

Le circuit VST3 possède une entrée et une sortie principales stéréo. L’insertion du compresseur à clé externe ou la modulation Faust par enveloppe déclare une entrée auxiliaire stéréo. Dans le séquenceur, activer le sidechain du plugin et lui envoyer la piste de commande. Les canaux gauche et droit restent distincts. Un bus absent ou inactif fournit du silence. Les modèles historiques gardent leurs largeurs initiales, y compris les clés mono.

Pour les entrées et sorties physiques, choisir **Éditeur de chaîne Standalone** dès la création. Cette cible utilise le même éditeur et son propre workflow de fabrication.

### Éditeur Windows

Chaque vue VST3 héberge une surface SCMixer dans une fenêtre enfant de 900 × 600 pixels. Un processus Qt distinct par vue permet de garder les bibliothèques graphiques hors du processus audio. Un hôte qui interdit les processus enfants peut utiliser sa propre liste de paramètres. La cible Linux conserve l’éditeur générique.

Les réglages passent par les ParamID existants. L’ouverture et le rappel d’une session appliquent les valeurs du contrôleur. La maquette conserve les onglets, les couleurs et les commandes définis dans l’atelier. Chaque traitement inséré dont l’état est modifiable dans la maquette dispose d’un interrupteur **Actif / Contourné**. Le DAW expose la commande correspondante sous `N Stage bypass`, où N identifie l’opération dans le graphe exporté. La valeur 0 active le traitement et 1 le contourne. Une commande figée dans l’atelier conserve l’état du modèle. Le bypass global de l’hôte reste indépendant. Les faders des branches parallèles utilisent les gains du sommateur (0 à 4, unité à 1). Chaque branche conserve son propre identifiant. Le voyant CLIP mémorise une crête d’échantillon ≥ 0 dBFS, même lorsque plusieurs observations arrivent ensemble. Il ne limite pas le signal. Les vumètres reçoivent les mesures de sortie et les points intermédiaires choisis dans la maquette. En contournement global, la sortie mesure le signal direct et les étages non exécutés reçoivent du silence.

### Compatibilité des sessions

Le générateur conserve les identifiants des paramètres existants et ajoute les interrupteurs après le bypass global. Chaque nouvel identifiant dépend de l’identifiant stable de l’étape. Les événements suivent les positions d’échantillons du DAW et le fondu de l’exécuteur Faust commun. Les états v1 restent lisibles avec le même circuit. À leur chargement, les interrupteurs reprennent les valeurs du modèle. Les états v2 contenant des interrupteurs nécessitent le nouveau plugin. Conserver un nouveau nom pour les circuits incompatibles, notamment si l’ensemble des commandes exposées change.

### Vérifications bloquantes de chaque fabrication Windows

Le [contrat Data Exchange de VST 3.7.9](https://github.com/steinbergmedia/vst3_pluginterfaces/blob/master/vst/ivstdataexchange.h) sépare le traitement audio de la restitution graphique. Le processeur ouvre la file à l’activation et la ferme à la désactivation. Le contrôleur demande la remise des mesures sur le thread principal. En l’absence de cette API chez l’hôte, le SDK Steinberg assure le transport par IMessage. Une file pleine peut perdre une mesure graphique. Elle ne doit ni modifier le rendu ni faire attendre le processeur.

| Essai | Défaut recherché |
| --- | --- |
| `steinberg_validator` | Échec de la suite officielle sur le bundle produit |
| `stage_bypass` | Automatisation des interrupteurs, rendu aux changements d’état, rappel v1 et v2 |
| `host_render` | Écart de rendu, automation, état ou contournement |
| `studio_bindings` | Commande sans liaison ou observation qui renvoie un geste |
| `studio_window` | Perte de mesure via IMessage, geste incorrect ou échec de réouverture |
| `studio_data_exchange` | Perte de mesure sur la file VST3 native |
| `studio_meter_points` | Crête perdue entre blocs, mauvais canal, point ou retour au silence à 44,1, 48 et 96 kHz |

Les deux essais de fenêtre vérifient la sortie effective du modèle puis un signal direct de crête 0,5 (−6,02 dBFS) après réouverture. Le rythme de publication est proche de 15 Hz. La sonde commune travaille par fenêtres de 64 échantillons, avec un historique de niveau de 400 ms arrondi au bloc le plus proche. Les coefficients des filtres suivent la fréquence de l’hôte. La révision de `Probe.h` figure dans la provenance, indépendamment de la révision du graphe des modèles historiques.

Avant publication, ouvrir deux instances dans le DAW, modifier une commande sur la première, vérifier l’indépendance de la seconde, lire une automation, enregistrer puis rouvrir le projet et comparer les valeurs. Fermer puis rouvrir l’éditeur pendant la lecture. Vérifier la mise à l’échelle de l’écran utilisé.

## Depuis un fichier

Exporter le JSON avec une version du studio qui inclut `hostContent`. Pour une ancienne définition, rouvrir le modèle source et refaire l’export. Ajouter le fichier dans `vst/<nom>/model.json`. Un push touchant ces fichiers vérifie les modèles du dépôt. Pour recompiler un seul modèle, lancer [Studio VST3 Windows x64](../.github/workflows/vst3.yml) avec le nom exact du dossier et laisser les autres champs vides. Aucun commit dans ce cas.

Le générateur vérifie le contrat HostContent, le catalogue, les valeurs et la maquette. Il recalcule le graphe avec la révision SCMixer épinglée et exige sa correspondance avec celui du fichier. Les dépendances proviennent du workflow. Le modèle ne sélectionne aucun dépôt source. La cible VST3 utilise le graphe Faust commun, le SDK Steinberg, les bus hôte mono ou stéréo et, si demandé, une entrée auxiliaire mono. Le nom détermine les identités VST3, la clé de chaque réglage détermine son ParamID. Utiliser un nouveau nom pour un circuit incompatible avec les anciennes sessions.

Le processeur annonce le format float32. Il refuse les fréquences fractionnaires car l’interface Faust attend un entier. L’automation applique les valeurs aux offsets fournis. Le test de rendu compare les sorties à la référence commune à 44,1, 48 et 96 kHz et vérifie le bypass et le rappel d’état. Le Validator du SDK vérifie le bundle final. L’artefact contient le rapport, les empreintes et le modèle. La validation en DAW reste distincte.

## Essai local sous Linux

Utiliser les révisions SDK (avec sous-modules), SCMixer et FaustCollision du workflow. Installer les dépendances du moteur avec npm ci dans engine. Fournir tools.json au format de windows.py avec les chemins absolus sclang, faust, include et lib. Depuis la racine Builder, dans un répertoire de génération neuf, exécuter les commandes suivantes.

```sh
python3 generator/test_stage.py
python3 generator/generate.py LowEnd --scmixer ../SCMixer --fc ../fc --tools tools.json --out generated
cmake -S generator -B build -DGENERATED="$PWD/generated" -DSDK="$PWD/../vst3sdk" -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 2
ctest --test-dir build --no-tests=error --verbose --output-log validator.txt
```

Le [prototype historique Warm Channel](mix3-warm-channel/README.md) garde son [workflow JUCE séparé](../.github/workflows/warm-channel.yml).

## Préparer une release Windows x64

Dans Actions sur `main`, lancer **Studio VST3 Windows x64** avec un dossier enregistré (par exemple `LowEnd`) et laisser `model` vide. Pour le prototype JUCE, lancer **Warm Channel JUCE Windows x64**. Cocher **Créer un brouillon** et saisir la version de distribution de cet effet, par exemple `1.0.0`. La version de distribution ne modifie pas les identifiants du plugin ni sa version interne.

Après réussite des tests, le workflow vérifie le ZIP, la provenance et le binaire, puis prépare un brouillon sous `vst3/<effet>/v<version>` avec l’installeur `*.Setup.exe`, le ZIP original (sources, bundle et copie de l’installeur) et `SHA256SUMS.txt`. La CI installe l’effet, simule la perte du binaire, réinstalle, compare chaque fichier au bundle testé et désinstalle le plugin. Les espaces du nom sont codés `_s` et les soulignements sont doublés. Chaque effet a ses propres versions. Un tag ou brouillon existant bloque la création sans écrasement.

L’installeur Inno Setup requiert les droits administrateur. Fermer le DAW, vérifier les sommes SHA-256 puis lancer le fichier `*.Setup.exe` non signé. Il installe le redistribuable Microsoft Visual C++ x64 si nécessaire et le bundle complet dans `C:\Program Files\Common Files\VST3\<effet>.vst3`. Relancer l’analyse des plugins. Une nouvelle version du même effet utilise la même entrée dans **Paramètres → Applications → Applications installées**. La désinstallation retire uniquement cet effet, en conservant le redistribuable partagé.

Dans **Releases**, ouvrir le brouillon, essayer l’installeur et vérifier le rendu, l’automation et le rappel de session dans le DAW avant toute publication manuelle. Les essais ordinaires et les envois directs du studio ne créent aucune release.
