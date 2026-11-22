# Data to CSV Processor

Outil générique pour traiter des fichiers de données avec des méthodes modulaires.
Version **web** (FastAPI + React) — c'est la seule version. La version desktop
PyQt5 a été supprimée du dépôt (voir l'historique git si besoin).

## Production (déployé sur mn-panda)

L'app tourne en continu et est accessible à **http://mn-panda/data_to_csv/**.

- **Backend** : service Windows **NSSM `DataToCSV`** (`pythonw main.py`, port 8098), qui tourne sous un compte de domaine dédié pour avoir accès au **share réseau** interne.
- **Frontend** : servi en statique par **nginx** (service NSSM `Nginx`) depuis `web/frontend/dist/`, proxy `/data_to_csv/api/` → 127.0.0.1:8098.
- **Config nginx active** : `C:\nginx\conf\services.conf` + `upstreams.conf`, **hors de ce dépôt**.
  `web/nginx/lab-tools.conf` n'est qu'un exemple et n'a aucun effet. Reload après édition,
  depuis un shell **élevé** (le master tourne en SYSTEM) : `cd C:\nginx; .\nginx.exe -s reload`.
- **Adresses** : `http://mn-panda/data_to_csv/` (+ IP LAN interne, non listée ici).
- Après une modif **backend** : `Restart-Service DataToCSV` (PowerShell admin).
- Après une modif **frontend** : rebuild (voir ci-dessous) ; nginx sert `dist/` directement, pas de reload.

> **Build du frontend** : sur cette machine `node_modules` est installé sous WSL (bindings natifs Linux), donc le build natif Windows échoue. Builder via WSL :
> ```powershell
> wsl bash -lc "cd /mnt/d/restart/00_Le_Code/01_data_to_csv/251118/web/frontend && npm run build"
> ```

## Lancement en développement

**Backend** (terminal 1) :
```cmd
pip install -r requirements.txt
cd web/backend
set ADMIN_TOKEN=un_token_quelconque
python main.py
```
Le serveur API démarre sur `http://localhost:8098`.

> `ADMIN_TOKEN` est **obligatoire** : le backend refuse de démarrer sans. Avant, une
> variable non posée signifiait que les routes admin étaient gardées par une chaîne
> codée en dur — d'où l'échec explicite.

**Frontend** (terminal 2) :
```cmd
cd web/frontend
npm install
npm run dev
```
L'interface s'ouvre sur `http://localhost:5173`.

## Structure du projet

```
data_to_csv/
├── method_protocol.py      # Interface abstraite pour les méthodes
├── method_loader.py        # Chargeur dynamique de méthodes
├── spectro_common.py       # Logique partagée FTIR / UV-Visible
├── Methods/                # Méthodes de traitement
│   ├── biologic_method.py  # Biologic MPT (CV/OCV)
│   ├── biologic_method/    # Documentation de la méthode
│   │   └── description.md  # Input/Output/Étapes
│   ├── origalys_method.py  # Origalys Electrochemical
│   ├── origalys_method/
│   │   └── description.md
│   ├── spectro_ftir_method.py      # Spectroscopie FTIR
│   ├── spectro_ftir_method/
│   │   └── description.md
│   ├── spectro_uv_visible_method.py # Spectroscopie UV-Visible
│   ├── spectro_uv_visible_method/
│   │   └── description.md
│   ├── tribolab_method.py  # Tribolab Oscillation
│   └── tribolab_method/
│       └── description.md
├── tests/                  # pytest (conftest.py gère les sys.path)
├── pytest.ini
└── web/                    # Version web
    ├── backend/            # FastAPI (port 8098)
    │   ├── main.py         # Point d'entrée serveur
    │   ├── config.py       # Configuration (chemins, UPLOAD_ROOT, ADMIN_TOKEN)
    │   ├── state.py        # État de session + chargement méthodes
    │   ├── api/            # Routes API
    │   │   ├── methods.py  # GET /api/methods (+statut), schema, description, download, request, status
    │   │   ├── upload.py   # POST /api/upload (fichiers du PC → dossier temp serveur)
    │   │   ├── process.py  # POST /api/process, GET /api/progress/{id} (SSE)
    │   │   └── results.py  # GET /api/results/{id}, /api/results/{id}/download
    │   └── core/
    │       └── job_runner.py # Traitement en thread + bridge SSE
    └── frontend/           # React + TypeScript + Vite (port 5173 en dev)
        └── src/
            ├── App.tsx     # Composant principal
            ├── api/client.ts       # Client API + SSE
            ├── store/appStore.ts   # État Zustand + hook useT()
            ├── i18n.ts             # Dictionnaire FR/EN
            └── components/
                ├── MethodTable.tsx  # Grille Method × Process (+ statuts/admin)
                ├── FolderInput.tsx  # Sélecteur natif (Choose files / Choose folder) + upload
                ├── MethodDetail.tsx # Description méthode + download ZIP
                ├── ProgressPanel.tsx # Progression temps réel
                ├── ResultsDialog.tsx # Résultats + download ZIP
                ├── ParamsDialog.tsx  # Formulaire paramètres dynamique
                ├── NameDialog.tsx   # Demande le nom avant d'ouvrir un pad de commentaires
                └── RequestMethodDialog.tsx # Proposer une nouvelle méthode (Etherpad)
```

## Interface utilisateur

### Layout

Sidebar gauche + panneau principal :
```
┌─────────────────────────────────────────────────────┐
│ Data to CSV                 [🔄] [Admin] [FR] [🌙]  │
├──────────────────┬──────────────────────────────────┤
│ [📄 Files][📁 Dir]│                                  │
│ Files (29) ····· │  Description de la méthode       │
│ Method │ Process │  (clic sur le nom = affiche)     │
│ BIOLOGIC│ ☐ OCV  │  - Input attendu                │
│         │ ☐ CV   │  - Output produit               │
│ ORIGALYS│ ☐ OCP  │  - Étapes suivies               │
│         │ ...    │       [Download ZIP]             │
│ ──────────────── │ ─────────────────────────────────│
│         [Run]    │  Progress / Résultats            │
└──────────────────┴──────────────────────────────────┘
```

Le bouton **🔄** n'apparaît qu'une fois connecté en admin : il rescanne `Methods/` sans
redémarrer le service et affiche sous la table les scripts qui n'ont pas pu être chargés.

### Langue (FR / EN)

Bouton **FR/EN** dans le header, à côté du thème. Toute l'interface bascule : boutons,
tableaux, dialogues, badges de statut, messages d'erreur et lignes de log.

La langue initiale est celle du navigateur ; le choix est ensuite mémorisé en localStorage.

**Ajouter une chaîne traduite** — deux lignes dans `src/i18n.ts` :
```ts
const EN = { …, myLabel: "Run all files" };
const FR: Record<keyof typeof EN, string> = { …, myLabel: "Traiter tous les fichiers" };
```
Le typage fait **échouer le build** si la version FR manque. Puis dans le composant :
```tsx
const t = useT();          // exporté par store/appStore.ts
<button>{t("myLabel")}</button>
```
Les `{placeholders}` sont remplis par le 2e argument : `t("filesCount", { n: 12 })`.

> `i18n.ts` n'importe **rien** volontairement : le store appelle `translate()` pour les
> lignes de log, donc y importer le store créerait un cycle de modules. C'est pour ça que
> le hook `useT()` vit dans `appStore.ts`, à côté de l'état `lang` qu'il lit.

**Description des méthodes :**
- Cliquez sur le **nom d'une méthode** (souligné) dans la sidebar
- Le panneau principal affiche la description : input, output, étapes
- Bouton **"Download ZIP"** : télécharge le script `.py` + sa `description.md`

## Utilisation

### 1. Fournir les fichiers à traiter

On sélectionne les fichiers avec le **dialogue natif du PC** qui ouvre l'application web. Les fichiers choisis sont **uploadés** dans un dossier temporaire côté serveur, où la méthode les traite ; les résultats se récupèrent ensuite en **Download ZIP**.

- **📄 Choose files** : sélection d'**un ou plusieurs fichiers** (`<input type="file" multiple>`).
- **📁 Choose folder** : sélection d'un **dossier entier** (`<input type="file" webkitdirectory>`).
- Après l'upload, le panneau **« Files (N) »** liste les fichiers reçus — vous voyez ce qui sera traité avant de lancer.

> Note : sur `http://mn-panda/` (HTTP simple), la File System Access API n'est pas disponible ; c'est l'`<input>` natif du navigateur qui sert, ce qui est bien le dialogue de fichiers Windows habituel.

### 2. Sélectionner méthode(s) et process

La table affiche toutes les méthodes et leurs process avec des checkboxes.
- **Clic sur une ligne** = toggle la checkbox
- **Clic sur le nom de la méthode** (web) = affiche la description détaillée

**Méthodes disponibles :**
- **Biologic .mpt** : OCV, CV
- **Origalys Electrochemical** : OCP, Internal Resistance, Chrono Amperometry, Cyclic Voltammetry
- **Spectro FTIR** : Spectroscopy (auto-détecte Absorbance, Transmission, etc.)
- **Spectro UV-Visible** : Spectroscopy
- **Tribolab Oscillation** : Oscillation (avec paramètres configurables)

### 3. Lancer le traitement

Cliquez sur **Run**. Si la méthode nécessite des paramètres (ex: Tribolab), un formulaire s'affiche.

**Progression en temps réel** (barre + logs) via SSE (Server-Sent Events).

### 4. Résultats

Les fichiers CSV sont créés dans le **dossier temporaire serveur** (à côté des fichiers uploadés), dans des sous-dossiers par process :
```
<dossier_temp>/          (côté serveur, éphémère)
├── fichier_01_OCV.mpt
├── OCV/
│   └── fichier_01_OCV.csv
└── CV/
    └── fichier_02_CV.csv
```

La progression s'affiche **en direct** (logs + barre) pendant le traitement. À la fin, l'écran de résultats récapitule succès/échecs ; le bouton **"Download ZIP"** récupère tous les CSV produits sur votre PC en une fois.

## Ajouter une nouvelle méthode

### Étape 1 : Créer un fichier dans `Methods/`

Créez un nouveau fichier Python (ex: `my_method.py`) dans le dossier `Methods/`.

### Étape 2 : Implémenter `MethodProtocol`

Trois fonctions suffisent. Le protocole fournit la boucle sur les fichiers, le filtrage
par extension, les callbacks de progression et la capture des erreurs.

```python
import os
from typing import List, Optional

from method_protocol import MethodProtocol, ProcessInfo
# Pas de sys.path.insert : la racine du projet est déjà sur sys.path quand le
# loader importe la méthode.


class MyMethod(MethodProtocol):
    def get_name(self) -> str:
        return "My Custom Method"

    def get_processes(self) -> List[ProcessInfo]:
        # file_extensions décide quels fichiers arrivent dans process_file()
        return [
            ProcessInfo(
                name="PROCESS_A",
                description="Description du process A",
                file_extensions=[".txt", ".dat"],
            ),
            ProcessInfo(
                name="PROCESS_B",
                description="Description du process B",
                file_extensions=[".csv"],
            ),
        ]

    def process_file(self, filepath: str, process: str,
                     params: Optional[dict] = None) -> Optional[str]:
        """Traite UN fichier pour UN process.

        - renvoyer le chemin de sortie -> succès
        - renvoyer None                -> fichier ignoré (pas un échec)
        - lever une exception          -> échec, le message est affiché à l'utilisateur
        """
        if process == "PROCESS_B":
            return None  # rien à faire pour ce process

        output_path = filepath.replace(".txt", ".csv")
        # ... votre traitement ...
        return output_path
```

**Aiguillage fichier → process** : si un fichier ne concerne qu'un process précis (ex.
distinguer CV d'OCV dans un `.mpt`), faites la détection dans `process_file` et renvoyez
`None` quand ça ne correspond pas.

**Surcharger `process_folder()`** n'est utile que si la méthode doit voir le dossier
entier (regroupement, état partagé entre fichiers) — cf. `tribolab_method.py`. Signature :
`process_folder(input_folder, selected_processes, callbacks=None, params=None)`.

### Étape 3 : Ajouter la description (optionnel, recommandé)

Créez un sous-dossier portant le même nom que votre script (sans `.py`) avec un fichier `description.md` :

```
Methods/
├── my_method.py
└── my_method/
    └── description.md
```

Format du `description.md` :
```markdown
# Nom de la méthode

## Input
- Fichiers attendus (format, encodage, extensions)

## Output
- Fichiers produits (format, emplacement)

## Étapes
1. Première étape
2. Deuxième étape
3. ...
```

Ce fichier est la **seule source de vérité** pour le texte d'une méthode livrée : c'est ce
qu'affiche l'interface (clic sur le nom de la méthode) et ce que contient le ZIP.

### Étape 4 : Déployer la méthode

Copiez le `.py` dans `Methods/` puis cliquez sur **🔄** dans le header (admin) — **pas de
redémarrage**. Le bouton appelle `POST /api/methods/reload`, qui rescanne le dossier ; le
loader ré-exécute les modules, donc les scripts **modifiés** sont pris aussi.

Si le script plante à l'import, l'erreur s'affiche sous la table (`SyntaxError`,
`ImportError`, …) au lieu de faire disparaître la méthode en silence.

