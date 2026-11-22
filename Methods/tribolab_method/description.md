# Tribolab Oscillation

## Input
- Fichiers `.txt`, `.csv` (données tabulées) ou `.tst` (format binaire Bruker UMT)
- Encodage : UTF-8 pour les fichiers texte ; binaire pour `.tst`
- Colonnes attendues : Time, Fx, Fz (+ optionnellement Z, Y, V2)

## Output
- Fichiers CSV (séparateur `;`, décimales européennes)
- Même dossier que le fichier source, extension remplacée par `.csv`
- Colonnes : Time, valeurs des canaux, colonnes dérivées (Ff = |Fx|, COF = |Fx|/Fz), METADATA

## Paramètres utilisateur
- **Start Time** : temps de début (défaut: 0.03s)
- **First Interval** : premier intervalle (défaut: 1.03s)
- **Regular Interval** : intervalle régulier (défaut: 2.06s)
- **Window Size** : taille de la fenêtre de moyennage (défaut: 2.0s)
- **Window Offset** : décalage de la fenêtre (défaut: 0.75s)
- **Stride** : échantillonnage pour fichiers .tst (défaut: 1 point sur 15)

## Étapes
1. Détermination du type de fichier (.tst vs .txt/.csv)
2. **Pour les fichiers .tst (binaires) :**
   a. Extraction des définitions de canaux (nom, unité, taille, type)
   b. Décodage binaire vectorisé (NumPy) ou fallback Python pur
   c. Sous-échantillonnage selon le stride configuré
   d. Construction de la colonne Time à partir du nombre d'échantillons et de la durée
   e. Calcul des colonnes dérivées (Ff, COF)
3. **Pour les fichiers .txt/.csv :**
   a. Extraction des métadonnées et de la section données
   b. Parsing des valeurs numériques par regex
   c. Détermination des noms de colonnes depuis le header
4. **Moyennage par fenêtre temporelle** (chaîne de fallback : Polars → NumPy → Python pur) :
   a. Génération des points temporels selon les intervalles configurés
   b. Création de fenêtres glissantes avec taille et offset configurables
   c. Calcul de la moyenne dans chaque fenêtre
5. Écriture du CSV avec métadonnées
