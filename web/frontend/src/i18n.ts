/** UI strings, FR + EN. No imports on purpose: the store uses translate() too,
 *  and importing the store here would make a cycle. The useT() hook lives in
 *  appStore.ts, next to the `lang` state it reads. */

export type Lang = "fr" | "en";

const EN = {
  // Header
  adminLogin: "Admin login",
  adminLogout: "Log out of admin",
  token: "Token",
  login: "Log in",
  toLightMode: "Switch to light mode",
  toDarkMode: "Switch to dark mode",
  switchLang: "Passer en français",
  reloadMethods: "Rescan Methods/ (no restart needed)",
  reloadDone: "{n} method(s) loaded",
  reloadFailed: "Reload failed: {msg}",
  loadErrorsTitle: "Scripts that failed to load:",

  // Common
  cancel: "Cancel",
  close: "Close",
  ok: "OK",
  downloadZip: "Download ZIP",

  // Input
  chooseFiles: "📄 Choose files",
  chooseFolder: "📁 Choose folder",
  chooseFilesTitle: "Choose files from your PC",
  chooseFolderTitle: "Choose a folder from your PC",
  uploading: "Uploading {n} file(s)...",
  filesReady: "{n} file(s) ready",
  uploadFailed: "Upload failed",
  filesCount: "Files ({n})",

  // Method table
  noMethods: "No methods loaded",
  colMethod: "Method",
  colProcess: "Process",
  openInEtherpad: "Open in Etherpad",
  actions: "Actions",
  changeStatus: "Change status",
  requestedBy: "by {name}",
  showHidden: "Show hidden methods",
  statusUpdateFailed: "Status update failed: {msg}",
  menuComment: "💬 Comment",
  statusRequested: "requested",
  statusInProgress: "in progress",
  statusValidated: "validated",
  statusRejected: "rejected",
  statusHidden: "hidden",
  badgeRequested: "Requested",
  badgeInProgress: "In progress",
  badgeRejected: "Rejected",
  badgeHidden: "Hidden",

  // Method detail
  loading: "Loading...",
  noDescription: "No description available",

  // Run
  run: "Run",
  proposeMethod: "+ Propose method",
  emptyHint: "Select methods and processes, then click Run",
  loadMethodsFailed: "Could not load methods: {msg}",

  // Progress
  processing: "Processing... {current}/{total}",
  complete: "Complete",
  jobError: "Error: {msg}",
  unknownError: "unknown",
  dismiss: "Dismiss",
  logProcessing: "Processing: {file}",
  logOk: "OK",
  logFail: "FAIL",
  logError: "ERROR",

  // Results
  resultsSummary: "Results: {ok} success, {failed} failed",
  colFile: "File",
  colStatus: "Status",
  colOutputError: "Output / Error",

  // Params
  paramsTitle: "Processing parameters",

  // Propose a method
  proposeTitle: "Propose a new method",
  methodName: "Method name",
  methodNamePlaceholder: "e.g. XRD Analysis",
  yourNameOptional: "Your name (optional)",
  namePlaceholder: "e.g. Jean",
  creating: "Creating...",
  createAndOpenPad: "Create & open Etherpad",

  // Name dialog
  yourName: "Your name",
  shownWithComments: "Shown next to your comments",
  openPad: "Open pad",
};

const FR: Record<keyof typeof EN, string> = {
  adminLogin: "Connexion admin",
  adminLogout: "Se déconnecter",
  token: "Token",
  login: "Se connecter",
  toLightMode: "Passer en mode clair",
  toDarkMode: "Passer en mode sombre",
  switchLang: "Switch to English",
  reloadMethods: "Rescanner Methods/ (sans redémarrage)",
  reloadDone: "{n} méthode(s) chargée(s)",
  reloadFailed: "Échec du rechargement : {msg}",
  loadErrorsTitle: "Scripts qui n'ont pas pu être chargés :",

  cancel: "Annuler",
  close: "Fermer",
  ok: "OK",
  downloadZip: "Télécharger le ZIP",

  chooseFiles: "📄 Choisir des fichiers",
  chooseFolder: "📁 Choisir un dossier",
  chooseFilesTitle: "Choisir des fichiers sur votre PC",
  chooseFolderTitle: "Choisir un dossier sur votre PC",
  uploading: "Envoi de {n} fichier(s)…",
  filesReady: "{n} fichier(s) prêt(s)",
  uploadFailed: "Échec de l'envoi",
  filesCount: "Fichiers ({n})",

  noMethods: "Aucune méthode chargée",
  colMethod: "Méthode",
  colProcess: "Process",
  openInEtherpad: "Ouvrir dans Etherpad",
  actions: "Actions",
  changeStatus: "Changer le statut",
  requestedBy: "par {name}",
  showHidden: "Afficher les méthodes masquées",
  statusUpdateFailed: "Échec du changement de statut : {msg}",
  menuComment: "💬 Commenter",
  statusRequested: "demandée",
  statusInProgress: "en cours",
  statusValidated: "validée",
  statusRejected: "refusée",
  statusHidden: "masquée",
  badgeRequested: "Demandée",
  badgeInProgress: "En cours",
  badgeRejected: "Refusée",
  badgeHidden: "Masquée",

  loading: "Chargement…",
  noDescription: "Aucune description disponible",

  run: "Lancer",
  proposeMethod: "+ Proposer une méthode",
  emptyHint: "Sélectionnez une méthode et ses process, puis cliquez sur Lancer",
  loadMethodsFailed: "Impossible de charger les méthodes : {msg}",

  processing: "Traitement… {current}/{total}",
  complete: "Terminé",
  jobError: "Erreur : {msg}",
  unknownError: "inconnue",
  dismiss: "Fermer",
  logProcessing: "Traitement : {file}",
  logOk: "OK",
  logFail: "ÉCHEC",
  logError: "ERREUR",

  resultsSummary: "Résultats : {ok} réussi(s), {failed} échoué(s)",
  colFile: "Fichier",
  colStatus: "Statut",
  colOutputError: "Sortie / Erreur",

  paramsTitle: "Paramètres de traitement",

  proposeTitle: "Proposer une nouvelle méthode",
  methodName: "Nom de la méthode",
  methodNamePlaceholder: "ex. Analyse DRX",
  yourNameOptional: "Votre nom (optionnel)",
  namePlaceholder: "ex. Jean",
  creating: "Création…",
  createAndOpenPad: "Créer et ouvrir Etherpad",

  yourName: "Votre nom",
  shownWithComments: "Affiché à côté de vos commentaires",
  openPad: "Ouvrir le pad",
};

const STRINGS: Record<Lang, Record<keyof typeof EN, string>> = { en: EN, fr: FR };

export type Key = keyof typeof EN;

/** Look up a string and fill its {placeholders}. */
export function translate(
  lang: Lang,
  key: Key,
  vars?: Record<string, string | number>
): string {
  let out = STRINGS[lang][key];
  if (vars) {
    for (const [k, v] of Object.entries(vars)) {
      out = out.replaceAll(`{${k}}`, String(v));
    }
  }
  return out;
}

/** Browser preference, overridden by the user's saved choice. */
export function defaultLang(): Lang {
  const saved = localStorage.getItem("lang");
  if (saved === "fr" || saved === "en") return saved;
  return navigator.language?.toLowerCase().startsWith("fr") ? "fr" : "en";
}
