# SCMixer-Builder

Modèle de dépôt GitHub pour préparer un espace privé dédié aux applications audio autonomes de [SCMixer](https://github.com/timox/SCMixer).

**État actuel** — Ce modèle contient la documentation et les règles Git de base. Le workflow Windows n’est pas encore inclus. La création du dépôt ne lance aucune compilation. Conservez votre cible actuelle dans SCMixer. Pour compiler dès maintenant dans un dépôt privé, consultez le [fonctionnement actuel de SCMixer](https://github.com/timox/SCMixer/blob/main/README.md#utiliser-son-propre-dépôt-privé).

## Créer son dépôt privé

1. Ouvrez [SCMixer-Builder](https://github.com/timox/SCMixer-Builder) et choisissez **Use this template → Create a new repository**.
2. Sélectionnez votre compte, nommez le dépôt et choisissez **Private**.
3. Cliquez sur **Create repository**. Vérifiez que le badge **Private** apparaît à côté du nom de votre dépôt avant d’y déposer un export.
4. Dans **Settings → Collaborators**, vérifiez qui peut accéder aux fichiers. Limitez cet accès aux personnes autorisées à consulter vos modèles, leurs réglages et leurs sources.

Votre dépôt est indépendant. GitHub ne synchronise pas automatiquement les changements ultérieurs du modèle, y compris les futurs workflows.

## Avant la première compilation

Attendez que votre dépôt contienne le workflow compatible `.github/workflows/portable.yml` sur sa branche par défaut. Vérifiez ensuite que GitHub Actions y est autorisé et consultez les minutes disponibles pour les machines Windows privées.

Dans une version de SCMixer dotée de **Exporter → Réglages GitHub…**, indiquez le nom complet de votre dépôt privé (`votre-compte/SCMixer-Builder` si vous avez conservé ce nom) et sa branche. Pour déclencher une compilation, utilisez un jeton à grain fin limité à ce dépôt, avec **Actions → Read and write**. Saisissez-le uniquement dans les réglages locaux de SCMixer.

Ne déposez jamais de jeton ni le fichier local `github.json` dans Git. Avant d’envoyer un modèle confidentiel, vérifiez que SCMixer cible bien votre dépôt privé.

## Préparation de la future intégration

La configuration ci-dessous décrit le contrat à conserver avec [le moteur de SCMixer](https://github.com/timox/SCMixer/blob/1163eca73a7dd3b1f4692f2a15449cd6844a2fef/engine/src/session/portable-build.js). Elle n’active aucun workflow.

Le moteur envoie une demande manuelle `workflow_dispatch` à `portable.yml` sur la branche choisie (`ref`). Le futur workflow devra accepter ces entrées.

| Entrée | Rôle |
|---|---|
| `model` | Export validé du circuit et de sa maquette, transmis par SCMixer en JSON compressé avec le préfixe `scmixer.gz64:` |
| `model_name` | Nom facultatif de l’application et de son archive |
| `verify_audio` | Activation facultative du test audio |
| `request` | Identifiant de suivi que l’éditeur affiche après l’envoi |

Avant la migration, vérifier sur une copie privée que la compilation utilise une révision précise des sources de SCMixer, que le modèle reste dans le dépôt choisi et que le ZIP vérifié est disponible dans les artefacts de ce dépôt. Un essai ne doit créer ni commit du modèle, ni release, ni brouillon.
