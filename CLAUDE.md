# CLAUDE.md

# Instructions de code pour Claude

## Projet actuel : Data to CSV Processor

### Description
Outil de traitement de fichiers de données via des méthodes modulaires. Version **web** uniquement (FastAPI + React/TS).

> **Note :** La version desktop PyQt5 a été supprimée du dépôt. Tout le développement se fait sur la version web.

### Architecture
- **Web** : `web/backend/` (FastAPI, port 8098) + `web/frontend/` (React/Vite, port 5173)
- **Méthodes** : Dossier `Methods/`
- **Protocole** : `method_protocol.py` - Interface abstraite commune
- **Partagé** : `spectro_common.py` (racine) — FTIR et UV-Visible en héritent, ils ne
  diffèrent que par le nom affiché et le suffixe de sortie. Le loader n'accepte que
  les classes **définies** dans le fichier scanné, donc une classe de base importée
  n'est jamais prise pour la méthode.

### Architecture web
- **Backend** : FastAPI avec SSE pour la progression temps réel
  - `web/backend/main.py` - Point d'entrée, CORS, routers
  - `web/backend/state.py` - État session + MethodLoader
  - `web/backend/core/job_runner.py` - Bridge thread → asyncio.Queue
  - `web/backend/api/` - Routes (methods, upload, process, results, admin)
- **Frontend** : React + TypeScript + Vite + Zustand
  - `web/frontend/src/store/appStore.ts` - État Zustand
  - `web/frontend/src/api/client.ts` - Client API + SSE
  - `web/frontend/src/components/` - MethodTable (+ menu contextuel : commenter/éditer/statuts), MethodDetail, FolderInput, ProgressPanel, ResultsDialog, ParamsDialog
- **Descriptions méthodes** : Chaque méthode a un sous-dossier `Methods/<nom_method>/description.md`
  - Format structuré : Input, Output, Étapes
  - Affiché dans le panneau principal au clic sur le nom de la méthode
  - **Une seule source de vérité** : `GET /api/methods/{name}/description` lit le `description.md` local, point. C'est ce que git versionne et ce que contient le ZIP — le panneau affiche donc exactement ce qu'on télécharge.
  - Le pad Etherpad sert aux méthodes **`requested`** (rédaction par un non-dev). Quand tu codes la méthode, tu recopies le texte du pad dans `description.md` et le pad de description sort du circuit. Le pad de *commentaires* est indépendant et reste actif pour toutes les méthodes.
  - Téléchargeable en ZIP (script + description) via `GET /api/methods/{name}/download`

### Interface utilisateur (UI conventions)