> **Exception** : modifier `spectro_common.py` ou `method_protocol.py` — importés par les
> méthodes, donc gardés en cache par Python — demande toujours un vrai
> `Restart-Service DataToCSV`.

## Proposer une méthode & statuts (workflow non-dev → admin)

Un utilisateur non-développeur peut **décrire** la méthode qu'il souhaite ; un admin code ensuite le script.

- Bouton **« + Propose method »** sous la table → crée un dossier `Methods/<slug>/meta.json` (statut `requested`) et ouvre un **pad Etherpad** (via padbridge) pour rédiger la description.
- Chaque méthode porte un **statut** : `requested` → `in_progress` → `validated` (exécutable) / `rejected`. Les méthodes non validées s'affichent avec un badge mais ne sont pas exécutables.
- **Le pad n'est qu'un brouillon.** Quand l'admin code la méthode, il recopie le texte du
  pad dans `Methods/<slug>/description.md` : c'est ce fichier, versionné avec le script,
  qui devient la description affichée et livrée dans le ZIP. Le pad de description sort
  alors du circuit (le pad de **commentaires**, lui, reste actif pour toutes les méthodes).
- **Admin** : bouton « Admin » dans le header + token (`ADMIN_TOKEN`, **obligatoire** : le backend refuse de démarrer sans) → un menu déroulant permet de changer le statut. Le token est envoyé via le header `X-Admin-Token`.

