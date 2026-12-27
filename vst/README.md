# VST3 · bibliothèque restreinte

Les VST3 sont des effets DAW et ne sont pas des portables SCMixer.
Chaque entrée possède un dossier indépendant, par exemple `vst/mix3-warm-channel/`.
Seuls les modèles explicitement qualifiés et inscrits dans le workflow VST3 sont compilables ; pas de lecteur de fichier, source, routeur matériel, console Master/Cue ou hébergement de VST3.

| Dossier | Source | État |
|---|---|---|
| [mix3-warm-channel](mix3-warm-channel/README.md) | SC-DSP Mix3 WarmChannel | expérimental Windows x64 |

Le [workflow VST3](../.github/workflows/vst3.yml) est indépendant de `portable.yml`. Il construit les effets autorisés et conserve leurs bundles en artefacts, sans publication automatique. Une nouvelle cible doit déclarer sa source DSP figée, sa correspondance de paramètres, sa propre identité VST3 et ses tests.