**Entrée des données (sélecteur natif du PC + upload) :**
- Deux boutons : **📄 Choose files** (`<input type="file" multiple>`) et **📁 Choose folder** (`<input type="file" webkitdirectory>`) → dialogue de fichiers **natif du PC qui exécute**. Les fichiers choisis sont **uploadés** (`POST /api/upload`) dans un dossier temporaire serveur (`UPLOAD_ROOT`), traité sur place par la méthode.
- Note : sur `http://mn-panda/` (contexte non sécurisé), la File System Access API est indisponible → c'est l'`<input>` natif qui sert (comportement voulu).
- Une fois uploadé, panneau **« Files (N) »** listant les fichiers reçus.
- ▶️ **Run** - Lance le traitement (formulaire de paramètres d'abord si la méthode en exige).

**Fonctionnalités principales :**
1. **Table Method × Process** - Double colonnes avec checkboxes
   - Clic sur ligne entière = toggle checkbox (méthodes validées uniquement)
   - Clic sur en-tête = ouvre recherche inline
2. **Menu contextuel (clic droit)** - Ouvert pour **tout le monde** (bouton ⋮ au hover visible pour tous)
   - **💬 Commenter** (tous) - demande le nom via `NameDialog` (mémorisé en localStorage),
     puis ouvre le pad Etherpad de commentaires `<slug>_comments.txt` du share avec
     `&userName=<nom>`. La fenêtre est ouverte **de façon synchrone** dans le handler de
     clic, avant l'appel réseau : sinon les bloqueurs de popup la rejettent.
   - **Gestion des statuts** (admin) : `requested`, `in_progress`, `validated`, `rejected`, `hidden`
     - Séparateur visuel entre statuts métier et action "hidden"
     - Checkmark (✓) indique le statut courant
   - Le pad de commentaires est créé à la demande via `GET /api/methods/{name}/pad` (crée le `.txt` sur le share **s'il manque**, jamais d'écrasement — padbridge exige un fichier existant)
   - Highlight de la méthode ciblée quand le menu est ouvert
   - Méthodes hidden filtrées par défaut, toggle "Show hidden methods" sous la table
   - `showHidden` persisté dans localStorage
3. **Proposer une méthode** - Bouton "+ Propose method" → crée `Methods/<slug>/meta.json` (statut `requested`) + ouvre un pad Etherpad. Statuts gérés par l'admin (header `X-Admin-Token`).
4. **Status bar cliquable** - "✓ Processing complete: X success, Y failed (click for details)"
   - Clic → Fenêtre détaillée des résultats (fichiers succès/échec)
5. **Recherche** - Substring simple dans colonnes (pas de fuzzy)

**Principes UI :**
- Icônes uniquement, tooltips explicatifs au survol
- Disposition horizontale compacte
- Pas de toolbar
- Une seule fenêtre, interface épurée

**Design system web (Materia Nova) :**
- Charte graphique partagée avec etherpad & everything_everyone
- Tokens CSS : `--mn-accent` (#879A39 olive), `--mn-bg` (#FFFFFF), `--mn-bg-2` (#F2F0E5 beige), `--mn-line` (#D1CFC6)
- Dark/light mode toggle (🌙/☀️) dans le header, persiste via localStorage
- **Bouton de langue (FR/EN)** dans le header, à côté du thème. UI entièrement bilingue.
  - Dictionnaire : `src/i18n.ts` — **aucun import** (le store appelle `translate()`, un
    import du store ici créerait un cycle). Le hook `useT()` vit dans `appStore.ts`, à côté
    de l'état `lang` qu'il lit.
  - Ajouter une chaîne = une clé dans `EN` + la même dans `FR` ; TypeScript refuse de
    compiler si une traduction manque (`Record<keyof typeof EN, string>`).
  - Placeholders `{nom}` remplis par le 2e argument : `t("filesCount", { n: 12 })`.
  - Langue par défaut = celle du navigateur, surchargée par le choix sauvé en localStorage.
    `<html lang>` est tenu à jour.
- Boutons pill-shaped (`border-radius: 9999px`), panneaux arrondis (`8px`)
- Ombres légères, pas de gradients

**Sélection de fichiers (web) :**
- `web/frontend/src/components/FolderInput.tsx` — boutons **📄 Choose files** / **📁 Choose folder** via `<input type="file">` natif (`multiple` / `webkitdirectory`). Pas de navigateur serveur.
- Route backend `POST /api/upload` (`web/backend/api/upload.py`) — reçoit les fichiers (multipart), les écrit par basename dans un dossier temp frais (`tempfile.mkdtemp` sous `UPLOAD_ROOT`), renvoie `{path, files}`. Ce `path` devient l'`input_folder` envoyé à `POST /api/process`.
- Les sorties produites par la méthode dans ce dossier temp sont récupérées via le ZIP existant `GET /api/results/{job_id}/download`.

### Déploiement (prod sur mn-panda)
- Backend = service NSSM **`DataToCSV`** (`pythonw main.py`, port 8098), tournant sous un compte de domaine dédié pour l'accès au share réseau interne (LocalSystem ne voit pas le share).
- Frontend servi par nginx (service NSSM `Nginx`) à **http://mn-panda/data_to_csv/** depuis `web/frontend/dist/`.
- **Ajouter ou modifier une méthode ne demande plus de redémarrage** : copier le `.py` dans `Methods/`, puis bouton **🔄** du header (admin) → `POST /api/methods/reload` rescanne le dossier et affiche les erreurs d'import sous la table. Le loader ré-exécute les modules, donc les modifs sont prises aussi. Exception : modifier `spectro_common.py` ou `method_protocol.py` (importés par les méthodes, donc en cache) demande toujours un vrai redémarrage.
- Après modif **backend** : `Restart-Service DataToCSV` (admin). Après modif **frontend** : rebuild **via WSL** (`node_modules` a des bindings Linux) — `wsl bash -lc "cd /mnt/d/.../web/frontend && npm run build"` ; nginx sert `dist/` sans reload.
- `ADMIN_TOKEN` **obligatoire** en variable d'env du service : `config.py` lève au démarrage si absent ou laissé à une valeur par défaut.

### Configuration (`web/backend/config.py`)
Constantes (toutes surchargeables par variable d'environnement) :
- `UPLOAD_ROOT` — dossier où atterrissent les fichiers uploadés (défaut : sous-dossier `data_to_csv_uploads` du temp système). Chaque upload crée un sous-dossier temp frais.
- `SHARE_DESCRIPTIONS_PATH` — où padbridge lie les descriptions de méthodes
- `PADBRIDGE_BASE_URL` — base des liens Etherpad
- `ADMIN_TOKEN` — token admin, obligatoire (aucun défaut : démarrage refusé sans)

### Création de nouvelles méthodes de traitement

Créer un fichier `Methods/your_method.py` héritant de `MethodProtocol`. **Trois fonctions
courtes suffisent** : le protocole fournit la boucle sur les fichiers, le filtrage par
extension, les callbacks et la capture d'erreurs.

#### Structure obligatoire

```python
from method_protocol import MethodProtocol, ProcessInfo

# Pas de sys.path.insert : la racine du projet est déjà sur sys.path quand le
# loader importe la méthode (main.py, state.py, tests/conftest.py s'en chargent).


class YourMethod(MethodProtocol):
    """Description de votre méthode."""

    def get_name(self) -> str:
        """Nom affiché dans la GUI."""
        return "Your Method Name"

    def get_processes(self) -> List[ProcessInfo]:
        """Processus disponibles. `file_extensions` sert vraiment : il décide
        quels fichiers du dossier sont passés à process_file()."""
        return [
            ProcessInfo(
                name="Extract",                       # identifiant unique, court
                description="Description du process",  # tooltip
                file_extensions=[".ext", ".txt"],
            ),
        ]

    def process_file(self, filepath, process, params=None) -> Optional[str]:
        """Traite UN fichier pour UN process.

        - renvoyer le chemin du fichier de sortie  -> succès
        - renvoyer None                            -> fichier ignoré (pas un échec)
        - lever une exception                      -> échec, message affiché à l'utilisateur
        """
        output_path = os.path.join(os.path.dirname(filepath), "out.csv")
        # ... votre traitement ...
        return output_path
```

C'est tout. `process_folder()` (dans `method_protocol.py`) s'occupe du reste : validation
du dossier et des noms de process, appariement fichier × process via `file_extensions`,
appels à `on_file_start` / `on_file_complete` / `on_progress` / `on_log`, et construction
des `ProcessResult`.

#### Aiguillage fichier → process

Si un fichier ne concerne qu'un process donné (ex. distinguer CV d'OCV dans un `.mpt`),
faire la détection **dans `process_file`** et renvoyer `None` quand ça ne correspond pas :

```python
    def process_file(self, filepath, process, params=None):
        if self._detect_mode(filepath) != process:
            return None      # ce fichier n'est pas pour ce process
        ...
```

#### Quand surcharger `process_folder()`

Uniquement si la méthode a besoin de voir le dossier **entier** (regrouper des fichiers,
un état partagé entre eux). Les cinq méthodes actuelles le surchargent pour des raisons
historiques ; `tribolab_method.py` est le seul cas où c'est justifié. Signature à
respecter :

```python
    def process_folder(self, input_folder, selected_processes,
                       callbacks=None, params=None) -> Dict[str, List[ProcessResult]]:
```

#### Déployer la méthode

Copier le `.py` dans `Methods/`, puis cliquer **🔄** dans le header (admin) — pas de
redémarrage. Si le script plante à l'import, l'erreur s'affiche sous la table au lieu de
faire disparaître la méthode en silence.

#### Dataclasses utilisées

**ProcessInfo** - Définit un processus disponible
- `name: str` - Identifiant unique (affiché dans colonne "Process")
- `description: str` - Description complète (tooltip)
- `file_extensions: List[str]` - Extensions acceptées (ex: `[".mpt", ".txt"]`)

**ProcessResult** - Résultat du traitement d'un fichier
- `input_file: str` - Chemin du fichier traité
- `success: bool` - True si traitement réussi
- `output_file: Optional[str]` - Chemin du fichier de sortie (si succès)
- `error_message: Optional[str]` - Message d'erreur (si échec)

**ProcessCallbacks** - Callbacks pour reporting (optionnel)
- `on_file_start(filename)` - Appelé au début du traitement d'un fichier
- `on_file_complete(result)` - Appelé après traitement
- `on_progress(current, total)` - Progression (current/total)
- `on_log(message)` - Message de log

#### Exemples complets

**BiologicMethod** (`Methods/biologic_method.py`) :
- Détection de mode basée sur le nom de fichier (`_detect_mode`)
- Parsing de fichiers MPT tabulaires
- Extraction de colonnes spécifiques par processus
- Conversion de format (décimales européennes)
- Génération de CSV en sous-dossiers (CV/, OCV/)

**TribolabMethod** (`Methods/tribolab_method.py`) :
- Parsing de fichiers binaires .tst (Bruker UMT)
- Optimisations Polars (10-50x speedup) avec fallback NumPy → Python
- Moyennage par fenêtres temporelles configurables (Rust-based)
- Supporte .txt, .csv, .tst avec parsing binaire NumPy optimisé
- Fallback automatique : Polars → NumPy → Python pur

#### Conventions

1. **Nom de fichier** : `your_method.py` dans `Methods/`
2. **Nom de classe** : `YourMethod(MethodProtocol)`
3. **Process names** : Courts et explicites (ex: "CV", "OCV", "Extract")
4. **Output folders** : Créer des sous-dossiers par process dans `input_folder`
5. **Validation et erreurs** : rien à faire — le `process_folder` par défaut valide le
   dossier et les noms de process, et transforme toute exception levée par `process_file`
   en `ProcessResult(success=False)`. Lever une exception avec un message clair suffit.

#### Paramètres de méthode optionnels

Certaines méthodes nécessitent des paramètres utilisateur (ex: TribolabMethod).

**Implémentation :**
1. Définir `get_parameters_schema()` dans la méthode (attention au **s** : c'est ce nom
   exact que `api/methods.py` appelle — un `get_parameter_schema()` au singulier est
   ignoré en silence et le dialogue ne s'affiche jamais). Voir `method_protocol.py`.
2. Lire `params` dans `process_file()` — le protocole le passe déjà.
3. Le frontend affiche un dialogue de paramètres via `ParamsDialog` (web)

## 🧪 Tests et validation

### Règle d'or : Tests headless

**IMPORTANT : Tous les tests doivent pouvoir s'exécuter sans interface graphique (WSL, Docker, CI/CD).**

**Comment tester :**

1. **Backend** — `python -m pytest` à la racine. Les tests vivent dans `tests/` ;
   `tests/conftest.py` met la racine, `Methods/` et `web/backend/` sur `sys.path`.
2. **Frontend** — `wsl bash -lc "cd /mnt/d/.../web/frontend && npm run build"`
   (build natif Windows KO : bindings rolldown Linux dans `node_modules`).

---

## Contexte
- Je suis un développeur solo qui travaille sur des projets personnels/petits projets
- Ce n'est PAS un projet de niveau entreprise
- Je préfère les solutions simples et directes aux "meilleures pratiques"
- Je suis un codeur "vibe" qui privilégie la livraison à l'architecture parfaite

## Approche par défaut
- **Toujours supposer qu'il s'agit d'un POC (Proof of Concept)**, sauf indication contraire explicite
- Restez simple et direct - ne vous prenez pas la tête
- Commencez par la solution la plus évidente qui fonctionne
- Pas de frameworks sauf si absolument nécessaire
- Préférez les fichiers uniques aux fichiers multiples lorsque cela est raisonnable
- Codez en dur des valeurs par défaut raisonnables au lieu de construire des systèmes de configuration

## ⚠️ QUESTIONS OBLIGATOIRES AVANT TOUTE SOLUTION

**ARRÊTE-TOI et pose-toi ces questions dans l'ordre :**

1. **Puis-je simplement SUPPRIMER du code au lieu d'en ajouter ?**
2. **Cette fonctionnalité est-elle vraiment nécessaire ?**
3. **Que se passe-t-il si je ne fais RIEN ?**
4. **Quel outil fait DÉJÀ ça ?**
5. **Comment les pros Unix résoudraient ça ?** (moins c'est plus)

## 🛑 HIÉRARCHIE DES SOLUTIONS (OBLIGATOIRE)

**Propose TOUJOURS les solutions dans cet ordre :**

1. **SUPPRIMER** la complexité (solution favorite)
2. **UTILISER** l'outil existant différemment
3. **MODIFIER** minimalement l'existant
4. **AJOUTER** du nouveau code (dernier recours)

## 🚨 RASOIR D'OCKHAM APPLIQUÉ

**Formule magique :**
> "Applique le rasoir d'Ockham agressivement. Pour chaque problème, propose D'ABORD la solution qui supprime du code. Si tu ne proposes pas une solution de suppression en premier, explique pourquoi c'est impossible."

## 🛑 PATTERN DE RÉFLEXION ANTI-COMPLEXITÉ

**Pour chaque problème :**

1. **Identifier** : Que fait DÉJÀ le système existant ?
2. **Réaliser** : Qu'est-ce qui CASSE cette fonction naturelle ?
3. **Supprimer** : Comment ENLEVER ce qui casse au lieu d'ajouter ?

## Ce qu'il NE FAUT PAS faire

- N'ajoutez pas d'abstractions tant que nous n'en avons pas réellement besoin
- Ne construisez pas pour des exigences futures imaginaires
- N'ajoutez pas de gestion d'erreurs complexe pour les cas limites qui ne se produiront probablement pas
- Ne suggérez pas de design patterns sauf si le problème l'exige réellement
- N'optimisez pas prématurément
- N'ajoutez pas de configuration pour des choses qui changent rarement

## Lignes directrices de transition

Si le POC fonctionne et doit devenir plus robuste :
- Ajoutez une gestion d'erreurs de base (try/catch, validation des entrées)
- Améliorez les messages destinés aux utilisateurs
- Extrayez les fonctions uniquement pour la lisibilité, pas pour la "réutilisabilité"
- Gardez la même approche simple - rendez-la simplement plus fiable

## Langage à utiliser

- "POC rapide pour tester si ça marche"
- "Prototype jetable"
- "Faites juste en sorte que ça marche"
- "La chose la plus stupide qui fonctionne"
- "Restez simple et direct"

## En cas de doute

Demandez : "Serait-il plus simple de copier-coller ce code que de le rendre générique ?"
Si oui, copiez-collez-le.

## 🎯 EXEMPLES RÉUSSIS

### Exemple 1 : Recherche dans les colonnes

**Problème initial :** Recherche fuzzy complexe avec tri live et duplication de données.

**Application du rasoir d'Ockham :**
1. **SUPPRIMÉ** : 200+ lignes de logique fuzzy complexe, SequenceMatcher, réorganisation physique
2. **REMPLACÉ PAR** : 5 lignes de substring simple : `search_text in target_text.lower()`
3. **Résultat** : Fonctionnalité identique, zéro bugs, code maintenable

**Leçon** : La solution la plus simple est souvent la meilleure.

---

### Exemple 2 : Optimisation fichiers .tst 100MB+

**Problème initial :** Traitement de gros fichiers .tst trop lent (5+ minutes pour 100MB).

**Bottlenecks identifiés :**
- 8M+ appels individuels `struct.unpack()` dans boucles imbriquées
- Conversions redondantes tuple→list→NumPy
- Scan O(n) du tableau pour chaque fenêtre d'averaging

**Solution : MODIFIER l'existant avec vectorisation NumPy :**
1. **Décodage binaire** : `np.frombuffer()` pour décoder tout le chunk en une opération
2. **Construction data** : Pré-allocation + opérations vectorisées au lieu de boucles + appends
3. **Averaging** : `np.searchsorted()` O(log n) au lieu de boolean masking O(n)

**Résultats :**
- 80-90% réduction du temps de traitement
- 100% rétrocompatible (fallback Python pur si NumPy absent)
- Résultats numériques identiques (même précision)
- Zéro changement côté API

**Fichiers modifiés :**
- `Methods/tribolab_method.py` - Décodage vectorisé, averaging, construction

**Leçon** : Pour les goulots de performance, chercher d'abord à vectoriser avec les outils existants (NumPy) plutôt qu'ajouter de nouvelles dépendances.

---

### Exemple 3 : La faille RCE (2026-08-09)

**Problème :** `POST /api/admin/submit-method` acceptait un `.py` sans vérifier le token
admin, avec un nom de fichier non assaini, dans un dossier que `MethodLoader` importe et
**exécute** au redémarrage.

**Application du rasoir d'Ockham :**
1. **Première question posée** : « Puis-je SUPPRIMER du code au lieu d'en ajouter ? »
2. Constat : la route n'était appelée par **aucun bouton** de l'UI. Son client
   (`submitMethod()`) n'avait aucun appelant non plus.
3. **SUPPRIMÉ** : la route, son router, le client, et `PENDING_FOLDER` devenu orphelin.
   Zéro ligne de validation ajoutée, zéro `basename()`, zéro vérification de token.

**Leçon** : avant de sécuriser du code, vérifier s'il sert. Une fonctionnalité morte se
supprime — la durcir, c'est payer de la complexité pour une capacité que personne n'utilise.

**Corollaire observé sur ce projet** : le code le plus élaboré protégeait les enjeux les
plus faibles (trois implémentations parallèles du moyennage, un système de tickets maison
sur des JSON), pendant que le code le plus mince portait le risque réel (auth : 2 lignes,
confinement de chemin : 0 ligne, cycle de vie des jobs : 8 lignes dans le mauvais fichier).