## Dépendances

- Python 3.12 avec FastAPI, uvicorn (+ Polars/NumPy pour Tribolab)
- Node.js 18+ (frontend)

```bash
pip install -r requirements.txt          # un seul fichier, à la racine
cd web/frontend && npm install
```

## Tests

```bash
python -m pytest                 # backend + méthodes (tests/)
```
`tests/conftest.py` met la racine, `Methods/` et `web/backend/` sur `sys.path` — les
tests n'ont pas besoin du serveur ni du share.

Pour le frontend, la compilation TypeScript sert de test (`strict` est activé) :
```powershell
wsl bash -lc "cd /mnt/d/restart/00_Le_Code/01_data_to_csv/251118/web/frontend && npm run build"
```

## Architecture technique

### Protocol Pattern
L'application utilise une **interface abstraite** (`MethodProtocol`) pour permettre l'ajout de nouvelles méthodes sans modifier le backend : déposer un `.py` dans `Methods/` suffit.

`MethodProtocol` n'impose que `get_name()` et `get_processes()`. Il fournit un
`process_folder()` par défaut qui apparie chaque process sélectionné avec les fichiers de
son `file_extensions`, appelle `process_file()` sur chaque paire et gère progression et
erreurs — soit ~60 lignes que chaque méthode n'a plus à recopier. Les cinq méthodes
actuelles surchargent encore `process_folder()` (code historique) et fonctionnent
inchangées.

