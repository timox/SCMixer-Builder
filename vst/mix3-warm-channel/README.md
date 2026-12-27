# Timox Mix3 Warm Channel (VST3 expérimental)

Effet Windows x64, mono ou stéréo, sans périphérique audio, lecteur de fichier, serveur, MIDI ou SuperCollider. Le DAW fournit le flux et la fréquence d'échantillonnage. Six paramètres automatisables avec identifiants stables, état rappelable, vumètre de sortie et interface native monochrome.

Source audio unique : [SC-DSP / Mix3/WarmChannel.dsp](https://github.com/timox/SC-DSP/blob/8c4eb57e6f095df923cb4a3edf9a76cda2362f4e/Mix3/WarmChannel.dsp), compilée sans modification avec Faust 2.95.5. Le lissage et les positions extrêmes sont ceux de la source. Les paramètres sont lus au début du bloc hôte par atomiques ; pas de promesse d'automation à l'échantillon près. Le graphique montre la réponse stationnaire théorique des seuls HP/LP selon la fréquence hôte et les limites Faust, pas une FFT mesurée ni la réponse de l'EQ. Aucun limiteur, pas de compensation de volume. À gain neutre, les séparations LR2 modifient la phase.

## Essai Renoise Windows
Dans Actions, télécharger l'artefact `mix3-warm-channel-Windows-x64` d'une exécution réussie. Extraire le dossier entier `Timox Mix3 Warm Channel.vst3` dans `C:\Program Files\Common Files\VST3\`, puis rescanner les plugins dans Renoise. Ajouter l'effet à une piste stéréo ou mono. Tester à faible volume : les gains positifs peuvent saturer l'étage suivant. Sauvegarder puis rouvrir le morceau pour vérifier le rappel. Ce plugin n'a pas été qualifié dans Renoise par la CI ; le test hôte JUCE est indépendant du DAW.

## Construction
Le workflow séparé VST3 fige le commit du DSP, de JUCE 7.0.12 (GPLv3) et l'empreinte du compilateur Faust. Options initiales : scalaire, float32, MSVC Release /fp:precise ; pas de revendication d'optimalité. Tests de référence DSP, isolation stéréo, 44.1/48/96 kHz, gain et découpage, découverte VST3, rendu et rappel d'état. Le workflow conserve les sources de la cible, la source Faust, la classe générée, les licences et la provenance dans l'artefact. Ne pas publier de release avant essai réel.

Code de cette cible sous GPL-3.0-only, compatible avec le DSP SC-DSP et JUCE 7 utilisé sous GPLv3. Voir les licences et les crédits des dépendances.
