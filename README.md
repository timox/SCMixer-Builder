# SCMixer-Builder

Compilez une application audio autonome Windows x64 à partir d’un modèle [SCMixer](https://github.com/timox/SCMixer). Le [workflow manuel](.github/workflows/portable.yml) récupère les sources, construit l’application et vérifie le ZIP dans le dépôt où vous le lancez. Il ne crée ni release ni brouillon.

**Ce dépôt modèle est public.** Les utilisateurs GitHub connectés peuvent télécharger ses artefacts, y compris les réglages, la maquette et les sources. Créez une copie privée avant de transmettre un modèle confidentiel.

## Essayer les quatre platines

1. Dans votre dépôt, ouvrez **Actions → SCMixer Builder · Windows x64 → Run workflow**.
2. Laissez les champs texte vides pour utiliser le [modèle de référence à quatre platines](https://github.com/timox/SCMixer/blob/3d485a0ce7e34e0db0aa6841d4ef59ce6b424192/experiments/qt-faust/portable/default-model.json) avec sorties Master et Cue. Cochez le test audio pour contrôler les sondes et la réponse du fader avec un signal synthétique.
3. Lancez le workflow. Attendez la réussite de la vérification finale, puis téléchargez le ZIP dans **Artifacts**. Extrayez tout le dossier et lancez le fichier EXE. Gardez les DLL à ses côtés.

La compilation est expérimentale. Le test automatique ne vérifie pas votre interface audio physique. Commencez à faible volume et comparez le rendu avec SCMixer.

## Créer son dépôt privé

1. Ouvrez [Use this template → Create a new repository](https://github.com/timox/SCMixer-Builder/generate). Sélectionnez votre compte, nommez le dépôt et choisissez **Private**.
2. Vérifiez le badge **Private**, les collaborateurs et la présence de `.github/workflows/portable.yml` sur la branche par défaut. Si votre copie est antérieure à l’ajout du workflow, copiez-y ce fichier manuellement.
3. Vérifiez que GitHub Actions est autorisé et consultez votre quota de minutes Windows. Faites un premier essai avec les quatre platines. Aucun secret de dépôt supplémentaire n’est requis.

Chaque copie est indépendante. GitHub ne synchronise pas automatiquement les prochaines mises à jour du modèle.

## Compiler depuis l’éditeur de SCMixer

Dans une version équipée des [réglages GitHub](https://github.com/timox/SCMixer/blob/3d485a0ce7e34e0db0aa6841d4ef59ce6b424192/docs/preparer-une-maquette-portable.md#renseigner-le-jeton-github), enregistrez le circuit et la maquette.

1. Créez un jeton GitHub à grain fin limité à votre dépôt privé avec **Actions → Read and write**.
2. Sous **Exporter → Réglages GitHub…**, indiquez votre dépôt (`votre-compte/SCMixer-Builder`), la branche et le jeton. Gardez le jeton sur votre ordinateur. Ne le placez jamais dans un champ du workflow ou dans Git.
3. Vérifiez la destination et choisissez **Exporter → Lancer la compilation Windows**. L’éditeur transmet le modèle directement au workflow sans l’ajouter à Git.
4. Suivez la demande dans **Exporter → Ouvrir la compilation Windows**. Après extraction du ZIP, **Associer un build…** permet de charger `build.json` dans le modèle d’origine si ses révisions correspondent.

Créer une copie de ce dépôt ne change aucun réglage de SCMixer. Les artefacts expirent selon la durée de conservation de GitHub Actions.

## Contrat et provenance

Le workflow accepte uniquement `workflow_dispatch` sur la branche choisie. Il s’exécute avec la permission `contents: read`.

| Entrée | Rôle |
|---|---|
| `model` | Export SCMixer validé avec les références du modèle et de la maquette, en JSON ou au format compressé `scmixer.gz64:`. Vide pour les quatre platines. |
| `model_name` | Nom facultatif de l’application et du ZIP. Lettres ASCII, chiffres, espaces et tirets. |
| `verify_audio` | Active le test audio optionnel. |
| `request` | Identifiant de suivi affiché dans Actions. Laissez-le vide pour un essai manuel. |

Le ZIP contient `model.json` (graphe et interface compilés), `build.json` (version, empreinte du modèle, commit de SCMixer et numéro d’exécution) et `provenance.json` (dépôts et commits de SCMixer et du workflow Builder). Conservez l’export original pour recompiler le modèle.

La variable `SCMIXER_SHA` du workflow fixe la [révision de SCMixer](https://github.com/timox/SCMixer/commit/3d485a0ce7e34e0db0aa6841d4ef59ce6b424192). Avant de la mettre à jour, vérifiez la compatibilité du générateur avec les exports et retestez les deux modes d’envoi.