### Threading & cycle de vie d'un job
- `threading.Thread` via `job_runner.py`, avec bridge vers `asyncio.Queue` pour le streaming SSE.
- **L'état final du job est écrit par `run_job`, pas par le lecteur SSE.** Conséquence :
  fermer l'onglet pendant un traitement ne perd plus le résultat — le job passe à `done`
  et son ZIP reste téléchargeable. Un SSE ouvert *après* la fin rejoue l'événement
  terminal au lieu de bloquer.
- `cleanup_old_jobs` (toutes les 5 min) supprime les jobs terminés de plus d'1 h **et**
  leur dossier d'upload. Rien ne s'accumule dans `UPLOAD_ROOT`.

### Sécurité
Le service est sur le LAN, sans TLS ni authentification utilisateur. Les garde-fous en place :
- **Confinement des chemins** : `POST /api/process` n'accepte qu'un dossier renvoyé par
  `/api/upload` (sous `UPLOAD_ROOT`). Sans ça, le corps de la requête choisissait
  n'importe quel dossier à lire **et écrire** sur le serveur, et le ZIP le rendait.
- **CORS** restreint via `ALLOWED_ORIGINS` (défaut : `http://mn-panda` + localhost dev).
- **`ADMIN_TOKEN` obligatoire**, comparé avec `secrets.compare_digest`. Il garde
  `PATCH /api/methods/{name}/status` et `POST /api/methods/reload`.
- Il n'y a **plus de route d'upload de `.py`** : elle écrivait un fichier au nom non
  assaini dans un dossier que `MethodLoader` importe et exécute, sans vérifier de token.
  Pour ajouter une méthode, on dépose le fichier sur le serveur et on clique 🔄 —
  `/methods/reload` recharge du code **déjà présent sur le disque**, il n'en fait pas
  arriver par HTTP.

### Callbacks
Les méthodes utilisent des **callbacks** pour communiquer la progression :
- `on_file_start(filename)` : Début du traitement d'un fichier
- `on_file_complete(result)` : Fin du traitement (succès/échec)
- `on_progress(current, total)` : Mise à jour de la progression
- `on_log(message)` : Message de log

