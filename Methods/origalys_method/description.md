# Origalys Electrochemical

## Input
- Fichiers `.CRV` (instruments Origalys)
- Encodage : auto-détecté (chardet)
- Le suffixe du fichier détermine le type de mesure :
  - `_01/_11/_41.CRV` → OCP
  - `_02/_22/_52.CRV` → Internal Resistance
  - `_04.CRV` → Chrono Amperometry
  - `_05.CRV` → Cyclic Voltammetry

## Output
- Fichiers CSV (UTF-8, séparateur `;`)
- Sous-dossiers par type : `OCP/`, `IR/`, `CA/`, `CV/`
- Pour CV : 4 fichiers séparés par fichier (aller_1, retour_1, aller_2, retour_2)

## Étapes
1. Scan des fichiers `.CRV`, détection du type via le pattern du suffixe
2. Parsing avec encodage auto-détecté : skip des 8 premières lignes de header
3. Extraction des données tabulées, conversion en float
4. Attribution des noms de colonnes selon le type de fichier
5. Routage vers le processeur spécifique (OCP/IR/CA/CV)
6. Pour CV : découpage des données par numéro de cycle et direction du potentiel (aller/retour)
7. Écriture des CSV avec séparateur `;`
