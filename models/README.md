# Modèles à compiler

Enregistrez le circuit et la maquette dans SCMixer puis choisissez **Exporter → Exporter le JSON…**. Renommez cet export `model.json`. Le fichier homonyme extrait d’un ZIP compilé utilise un autre format.

Pour les quatre platines, déposez par exemple le fichier sous `models/Mix4/model.json`. Sur GitHub, depuis la racine du dépôt, choisissez **Add file → Create new file**, saisissez le chemin complet, collez le JSON et validez le commit. Dans un dépôt public, le modèle et ses versions successives sont publics. Pour un modèle confidentiel, utilisez une copie privée.

Dans **Actions → SCMixer Builder · Windows x64 → Run workflow**, choisissez la branche, laissez `model` vide et indiquez `Mix4` dans `model_name`. Pour compiler tous les dossiers, indiquez `all`. Attendez la vérification finale avant de récupérer chaque ZIP sous **Artifacts**.

Chaque dossier directement sous `models/` doit contenir son propre `model.json`. Respectez la casse. Utilisez de 1 à 60 caractères ASCII, commencez par une lettre ou un chiffre et limitez les séparateurs aux espaces et tirets. Évitez les espaces finaux et les noms réservés sous Windows. Le nom `all` est réservé. Les espaces et tirets consécutifs donnent un seul tiret dans le nom du ZIP. Donnez des noms distincts même après cette conversion.

Le dépôt d’un fichier ne lance aucune compilation. Pour la référence, laissez les champs vides et la case de brouillon décochée. Pour [préparer une release](../README.md#publier-un-portable-dans-github-releases), cochez cette case sur `main`. Si un seul dossier existe, il sera sélectionné automatiquement.

## Comparer les options de compilation Faust

Dans le même workflow, cochez `benchmark_faust_options` et indiquez un dossier ou `all` dans `model_name`. Laissez `model` vide et `draft`, `adaptive` et `verify_audio` décochés. Cette recherche utilise la révision expérimentale explicite du compilateur SCMixer, sans modifier la révision de fabrication normale. Elle ne produit ni standalone, ni ZIP de distribution, ni brouillon de release.

Téléchargez l'artefact `faust-options-<dossier>-windows-x64-experiment` de chaque modèle : il contient le rapport d'expérimentation et le journal identifiant les deux dépôts. Les mesures comparent des candidats Faust avec les mêmes DSP du graphe, sur le runner Windows x64, profil FMA explicite et trois mesures par candidat. Pour les modèles actuellement joués par SuperCollider, il s'agit d'une mesure expérimentale du graphe Faust, non du standalone distribué. Un modèle fichier tel que Fileplayer n'a pas d'entrée physique pour ce banc : le rapport de refus est conservé et le job échoue sans substituer une source audio. Les autres jobs poursuivent leur propre mesure.

Les mesures ne choisissent pas automatiquement le profil de production. Une qualification numérique, matérielle et des transitions reste nécessaire avant de déclarer les options utilisables dans un standalone. Le rapport distingue les candidats mesurés et refusés ; aucun résultat n'atteste l'absence de décrochage ASIO/PipeWire.