### Dynamic Loading
Le `MethodLoader` scanne dynamiquement le dossier `Methods/` et importe les modules Python implémentant `MethodProtocol`.

### Paramètres de méthode (web)
Les méthodes nécessitant des paramètres utilisateur (ex: Tribolab) peuvent override `get_parameters_schema()` pour retourner un schéma JSON. Le frontend génère automatiquement un formulaire à partir de ce schéma.

### API web
| Route | Méthode | Description |
|-------|---------|-------------|
| `/api/methods` | GET | Liste des méthodes, processus et **statut** |
| `/api/methods/reload` | POST | Rescanner `Methods/` sans redémarrer (**admin**) → `{loaded, errors}` |
| `/api/methods/{name}/schema` | GET | Schéma de paramètres |
| `/api/methods/{name}/description` | GET | Description, lue dans `description.md` |
| `/api/methods/{name}/pad` | GET | URL du pad de **commentaires** (le crée sur le share s'il manque) |
| `/api/methods/{name}/download` | GET | ZIP du script + description |
| `/api/methods/request` | POST | Proposer une nouvelle méthode (crée meta.json + lien Etherpad) |
| `/api/methods/{name}/status` | PATCH | Changer le statut d'une méthode (**admin**, header `X-Admin-Token`) |
| `/api/upload` | POST | Uploader des fichiers (multipart) → renvoie le dossier temp serveur `{path, files}` |
| `/api/process` | POST | Lancer un traitement (source `local` = dossier temp uploadé) |
| `/api/progress/{job_id}` | GET (SSE) | Progression en temps réel |
| `/api/results/{job_id}` | GET | Résultats finaux |
| `/api/results/{job_id}/download` | GET | ZIP des CSV générés (streamé) |
| `/api/health` | GET | `status`, `methods_loaded`, **`load_errors`**, `active_jobs` |

## Exemple : Biologic MPT Extractor

Cette méthode extrait des données depuis les fichiers `.mpt` générés par le logiciel Biologic EC-Lab.

**Format d'entrée :**
- Fichiers `.mpt` avec encodage Latin-1
- Séparateur de colonnes : tabulation (`\t`)
- En-têtes de colonnes prédéfinis (mode, time/s, Ewe/V, etc.)

**Format de sortie :**
- Fichiers `.csv` avec encodage UTF-8
- Séparateur : point-virgule (`;`)
- Format numérique : européen (`,` pour les décimales)

**Détection automatique :**
- Les fichiers contenant "OCV" dans leur nom sont traités comme OCV
- Les fichiers contenant "CV" dans leur nom sont traités comme CV
- Les autres fichiers sont ignorés

## Troubleshooting

### Une méthode manque dans la liste
Une méthode qui plante à l'import ne s'affiche pas. **Connectez-vous en admin** : les
erreurs de chargement s'affichent sous la table, avec le nom du fichier et l'exception.
Corrigez, cliquez 🔄, l'erreur disparaît.

En ligne de commande, la même info :
```powershell
Invoke-RestMethod http://127.0.0.1:8098/api/health
```
C'est comme ça qu'on a vu qu'`origalys_method` ne se chargeait plus faute de `chardet` —
installer la dépendance manquante (`pip install -r requirements.txt`) puis, celle-ci
n'étant pas un simple script de `Methods/`, `Restart-Service DataToCSV`.

### Le service refuse de démarrer
S'il s'arrête aussitôt lancé, vérifier `ADMIN_TOKEN` sur le service :
```powershell
nssm get DataToCSV AppEnvironmentExtra
nssm set DataToCSV AppEnvironmentExtra ADMIN_TOKEN=<secret>
```

### "Cannot read file"
- Vérifiez que le fichier existe et est accessible
- Vérifiez l'encodage du fichier (Latin-1 pour les `.mpt`)

### "Header not found"
- Vérifiez que le fichier contient bien les colonnes requises
- Vérifiez le format du fichier (séparateurs, structure)

### L'upload échoue ou « Files (N) » reste vide
- Vérifier que le backend répond et que `/api/upload` existe (version récente du backend) : `Restart-Service DataToCSV` (admin) pour charger le nouveau code.
- Fichiers volumineux : nginx doit autoriser la taille (`client_max_body_size 1024m` sur `/data_to_csv/api/`, déjà configuré).

### Le traitement ne démarre pas / pas de progression
- Vérifier que le backend répond : `Invoke-RestMethod http://127.0.0.1:8098/api/health` → `status: ok`.
- La progression passe par du SSE : nginx doit avoir `proxy_http_version 1.1` + `proxy_buffering off` sur `/data_to_csv/api/` (déjà configuré).
