# Mission de l’agent SCMixer · Préparer la migration des compilations Windows

Ce document décrit une intervention future dans [timox/SCMixer](https://github.com/timox/SCMixer). Attendre la demande de bascule du mainteneur avant de modifier la destination. Lire le fichier AGENTS.md du dépôt et les consignes applicables à l’éditeur Qt. Les chemins ci-dessous ont été vérifiés à la révision `1163eca`. Contrôler leur état sur la branche de travail.

## Objectif

Permettre à chaque utilisateur de créer son propre dépôt privé à partir de [timox/SCMixer-Builder](https://github.com/timox/SCMixer-Builder), puis de compiler un modèle autonome depuis l’éditeur de SCMixer. Conserver la distinction entre essai ponctuel et publication volontaire dans Git.

## Conditions avant la bascule

- Vérifier que GitHub indique `is_template: true` pour SCMixer-Builder. Le modèle public sert à créer des dépôts indépendants. Il ne devient pas automatiquement la destination des essais.
- Vérifier que le dépôt cible contient un workflow fonctionnel `.github/workflows/portable.yml` sur sa branche par défaut et sur la branche sélectionnée. À la rédaction de cette note, Builder contient la documentation et le fichier .gitignore, sans workflow de compilation. Une copie créée maintenant ne recevra pas automatiquement les futurs workflows.
- Vérifier que le workflow récupère une révision précise et compatible des sources SCMixer et produit un ZIP Windows x64 vérifié. Contrôler la provenance du code et l’identifiant du build dans `build.json`. Le commit du dépôt Builder peut différer de celui des sources SCMixer.
- Si une condition manque, garder le fonctionnement actuel et signaler le point bloquant. Ne pas modifier le dépôt Builder dans le cadre d’une intervention limitée à SCMixer.

## Parcours à conserver

1. L’utilisateur enregistre le circuit et la maquette. Dans **Exporter → Réglages GitHub…**, il choisit son dépôt, sa branche et un jeton à grain fin limité à ce dépôt avec **Actions → Read and write**.
2. **Lancer la compilation Windows** demande au moteur local un `POST /api/models/{id}/build`. Le moteur vérifie les révisions puis envoie l’export validé au workflow par `workflow_dispatch`. L’essai ne crée aucun commit, tag, brouillon ou release.
3. **Ouvrir la compilation Windows** ouvre les exécutions du dépôt effectif, y compris avant le premier envoi. L’utilisateur télécharge le ZIP sous **Artifacts** et peut associer le manifeste local par **Associer un build…**.
4. Le dépôt volontaire d’une définition dans `models/` reste distinct. Conserver la compilation manuelle par sélection ou par lot dans `portable-library.yml`. Ne pas déplacer cette bibliothèque, les installateurs, le dépôt APT ou les workflows de release sans consigne spécifique.

## Points d’intervention

| Fichier dans SCMixer | Travail attendu |
|---|---|
| `engine/src/session/github-settings.js` | Conserver les réglages existants et la priorité des variables `SCMIXER_GITHUB_TOKEN`, `SCMIXER_GITHUB_REPO`, `SCMIXER_GITHUB_REF` sur `github.json`. La cible actuelle par défaut est `timox/SCMixer`, branche `main`. |
| `engine/src/session/portable-build.js` | Préserver le contrat d’envoi et renvoyer le lien des exécutions du dépôt réellement utilisé. |
| `engine/src/api/routes/presets.js` et `engine/openapi.yaml` | Conserver les contrôles de révision et synchroniser le contrat si nécessaire. Régénérer les routes avec `node desktop/tools/gen-routes.mjs` si le routage change. |
| `desktop/src/MixerPreview.h` | Remplacer le lien initial codé en dur vers timox/SCMixer par la cible effective. Afficher clairement dépôt et branche avant l’envoi. Suivre les événements de configuration. |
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

- Adapter `engine/tests/api-presets.test.js` et `desktop/tests/tst_mixerpreview.cpp`. Tester une cible personnalisée, un changement de dépôt, la priorité des variables, un jeton absent ou refusé, un workflow absent, un conflit de révision et l’absence de repli public.
- Vérifier l’URL, la branche et le contenu du JSON décompressé dans les tests simulés. Vérifier qu’aucun secret n’apparaît dans les messages d’erreur.
- Exécuter les contrôles de style et les suites demandées dans AGENTS.md. Distinguer les tests locaux, les tests Windows et ceux qui nécessitent SuperCollider.
- Sur une copie privée de test autorisée, compiler le modèle de référence quatre platines. Vérifier le ZIP, les trois modes de lancement, le graphe, la maquette, les révisions et l’association de `build.json`. Vérifier qu’aucune release ni aucun brouillon n’a été créé.
- Fournir les résultats et les limites observées. Conserver l’ancien workflow tant que les versions installées en dépendent. En cas d’échec de la migration, rétablir les réglages précédents sans soumettre de nouveau modèle.
