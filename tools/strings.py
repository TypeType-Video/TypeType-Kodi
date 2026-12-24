"""Writes the en_GB and fr_FR strings.po files from one table, so both languages always have the same ids."""
from pathlib import Path

STRINGS = [
    (30000, "Server", "Serveur"),
    (30001, "Server address", "Adresse du serveur"),
    (30002, "Sign in", "Se connecter"),
    (30003, "Sign out", "Se déconnecter"),
    (30004, "Maximum video quality", "Qualité vidéo maximale"),
    (30010, "Subscriptions", "Abonnements"),
    (30011, "Home", "Accueil"),
    (30012, "History", "Historique"),
    (30013, "Watch later", "À regarder plus tard"),
    (30014, "Favorites", "Favoris"),
    (30015, "Playlists", "Playlists"),
    (30016, "Search", "Rechercher"),
    (30017, "Services", "Services"),
    (30018, "Next page", "Page suivante"),
    (30019, "Go to the channel", "Aller à la chaîne"),
    (30020, "Search {0}", "Rechercher dans {0}"),
    (30021, "Resume from {0}", "Reprendre à {0}"),
    (30022, "Start from the beginning", "Reprendre au début"),
    (30023, "Signed in as {0}", "Connecté en tant que {0}"),
    (30024, "Signed out", "Déconnecté"),
    (30030, "Sign in to TypeType", "Connexion à TypeType"),
    (30031, "On your phone or computer, open {0} and enter this code:",
     "Sur ton téléphone ou ton ordinateur, ouvre {0} et saisis ce code :"),
    (30032, "The code expired. Try again.", "Le code a expiré. Réessaie."),
    (30033, "The sign-in was refused.", "La connexion a été refusée."),
    (30034, "Set the server address in the add-on settings first.",
     "Indique d'abord l'adresse du serveur dans les réglages de l'extension."),
    (30035, "This server does not allow signing in with a code.",
     "Ce serveur n'autorise pas la connexion avec un code."),
    (30036, "The server cannot be reached.", "Le serveur est injoignable."),
    (30037, "This address is not a TypeType server, or its version is not supported.",
     "Cette adresse n'est pas un serveur TypeType, ou sa version n'est pas prise en charge."),
    (30038, "Sign in from the add-on settings to see this.",
     "Connecte-toi depuis les réglages de l'extension pour voir cela."),
    (30039, "Nothing here yet.", "Rien ici pour l'instant."),
    (30040, "Something went wrong on the server.", "Le serveur a rencontré un problème."),
    (30041, "This video cannot be played here.", "Cette vidéo ne peut pas être lue ici."),
    (30042, "Too many sign-in attempts. Wait ten minutes, then try again.",
     "Trop de tentatives de connexion. Attends dix minutes, puis réessaie."),
    (30043, "The server could not create a sign-in code. If it is yours, check that its cache (Dragonfly) is running.",
     "Le serveur n'a pas pu créer de code de connexion. S'il est à toi, vérifie que son cache (Dragonfly) tourne."),
    (30050, "{0} took too long to answer. Try again in a moment.",
     "{0} a mis trop de temps à répondre. Réessaie dans un instant."),
    (30051, "{0} failed on this request. The problem is in the plugin, not in TypeType.",
     "{0} a échoué sur cette demande. Le problème vient du plugin, pas de TypeType."),
    (30052, "{0} is paused on this server after repeated failures. Try again later.",
     "{0} est en pause sur ce serveur après plusieurs échecs. Réessaie plus tard."),
    (30053, "{0} does not understand this link or request.", "{0} ne comprend pas ce lien ou cette demande."),
    (30054, "{0} does not offer this.", "{0} ne propose pas cela."),
    (30055, "The site {0} reads from is not answering right now.", "Le site que lit {0} ne répond pas pour l'instant."),
    (30056, "This no longer exists on the site {0} reads from.", "Ce contenu n'existe plus sur le site que lit {0}."),
    (30057, "The site {0} reads from refused the request.", "Le site que lit {0} a refusé la demande."),
    (30060, "YouTube blocks this age-restricted video on this server.",
     "YouTube bloque cette vidéo soumise à une limite d'âge sur ce serveur."),
    (30061, "This video needs a Google account. Connect one to your TypeType account on the website, then try again.",
     "Cette vidéo demande un compte Google. Connecte-en un à ton compte TypeType sur le site, puis réessaie."),
    (30062, "This video is for the channel's members only.", "Cette vidéo est réservée aux membres de la chaîne."),
    (30063, "This video is private.", "Cette vidéo est privée."),
    (30064, "This video is not available in the country of this server.",
     "Cette vidéo n'est pas disponible dans le pays de ce serveur."),
    (30065, "This video is paid content on YouTube.", "Cette vidéo est payante sur YouTube."),
    (30066, "This video is not available.", "Cette vidéo n'est pas disponible."),
    (30067, "YouTube: {0}", "YouTube : {0}"),
]

HEADER = '''# Kodi Media Center language file
# Addon Name: TypeType
# Addon id: plugin.video.typetype
msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\\n"
"Content-Transfer-Encoding: 8bit\\n"
"Language: {lang}\\n"
'''


def quote(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def write(root, folder, lang, translated):
    out = [HEADER.format(lang=lang)]
    for sid, en, fr in STRINGS:
        out.append(f'msgctxt "#{sid}"\nmsgid {quote(en)}\nmsgstr {quote(fr if translated else "")}\n')
    path = root / "resources" / "language" / folder / "strings.po"
    path.write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    write(root, "resource.language.en_gb", "en_GB", False)
    write(root, "resource.language.fr_fr", "fr_FR", True)
