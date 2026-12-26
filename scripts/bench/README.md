# Mesurer un portable Windows

Dans **Actions → SCMixer Builder · Benchmark Windows → Run workflow**, choisissez `main`. Gardez `portable/warm4/v2.0.0-build.27` pour reproduire le premier essai ou collez le tag d’une autre release compatible du dépôt. Le job lit le ZIP publié et compare son SHA-256 à celui de GitHub. Il ne modifie ni le modèle, ni le logiciel distribué, ni la release.

Consultez le résumé puis téléchargez **benchmark-windows**. Les lignes des fichiers x64.txt, fma.txt et avx2.txt sont les durées successives en microsecondes. Le rapport JSON conserve le processeur, le compilateur du banc, les révisions, les empreintes des entrées, les cinq mesures de rendu et les statistiques des blocs. Pour comparer deux essais, contrôlez d’abord le ZIP, la version du banc et le CPU. Les machines virtuelles GitHub peuvent changer d’hôte.

## Ce qui est mesuré

Le signal d’entrée est un bruit pseudo-aléatoire déterministe, graine 42, en PCM 16 bits, répété toutes les secondes. Le modèle garde ses réglages d’origine. Chaque essai traite dix secondes à 48 kHz, soit 7 500 blocs de 64 échantillons. Le banc refuse les sorties muettes ou non finies. Il ne vérifie pas la fidélité acoustique des deux moteurs.

- **SuperCollider** est le moteur à regarder en premier pour warm4 avec MIDI ou OSC. Le banc reprend le montage de `player.scd`, le plan et les SynthDefs livrés. Une copie de travail transforme les commandes de démarrage en partition OSC hors ligne pour `scsynth -N`. Après un rendu de chauffe, cinq rendus chronométrés incluent démarrage, fichiers et extinction, avec une fin de 20 ms pour libérer les nœuds. Le second scénario retire les sondes de niveau et de spectre pour estimer leur coût. Le rapport temps écoulé / durée audio indique le débit de rendu. Une valeur de 30 % signifie trois secondes de calcul et d’entrées-sorties pour dix secondes de son. Elle ne donne aucune garantie pour chaque bloc.
- **DLL natives**. Un petit programme de mesure compilé par MinGW charge directement les DLL du ZIP et appelle `Audio::process`. Il conserve les sondes internes et simule la consommation des mesures. Chaque essai commence avec un moteur neuf et une seconde de chauffe. Seul l’appel de traitement est chronométré. Le P99 est la durée sous laquelle se trouvent 99 % des appels. La colonne des dépassements compte les appels de plus de 1 333,33 µs. Les modes SIMD non pris en charge sont omis. Les deux protocoles ont des périmètres différents, évitez de comparer directement leurs pourcentages.

## Limites

Ce protocole vise les portables avec entrées et sorties audio, compatibles avec les sources embarquées du build 27. Il ne simule ni les lecteurs de fichiers, ni l’affichage Qt, ni les gestes MIDI/OSC. Un succès indique que les mesures ont abouti, même si des blocs ont dépassé leur budget. La validation en concert nécessite des mesures avec le pilote, les tampons, la charge graphique et les contrôleurs réels. Pour isoler les décrochages, il faudrait mesurer les échéances et les erreurs du moteur actif avec une instrumentation dédiée. Aucune instrumentation n’est ajoutée aux versions distribuées.

## Rejouer localement sous Windows x64

Depuis un clone propre de Builder, utilisez Python 3.12 et MinGW-w64 avec `g++` dans le PATH. Déposez le ZIP de confiance sous `portable.zip` et extrayez-le dans `portable` à la racine du clone. Vérifiez que `portable/build.json` existe, puis lancez `python scripts/bench/run.py`. Utilisez un répertoire neuf à chaque mesure pour éviter de réutiliser les fichiers de travail. Les résultats se trouvent dans `results/`. Le benchmark exécute des binaires et des scripts du ZIP. Utilisez uniquement des releases de confiance.

## Identifier le coût des sondes de warm4

Pour les applications SuperCollider de la révision `791ff16` avec la sonde de référence, le benchmark ajoute cinq variantes au rendu normal et au rendu sans sondes. Elles s’exécutent sur des copies de travail, à signal et réglages constants.

| Variante | Mesures conservées |
|---|---|
| `lanes` | Fins de couloirs, soit mixxx, Master et Cue dans warm4 |
| `outputs` | Sorties Master et Cue uniquement dans warm4 |
| `no_true_peak` | Toutes les sondes, sans estimation de crête inter-échantillons |
| `levels` | Toutes les sondes, sans filtres de spectre, sonie ni crête inter-échantillons |
| `display` | Toutes les sondes et leurs spectres, sans sonie ni crête inter-échantillons |

Chaque gain est calculé par rapport au rendu complet. Pour isoler les filtres de spectre, comparez `levels` à `display`. Chaque répétition parcourt toutes les variantes en alternant l’ordre de passage. Un écart faible peut venir de la machine virtuelle.

Dans cette révision, le spectre et les vumètres de la console utilisent les 31 bandes, la crête d’échantillon et les niveaux gauche et droit. Le test compare ces 34 valeurs et la cadence de mise à jour des deux définitions instrumentées sur 1 500 blocs stéréo. Il vérifie aussi les empreintes des dix premières secondes de chaque rendu. Les valeurs de sonie et de crête inter-échantillons sont volontairement indisponibles dans `display`. Le message de sonie est supprimé. Ne transposez pas cette modification à une autre interface qui exploiterait ces données.

Si ces contrôles passent, le dossier **essai** de l’artefact contient la définition `display`, sa source et une notice pour l’essayer dans une deuxième extraction du même ZIP. Seule la définition de sonde de cette copie change. Le logiciel peut partager ses réglages locaux avec l’original. Ne lancez qu’une version à la fois. Le benchmark ne modifie ni la compilation Windows ni les releases.
