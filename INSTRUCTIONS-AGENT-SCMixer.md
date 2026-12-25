# Compilation Windows depuis SCMixer

## État de l’intégration

La [PR SCMixer #240](https://github.com/timox/SCMixer/pull/240) a intégré le choix de la cible. L’éditeur affiche le dépôt et la branche effectifs avant l’envoi. Si la destination change entre la confirmation et la demande, le moteur refuse l’envoi avec `GITHUB_TARGET_CHANGED` (HTTP 409). Il n’y a aucun repli silencieux vers un dépôt public.

La cible par défaut reste `timox/SCMixer`, branche `main`. Attendre la décision du mainteneur avant de changer cette valeur. Les utilisateurs peuvent déjà choisir leur copie privée de Builder. Conserver le workflow historique pour les versions installées.

Avant toute intervention dans SCMixer, lire son fichier AGENTS.md et les consignes applicables à l’éditeur Qt.

## Conditions avant la bascule

- Vérifier que GitHub indique `is_template: true` pour SCMixer-Builder. Le modèle public sert à créer des dépôts indépendants. Il ne devient pas automatiquement la destination des essais.
- Vérifier que le dépôt cible contient un workflow fonctionnel `.github/workflows/portable.yml` sur sa branche par défaut et sur la branche sélectionnée. Le workflow est disponible dans Builder. Vérifier les copies privées plus anciennes, qui ne reçoivent pas automatiquement les mises à jour.
- Vérifier que le workflow récupère une révision précise et compatible des sources SCMixer et produit un ZIP Windows x64 vérifié. Contrôler la provenance du code et l’identifiant du build dans `build.json`. Comparer les deux commits dans `provenance.json`. Le champ `commit` de `build.json` identifie les sources SCMixer.
- Si une condition manque, garder le fonctionnement actuel et signaler le point bloquant. Ne pas modifier le dépôt Builder dans le cadre d’une intervention limitée à SCMixer.

## Parcours à conserver

1. L’utilisateur enregistre le circuit et la maquette. Dans **Exporter → Réglages GitHub…**, il choisit son dépôt, sa branche et un jeton à grain fin limité à ce dépôt avec **Actions → Read and write**.
2. **Lancer la compilation Windows** demande au moteur local un `POST /api/models/{id}/build`. Le moteur vérifie les révisions puis envoie l’export validé au workflow par `workflow_dispatch`. L’essai ne crée aucun commit, tag, brouillon ou release.
3. **Ouvrir la compilation Windows** ouvre les exécutions du dépôt effectif, y compris avant le premier envoi. L’utilisateur télécharge le ZIP sous **Artifacts** et peut associer le manifeste local par **Associer un build…**.
4. Le dépôt volontaire d’une définition dans `models/` reste distinct. Dans Builder, `portable.yml` accepte un dossier `models/<nom>/model.json` via `model_name`, ou `all` pour un lot. Le champ `model` envoyé par l’éditeur reste prioritaire, même en cas d’homonymie. SCMixer conserve sa propre bibliothèque dans `portable-library.yml`. Ne pas déplacer cette bibliothèque, les installateurs, le dépôt APT ou les workflows de release sans consigne spécifique.

## Comportements à préserver

| Fichier dans SCMixer | Contrôles |
|---|---|
| `engine/src/session/github-settings.js` | Conserver les réglages existants et la priorité des variables `SCMIXER_GITHUB_TOKEN`, `SCMIXER_GITHUB_REPO`, `SCMIXER_GITHUB_REF` sur `github.json`. La cible actuelle par défaut est `timox/SCMixer`, branche `main`. |
| `engine/src/session/portable-build.js` | Préserver le contrat d’envoi et renvoyer le lien des exécutions du dépôt réellement utilisé. |
| `engine/src/api/routes/presets.js` et `engine/openapi.yaml` | Conserver les contrôles de révision et synchroniser le contrat si nécessaire. Régénérer les routes avec `node desktop/tools/gen-routes.mjs` si le routage change. |
| `desktop/src/MixerPreview.h` | Vérifier que le lien initial et la confirmation suivent la cible effective, y compris après un changement de configuration. |
| `README.md`, `README.en.md`, `docs/preparer-une-maquette-portable.md`, `docs/workflows.md`, `docs/console-mix.md` | Documenter le parcours réellement disponible, les versions compatibles, la création d’une copie privée et la mise à jour des copies existantes. |

Le moteur adresse `POST /repos/{owner}/{repo}/actions/workflows/portable.yml/dispatches`. Conserver `ref` à la racine et les champs suivants dans `inputs`.

- `model` contient l’export JSON validé, minifié et compressé en gzip puis encodé en base64 avec le préfixe `scmixer.gz64:`.
- `model_name` est le nom facultatif du programme.
- `verify_audio` active la vérification audio.
- `request` identifie la demande pour retrouver son exécution.

## Confidentialité et compatibilité

Ne jamais remplacer silencieusement une cible personnalisée ni envoyer un modèle privé vers un dépôt public en cas d’erreur. Une copie privée exige une sélection explicite du propriétaire et du dépôt. Si le mainteneur n’a pas décidé de la nouvelle valeur par défaut, ne pas en inventer une. Un jeton limité au dépôt historique peut nécessiter un nouveau réglage.

Ne pas placer le jeton dans le dépôt, les entrées du workflow, les journaux ou les réponses API. Signaler qu’un artefact de dépôt public peut être téléchargé par les utilisateurs GitHub connectés et contient le modèle et les sources.

## Vérification et livraison

- Vérifier `engine/tests/api-presets.test.js` et `desktop/tests/tst_mixerpreview.cpp`. Tester une cible personnalisée, un changement de dépôt, la priorité des variables, un jeton absent ou refusé, un workflow absent, un conflit de révision et l’absence de repli public.
- Vérifier l’URL, la branche et le contenu du JSON décompressé dans les tests simulés. Vérifier qu’aucun secret n’apparaît dans les messages d’erreur.
- Exécuter les contrôles de style et les suites demandées dans AGENTS.md. Distinguer les tests locaux, les tests Windows et ceux qui nécessitent SuperCollider.
- Sur une copie privée de test autorisée, compiler le modèle de référence quatre platines. Vérifier le ZIP, les trois modes de lancement, le graphe, la maquette, les révisions et l’association de `build.json`. Vérifier qu’aucune release ni aucun brouillon n’a été créé.
- Fournir les résultats et les limites observées. Conserver l’ancien workflow tant que les versions installées en dépendent. En cas d’échec de la migration, rétablir les réglages précédents sans soumettre de nouveau modèle.
