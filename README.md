# SCMixer-Builder

Compilez une application audio autonome Windows x64 à partir d’un modèle [SCMixer](https://github.com/timox/SCMixer). Le [workflow manuel](.github/workflows/portable.yml) récupère les sources, construit l’application et vérifie le ZIP dans le dépôt où vous le lancez. Il ne crée ni release ni brouillon.

**Ce dépôt modèle est public.** Les utilisateurs GitHub connectés peuvent télécharger ses artefacts, y compris les réglages, la maquette et les sources. Créez une copie privée avant de transmettre un modèle confidentiel.

## Compiler depuis un dossier

Déposez un export SCMixer sous [models/](models/README.md), par exemple `models/Mix4/model.json`. Le commit conserve la définition sans lancer de compilation. Pour compiler, ouvrez **Actions → SCMixer Builder · Windows x64 → Run workflow** sur la branche qui contient le fichier.

| Champ `model_name` | Champ `model` | Résultat |
|---|---|---|
| `Mix4` | vide | Compile `models/Mix4/model.json` et nomme l’application Mix4 |
| `all` | vide | Produit un ZIP par dossier, avec trois compilations simultanées au maximum |
| vide | vide | Compile le modèle de référence à quatre platines |
| facultatif | JSON fourni par SCMixer | Compile directement le JSON reçu, même si un dossier porte le même nom |

Le nom d’un dossier doit correspondre exactement. Un dossier inconnu ou une bibliothèque vide pour `all` provoque une erreur. Les échecs de compilation d’un modèle ne bloquent pas les autres modèles du lot. Les archives expirent selon la rétention Actions.

## Essayer les quatre platines

1. Dans votre dépôt, ouvrez **Actions → SCMixer Builder · Windows x64 → Run workflow**.
2. Laissez les champs texte vides pour utiliser le [modèle de référence à quatre platines](https://github.com/timox/SCMixer/blob/a938a1897f33013fbf7cf41271c2ff669b907cd7/experiments/qt-faust/portable/default-model.json) avec sorties Master et Cue. Cochez le test audio pour contrôler les sondes et la réponse du fader avec un signal synthétique.
3. Lancez le workflow. Attendez la réussite de la vérification finale, puis téléchargez le ZIP dans **Artifacts**. Extrayez tout le dossier et lancez le fichier EXE. Gardez les DLL à ses côtés.

La compilation est expérimentale. Le test automatique ne vérifie pas votre interface audio physique. Commencez à faible volume et comparez le rendu avec SCMixer.

## MIDI, OSC et maquettes à onglets

Si vous activez MIDI ou OSC, SuperCollider exécute le modèle. Extrayez tout le ZIP et gardez le dossier `supercollider/` à côté de l’EXE. Le ZIP passe alors d’environ 26 Mo à 155 Mo. Dans un dépôt privé, chaque ZIP conservé compte dans le quota de stockage GitHub Actions, y compris pour un lot.

La compilation accepte aussi les commandes Mix et Volume de sortie placées sur un onglet. Pour profiter de l’optimisation des bandes traitées par paires, recompilez votre export existant.

## Créer son dépôt privé

1. Ouvrez [Use this template → Create a new repository](https://github.com/timox/SCMixer-Builder/generate). Sélectionnez votre compte, nommez le dépôt et choisissez **Private**.
2. Vérifiez le badge **Private**, les collaborateurs et la présence de `.github/workflows/portable.yml` sur la branche par défaut.
3. Vérifiez que GitHub Actions est autorisé et consultez votre quota de minutes Windows. Faites un premier essai avec les quatre platines. Aucun secret de dépôt supplémentaire n’est requis.

Chaque copie est indépendante. GitHub ne synchronise pas automatiquement les prochaines mises à jour du modèle. Pour mettre à jour une ancienne copie, reprenez ensemble [.github/workflows/portable.yml](.github/workflows/portable.yml), [scripts/models.py](scripts/models.py) et [models/README.md](models/README.md) depuis la même révision de Builder. Conservez vos dossiers de modèles et vos adaptations locales.

## Compiler depuis l’éditeur de SCMixer

Dans une version équipée des [réglages GitHub](https://github.com/timox/SCMixer/blob/a938a1897f33013fbf7cf41271c2ff669b907cd7/docs/preparer-une-maquette-portable.md#renseigner-le-jeton-github), enregistrez le circuit et la maquette.

1. Créez un jeton GitHub à grain fin limité à votre dépôt privé avec **Actions → Read and write**.
2. Sous **Exporter → Réglages GitHub…**, indiquez votre dépôt (`votre-compte/SCMixer-Builder`), la branche et le jeton. Gardez le jeton sur votre ordinateur. Ne le placez jamais dans un champ du workflow ou dans Git.
3. Vérifiez la destination et choisissez **Exporter → Lancer la compilation Windows**. L’éditeur transmet le modèle directement au workflow sans l’ajouter à Git.
4. Suivez la demande dans **Exporter → Ouvrir la compilation Windows**. Après extraction du ZIP, **Associer un build…** permet de charger `build.json` dans le modèle d’origine si ses révisions correspondent.

Par défaut, SCMixer cible `timox/SCMixer` sur `main`. Créer une copie de ce dépôt ne change aucun réglage de SCMixer. Les artefacts expirent selon la durée de conservation de GitHub Actions.

## Publier un portable dans GitHub Releases

La [liste des releases officielles](https://github.com/timox/SCMixer-Builder/releases) donne accès aux versions publiées après expiration des artefacts Actions. Dans un dépôt public, chacun peut télécharger le ZIP. Dans une copie privée, l’accès reste limité aux personnes autorisées.

1. Enregistrez l’export dans `models/<nom>/model.json` sur `main`. Vérifiez que vous pouvez distribuer le modèle, ses ressources et les sources. Tout fichier poussé dans un dépôt public est déjà visible dans Git.
2. Sur `main`, lancez **SCMixer Builder · Windows x64** avec le dossier dans `model_name` et le champ `model` vide. Attendez la réussite du test Windows. Dans l’URL `actions/runs/…`, relevez l’identifiant numérique de l’exécution, différent du numéro de build.
3. Lancez **Actions → SCMixer Builder · Publier un portable → Run workflow** sur `main`. Indiquez cet identifiant dans `run_id`, le dossier dans `folder` et la version du modèle dans `version` (par exemple `1.0.0`). Laissez `confirmation` vide. Cette simulation ne crée ni tag ni release.
4. Consultez le résumé, vérifiez le dépôt, sa visibilité et le contenu du ZIP. Extrayez-le, testez le programme et contrôlez les droits de diffusion et l’absence de données privées. La simulation d’une compilation de branche est possible, mais seule une compilation de la même révision de `main` donne une confirmation publiable.
5. Relancez le même workflow avec les mêmes valeurs et recopiez toute la ligne de confirmation du résumé. Elle lie le dépôt, sa visibilité, le tag et l’empreinte du ZIP. Seul le job final possède `contents: write`. Réservez l’accès en écriture au dépôt aux mainteneurs de confiance et protégez `main` et les tags `portable/**` selon vos règles.
6. Contrôlez le téléchargement depuis **Releases**. Sur un dépôt public, vérifiez-le aussi sans connexion. Comparez le SHA-256 du ZIP au fichier `.sha256` et testez une extraction neuve.

Le tag `portable/<nom>/v<version>` remplace les espaces du nom par des traits de soulignement. La version de distribution du modèle est indépendante de la version interne de l’EXE. Le ZIP transféré est celui de la compilation, sans recompilation. Il contient l’EXE, ses DLL, les manifestes, les sources et, si nécessaire, SuperCollider. Une compilation directe depuis l’éditeur, la référence sans dossier ou un lot de plusieurs ZIP ne sont pas publiables. Recompilez le dossier seul si l’artefact a expiré ou si `main` a changé.

Un tag existant bloque la publication. Si GitHub interrompt le transfert après création du tag, inspectez le tag et les éventuels fichiers ou brouillons dans Releases avant de reprendre. Le workflow ne remplace ni ne supprime une version existante.

Pour ajouter cette fonction à une copie déjà équipée du mode dossier, reprenez ensemble [release.yml](.github/workflows/release.yml), [release.py](scripts/release.py) et [ses tests](scripts/test_release.py). Le jeton utilisé par SCMixer garde ses droits actuels.

## Contrat et provenance

Le workflow de compilation accepte uniquement `workflow_dispatch` sur la branche choisie. Il s’exécute avec la permission `contents: read`.

| Entrée | Rôle |
|---|---|
| `model` | Export SCMixer validé avec les références du modèle et de la maquette, en JSON ou au format compressé `scmixer.gz64:`. Laissez vide pour lire un dossier ou utiliser le modèle de référence. |
| `model_name` | Dossier, `all`, ou nom facultatif du programme si le JSON est fourni. |
| `verify_audio` | Active le test audio optionnel. |
| `request` | Identifiant de suivi affiché dans Actions. Laissez-le vide pour un essai manuel. |

Le ZIP contient `model.json` (graphe et interface compilés), `build.json` (version, empreinte du modèle, commit de SCMixer et numéro d’exécution) et `provenance.json` (dépôts et commits de SCMixer et du workflow Builder, dossier sélectionné le cas échéant). Conservez l’export original pour recompiler le modèle.

La variable `SCMIXER_SHA` du workflow fixe la [révision de SCMixer](https://github.com/timox/SCMixer/commit/a938a1897f33013fbf7cf41271c2ff669b907cd7). Avant de la mettre à jour, vérifiez la compatibilité du générateur avec les exports et retestez la référence, un dossier, le lot `all` et l’envoi direct avec et sans MIDI/OSC.
