# Spectro UV-Visible

## Input
- Fichiers `.txt`, `.csv`, `.asc`, `.dat` (spectroscopie texte)
- Encodage : auto-détecté (chardet, fallback UTF-8)
- Délimiteur : auto-détecté (tabulation, virgule, point-virgule ou espace)
- Colonnes attendues : longueur d'onde + signal (Absorbance, Transmission, Intensité, Fluorescence)

## Output
- Fichiers CSV (UTF-8, séparateur `;`, décimales européennes)
- Sous-dossiers par type de signal : `Absorbance/`, `Transmission/`, etc.
- Nommage : `{nom_original}_uvv.csv`

## Étapes
1. Scan des fichiers spectroscopiques supportés
2. Détection de tous les types de signaux présents (via nom de fichier et header)
3. Pour chaque type de signal détecté :
   a. Lecture du fichier avec encodage détecté
   b. Auto-détection du délimiteur par comptage d'occurrences
   c. Recherche de la ligne d'en-tête contenant les colonnes longueur d'onde et signal (regex)
   d. Extraction des lignes avec valeurs numériques valides
   e. Conversion au format décimal européen
   f. Écriture d'un CSV 2 colonnes : [longueur d'onde, signal]

Architecture identique à Spectro FTIR, seul le suffixe de sortie diffère (`_uvv` au lieu de `_ftir`).
