# Biologic MPT Extractor

## Input
- Fichiers `.mpt` (Biologic EC-Lab)
- Encodage : Latin-1
- Format : colonnes tabulées avec header variable

## Output
- Fichiers CSV (UTF-8, séparateur `;`, décimales européennes)
- Sous-dossiers `OCV/` et `CV/` créés dans le dossier source

## Étapes
1. Scan du dossier pour les fichiers `.mpt`
2. Détection du mode (OCV ou CV) via le nom de fichier
3. Lecture du fichier en Latin-1, recherche de la ligne d'en-tête contenant les colonnes requises
4. Extraction des indices de colonnes depuis le header
   - OCV : mode, error, time/s, Ewe/V
   - CV : mode, ox/red, error, control changes, counter inc., time/s, control/V, Ewe/V, <I>/mA, cycle number, (Q-Qo)/C, P/W
5. Lecture des lignes de données jusqu'à ligne vide ou incomplète
6. Conversion des valeurs numériques au format décimal européen (`.` → `,`)
7. Écriture du CSV dans le sous-dossier correspondant (OCV/ ou CV/)
