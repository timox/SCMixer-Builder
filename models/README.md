# Modèles à compiler

Enregistrez le circuit et la maquette dans SCMixer puis choisissez **Exporter → Exporter le JSON…**. Renommez cet export `model.json`. Le fichier homonyme extrait d’un ZIP compilé utilise un autre format.

Pour les quatre platines, déposez par exemple le fichier sous `models/Mix4/model.json`. Sur GitHub, depuis la racine du dépôt, choisissez **Add file → Create new file**, saisissez le chemin complet, collez le JSON et validez le commit. Dans un dépôt public, le modèle et ses versions successives sont publics. Pour un modèle confidentiel, utilisez une copie privée.

Dans **Actions → SCMixer Builder · Windows x64 → Run workflow**, choisissez la branche, laissez `model` vide et indiquez `Mix4` dans `model_name`. Pour compiler tous les dossiers, indiquez `all`. Attendez la vérification finale avant de récupérer chaque ZIP sous **Artifacts**.

Chaque dossier directement sous `models/` doit contenir son propre `model.json`. Respectez la casse. Utilisez de 1 à 60 caractères ASCII, commencez par une lettre ou un chiffre et limitez les séparateurs aux espaces et tirets. Évitez les espaces finaux et les noms réservés sous Windows. Le nom `all` est réservé. Les espaces et tirets consécutifs donnent un seul tiret dans le nom du ZIP. Donnez des noms distincts même après cette conversion.

Le dépôt ou la modification d’un fichier `models/<nom>/model.json` sur `main` lance automatiquement le banc Faust pour ce modèle uniquement. Le dépôt des résultats ne déclenche pas de nouveau banc. Pour la référence, laissez les champs vides et la case de brouillon décochée. Pour [préparer une release](../README.md#publier-un-portable-dans-github-releases), cochez cette case sur `main`. Si un seul dossier existe, il sera sélectionné automatiquement.

## Banc de test Faust et options par modèle

- Ajouter ou modifier `models/<nom>/model.json` sur `main` : le workflow compare les options Faust sur le modèle modifié, sans compiler le standalone.
- Pour demander une nouvelle mesure : **Actions → SCMixer Builder · Windows x64 → Run workflow**, cocher `benchmark_faust_options`, saisir le nom du dossier ou `all`. Laisser `model` vide et les autres modes décochés.
- Le banc compare cinq variantes scalaires sur Windows x64 (FMA par défaut ; le champ manuel `benchmark_cpu` permet aussi x64 générique ou AVX2), à 48 kHz, blocs de 64 échantillons, trois essais pour chacun des deux scénarios. Le classement existant privilégie les dépassements de budget, puis le P99 et le temps moyen. La comparaison numérique est faite par le banc lui-même.

Chaque modèle reçoit deux fichiers :

- `benchmark-report.json` : conditions, chronologie des essais, classements, empreintes et lien de la campagne ; les mesures brutes restent dans l'artefact Actions.
- `compile-options.json` : options Faust et C++ effectivement utilisées par le candidat arrivé en tête, par cible, version des compilateurs et lien aux mesures. Un graphe refusé ou un résultat incomplet n'a pas d'options retenues (valeur `null`).

Sur `main`, la CI écrit directement ces deux fichiers dans le dossier du modèle par un commit Git normal. Le job ne modifie pas `model.json` et ne publie pas de release. Si la branche a avancé et que Git refuse le push, le job s'arrête avec son erreur ; les fichiers restent dans l'artefact. Sur une autre branche, les deux fichiers sont disponibles dans l'artefact. Pour un modèle inchangé, les résultats des autres cibles restent dans les fichiers ; pour un modèle modifié, ceux d'une ancienne définition ne sont pas repris.

Les identités des fichiers générés correspondent au JSON avec fins de ligne LF (Git peut matérialiser CRLF sous Windows) ; le rapport conserve également l'empreinte exacte des octets lus par le banc. MIDI et OSC sont des commandes du graphe Faust ; le banc mesure le calcul audio sans sondes ni pilote. Les anciens rapports conservent leurs métadonnées d'origine. Le banc et la compilation de modèle utilisent la même révision SCMixer. Fileplayer est refusé tant que le banc ne peut pas fournir son signal fichier. Aucune source n'est remplacée. Les rapports indiquent les mesures réalisées, pas un comportement du périphérique audio.
