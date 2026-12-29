# SCMixer-Builder

Compilez une application audio autonome Windows x64 à partir d’un modèle [SCMixer](https://github.com/timox/SCMixer). Le [workflow manuel](.github/workflows/portable.yml) récupère les sources, construit l’application et vérifie le ZIP dans le dépôt où vous le lancez. Par défaut, le ZIP reste dans les artefacts Actions. Pour le distribuer, [préparez un brouillon](#publier-un-portable-dans-github-releases).

**Ce dépôt modèle est public.** Les utilisateurs GitHub connectés peuvent télécharger ses artefacts, y compris les réglages, la maquette et les sources. Créez une copie privée avant de transmettre un modèle confidentiel.

## Effets VST3 du studio

Le [workflow VST3 Windows x64](.github/workflows/vst3.yml) fabrique les effets depuis les définitions `vst/<nom>/model.json`. Voir le [guide du studio](vst/README.md) et [LowEnd Boost pour renforcer le grave](vst/README.md#renforcer-une-basse-avec-lowend-boost).

Pour créer un brouillon avec l’installeur Windows, le ZIP et leurs sommes SHA-256, suivre la [procédure de release VST3](vst/README.md#préparer-une-release-windows-x64).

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
2. Laissez les champs texte vides pour utiliser le [modèle de référence à quatre platines](https://github.com/timox/SCMixer/blob/9d7e24ea853058b441c73db7a2023dd9267c5c81/experiments/qt-faust/portable/default-model.json) avec sorties Master et Cue. Cochez le test audio pour contrôler les sondes et la réponse du fader avec un signal synthétique.
3. Lancez le workflow. Attendez la réussite de la vérification finale, puis téléchargez le ZIP dans **Artifacts**. Extrayez tout le dossier et lancez le fichier EXE. Gardez les DLL à ses côtés.

Le test automatique ne vérifie pas votre interface audio physique. Commencez à faible volume et comparez le rendu avec SCMixer.

## MIDI, OSC, fichiers audio et maquettes à onglets

MIDI et OSC commandent le moteur Faust sans changer de moteur audio. Les lecteurs de fichiers sont exécutés par le composant FAUST commun. Le lecteur Link Audio du Studio réutilise ce lecteur et Signalsmith ; le générateur SCMixer prépare uniquement ses dépendances épinglées nécessaires. Dans un dépôt privé, chaque ZIP conservé compte dans le quota de stockage GitHub Actions, y compris pour un lot.

L’option **Se présenter comme un périphérique MIDI** ajoute un dossier `midi/` à garder lui aussi à côté de l’EXE. Elle demande Windows 11 avec Windows MIDI Services sur l’ordinateur qui joue. Un fichier audio se choisit dans le portable : il n’est ni envoyé à la compilation ni placé dans le ZIP.

La compilation accepte aussi les commandes Mix et Volume de sortie placées sur un onglet. Pour profiter de l’optimisation des bandes traitées par paires, recompilez votre export existant.

## Lecteur de fichiers Link Audio

Configurer une source fichier Link dans SCMixer puis placer sa brique dans la bibliothèque du Design Studio. Le modèle envoyé à Builder conserve ce choix ; le fichier audio reste choisi sur le poste qui joue et n’est pas envoyé au workflow.

Le portable utilise une session Link partagée et démarre en Follower. Publier l’audio et publier une grille corrigée sont des actions explicites ; choisir Leader seul n’impose pas le tempo. Les commandes de lecture et d’arrêt Link agissent sur la session partagée. La grille se règle manuellement dans FAUST et peut être figée ; aucune détection automatique ni correction continue de phase n’est annoncée.

Le procédé reste celui de SCMixer : Builder sélectionne une révision exacte puis appelle son générateur. Le ZIP contient les notices et la provenance des dépendances effectivement compilées. Les copies privées anciennes doivent reprendre le workflow compatible ; aucun repli sur un autre lecteur ou moteur n’est effectué.

## Créer son dépôt privé

1. Ouvrez [Use this template → Create a new repository](https://github.com/timox/SCMixer-Builder/generate). Sélectionnez votre compte, nommez le dépôt et choisissez **Private**.
2. Vérifiez le badge **Private**, les collaborateurs et la présence de `.github/workflows/portable.yml` sur la branche par défaut.
3. Vérifiez que GitHub Actions est autorisé et consultez votre quota de minutes Windows. Faites un premier essai avec les quatre platines. Aucun secret de dépôt supplémentaire n’est requis.

Chaque copie est indépendante. GitHub ne synchronise pas automatiquement les prochaines mises à jour du modèle. Pour mettre à jour une ancienne copie, reprenez ensemble [.github/workflows/portable.yml](.github/workflows/portable.yml), [scripts/models.py](scripts/models.py), [scripts/benchmark_results.py](scripts/benchmark_results.py), [scripts/release.py](scripts/release.py) et [models/README.md](models/README.md) depuis la même révision de Builder. Conservez vos dossiers de modèles et vos adaptations locales.

## Compiler depuis l’éditeur de SCMixer

Dans une version équipée des [réglages GitHub](https://github.com/timox/SCMixer/blob/38fb2d5693c69429eb22ddc243d9b6156b52c34e/docs/preparer-une-maquette-portable.md#renseigner-le-jeton-github), enregistrez le circuit et la maquette.

1. Créez un jeton GitHub à grain fin limité à votre dépôt privé avec **Actions → Read and write**.
2. Sous **Exporter → Réglages GitHub…**, indiquez votre dépôt (`votre-compte/SCMixer-Builder`), la branche et le jeton. Gardez le jeton sur votre ordinateur. Ne le placez jamais dans un champ du workflow ou dans Git.
3. Vérifiez la destination et choisissez **Exporter → Lancer la compilation Windows**. L’éditeur transmet le modèle directement au workflow sans l’ajouter à Git.
4. Suivez la demande dans **Exporter → Ouvrir la compilation Windows**. Après extraction du ZIP, **Associer un build…** permet de charger `build.json` dans le modèle d’origine si ses révisions correspondent.

Par défaut, SCMixer cible `timox/SCMixer-Builder` sur `main`. Créer une copie de ce dépôt ne change aucun réglage de SCMixer. Les artefacts expirent selon la durée de conservation de GitHub Actions.

## Publier un portable dans GitHub Releases

1. Dans **Actions → SCMixer Builder · Windows x64 → Run workflow**, gardez la branche **main**.
2. Cochez **Créer un brouillon de release**. Si vous avez un seul modèle dans `models/`, laissez les champs texte vides. Sinon, indiquez le nom du dossier dans `model_name`. Cliquez sur **Run workflow**.
3. Après la compilation, ouvrez **Releases** dans votre dépôt et modifiez le brouillon. Vérifiez le ZIP, les notes et les droits de diffusion. Cliquez sur **Publish release** quand vous êtes prêt.

Le brouillon reprend la version de l’EXE, le ZIP complet testé sur Windows et le fichier de contrôle SHA-256. Le tag proposé est `portable/<nom>/v<version>`. Une version existante ne sera jamais remplacée. Sur un dépôt public, la release publiée permet de télécharger le ZIP sans compte GitHub. Les artefacts Actions restent visibles selon les droits du dépôt, même si la release est encore en brouillon.

Laissez la case décochée pour les essais, les envois directs depuis SCMixer, la référence et les lots `all`. Sur une branche autre que `main`, la case permet de simuler la préparation sans créer de brouillon. Seul le job de création du brouillon sur `main` dispose de `contents: write`. La publication finale reste manuelle. Le jeton utilisé par SCMixer garde ses droits actuels.

## Contrat et provenance

Le workflow accepte `workflow_dispatch` sur la branche choisie et déclenche le banc Faust sur les modifications de `models/<nom>/model.json` poussées sur `main`. Les étapes de sélection et de compilation lisent le dépôt ; le job de résultats écrit les deux fichiers de mesure sur `main`.

| Entrée | Rôle |
|---|---|
| `model` | Export SCMixer validé avec les références du modèle et de la maquette, en JSON ou au format compressé `scmixer.gz64:`. Laissez vide pour lire un dossier ou utiliser le modèle de référence. |
| `model_name` | Dossier, `all`, ou nom facultatif du programme si le JSON est fourni. |
| `draft` | Prépare un brouillon pour un modèle enregistré. Désactivé par défaut. |
| `adaptive` | Essai des spectres à la demande sur un dossier SuperCollider, sans publication. |
| `verify_audio` | Active le test audio optionnel. |
| `benchmark_faust_options` | Lance le banc des options Faust sur un dossier ou `all`. |
| `benchmark_cpu` | CPU du banc des options Faust : FMA (défaut), x64 ou AVX2. |
| `request` | Identifiant de suivi affiché dans Actions. Laissez-le vide pour un essai manuel. |

Le ZIP contient `model.json` (graphe et interface compilés), `build.json` (version, empreinte du modèle, commit de SCMixer et numéro d’exécution) et `provenance.json` (dépôts et commits de SCMixer et du workflow Builder, dossier sélectionné le cas échéant). Conservez l’export original pour recompiler le modèle.

La variable `SCMIXER_SHA` du workflow fixe la [révision de SCMixer](https://github.com/timox/SCMixer/commit/38fb2d5693c69429eb22ddc243d9b6156b52c34e). Avant de la mettre à jour, vérifiez la compatibilité du générateur avec les exports et retestez la référence, un dossier, le lot `all` et l’envoi direct avec et sans MIDI/OSC.

## Mesurer les performances

### Options de compilation par modèle

Ajouter ou modifier un `model.json` sous `models/` sur `main` déclenche le banc pour ce modèle. Le rapport `benchmark-report.json` et les options `compile-options.json` sont écrits dans son dossier. Pour reprendre la mesure manuellement, cocher `benchmark_faust_options` et sélectionner le modèle et le profil CPU. Une compilation ordinaire d'un dossier lit automatiquement son `compile-options.json` : les options Faust et C++ sélectionnées pour Windows x64 FMA sont appliquées, une seule DLL audio est compilée et les options réellement exécutées figurent dans le manifeste du ZIP. `benchmark_audio` continue à comparer les trois DLL indépendamment du choix du modèle. Voir [le fonctionnement du banc](models/README.md#banc-de-test-faust-et-options-par-modèle).

### Mesures du moteur complet

Dans **Actions → SCMixer Builder · Windows x64**, sélectionner un dossier ou `all`,
cocher **benchmark_audio**, sans `draft` ni `adaptive`. Laisser le nom vide pour le
modèle de référence. La campagne utilise explicitement SCMixer
`875413f3e0a0f22132c13ae30827d15cf8192557` (banc de la PR #265), sans modifier
la révision des compilations ordinaires. Chaque modèle produit son propre résultat ;
un modèle exécuté en SuperCollider est refusé avec la cause, sans substitution ni
désactivation de ses contrôles. Les autres jobs continuent.

Les ZIP des modèles compatibles contiennent `compile-options.json` et
`benchmark-audio-{x64,fma,avx2}.json`. Le résumé affiche les durées des sous-blocs
de 64 trames, y compris les sondes du moteur réel, mais ni ASIO ni les transitions
numériques inter-profils. Conserver les rapports bruts et les empreintes avant
toute proposition de profil. Cette campagne compare les options C++ existantes ;
elle n'est pas une exploration des options Faust (-vec, -lv, -vs, -mcd) ni une
sélection des options Faust.

### Banc historique de releases

Dans **Actions → SCMixer Builder · Benchmark Windows**, lancez le test sur le ZIP publié de `warm4` ou indiquez un autre tag compatible. Le [protocole de mesure](scripts/bench/README.md) distingue le rendu SuperCollider avec et sans sondes et les durées par bloc des DLL natives. Les résultats sont disponibles dans le résumé et l’artefact **benchmark-windows**.

Pour essayer la suspension des spectres, ouvrez **Actions → SCMixer Builder · Windows x64**, indiquez `warm4`, cochez **Essai sans publication** et laissez le brouillon décoché. Le ZIP `-essai` contient la console avec suspension des spectres et son rapport dans `benchmark/`. Extrayez-le dans un dossier distinct. Le détail des mesures figure dans le [protocole](scripts/bench/README.md#spectres-des-onglets).
