#!/usr/bin/env python3
"""Write App/fr.lproj and Widgets/fr.lproj Localizable.strings, and list untranslated UI text.

usage: python tools/localize_fr.py        (exits 1 when a string shown in the UI has no French)
"""
import glob
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

FR = {
    # Main screen
    "Stardive": "Stardive",
    "Settings": "Réglages",
    "Tap Talk, then leave the app and speak.": "Touchez Parler, quittez l’app et parlez.",
    "Talk": "Parler",
    "Stop": "Arrêter",
    "Cancel": "Annuler",
    "Stopping…": "Arrêt…",
    "Actions": "Actions",
    "Voice input": "Entrée vocale",
    "Automatic": "Automatique",
    "Apple Speech": "Apple Speech",
    "Soniox Realtime": "Soniox temps réel",
    "OpenRouter · Live (alpha)": "OpenRouter · En direct (alpha)",
    "OpenRouter · After a pause": "OpenRouter · Après une pause",
    "Stop the session to change models.": "Arrêtez la session pour changer de modèle.",
    "Automatic uses Soniox when a key is available, otherwise Apple Speech.": "Automatique utilise Soniox si une clé est enregistrée, sinon Apple Speech.",
    "Apple Speech uses on-device recognition when available.": "Apple Speech reconnaît la voix sur l’iPhone quand c’est possible.",
    "Live transcription with your Soniox key.": "Transcription en direct avec votre clé Soniox.",
    "Live audio goes to OpenRouter. Requires Realtime access and bills while connected.": "L’audio part en direct vers OpenRouter. Nécessite l’accès Realtime, facturé pendant la connexion.",
    "OpenRouter transcribes each command after you pause. Use the Stop button for an immediate stop.": "OpenRouter transcrit chaque commande après une pause. Utilisez le bouton Arrêter pour stopper tout de suite.",
    "DeepSeek first, then GPT if needed": "DeepSeek d’abord, puis GPT si besoin",
    # Status (app and Dynamic Island)
    "Idle": "En attente",
    "Starting": "Démarrage",
    "Listening": "J’écoute",
    "Thinking": "Je réfléchis",
    "Tapping": "Je touche",
    "Typing": "J’écris",
    "Entering": "Je valide",
    "Scrolling": "Je fais défiler",
    "Going Home": "Retour à l’accueil",
    "Opening %@": "J’ouvre %@",
    "Waiting": "J’attends",
    "Confirming": "Confirmation",
    "Answering": "Je réponds",
    "Done": "Terminé",
    "Stopped": "Arrêté",
    "Cancelled": "Annulé",
    "Model Error": "Erreur du modèle",
    "Phone Error": "Erreur du téléphone",
    "Step Limit": "Trop d’étapes",
    "Mic paused": "Micro en pause",
    "Waiting for microphone input.": "En attente du micro.",
    "Pairing": "Appairage",
    "Allow the pairing request notification from the runner.": "Autorisez la notification d’appairage du runner.",
    "Say what you want done.": "Dites ce que vous voulez faire.",
    "Cancel (%lld)": "Annuler (%lld)",
    # Errors
    "Microphone access was denied.": "L’accès au micro a été refusé.",
    "Speech recognition access was denied.": "L’accès à la reconnaissance vocale a été refusé.",
    "Speech recognition is not available for this language.": "La reconnaissance vocale n’est pas disponible pour cette langue.",
    "Turn on Local AI or add an OpenRouter API key in Settings to start.": "Activez l’IA locale ou ajoutez une clé OpenRouter dans les Réglages pour commencer.",
    "Missing %@ API key. Add it in Settings or choose another model.": "Clé %@ manquante. Ajoutez-la dans les Réglages ou choisissez un autre modèle.",
    "Enter your computer’s address and a model under Settings → Local AI, or turn Local AI off.": "Entrez l’adresse de votre ordinateur et un modèle dans Réglages → IA locale, ou désactivez l’IA locale.",
    # Settings
    "API Keys": "Clés API",
    "API Key": "Clé API",
    "Keys are stored in this iPhone’s Keychain.": "Les clés sont stockées dans le trousseau de cet iPhone.",
    "Language": "Langue",
    "Voice language": "Langue de la voix",
    "Stardive listens in this language. The app’s text follows the iPhone’s language.": "Stardive écoute dans cette langue. Les textes de l’app suivent la langue de l’iPhone.",
    "Models": "Modèles",
    "Safety": "Sécurité",
    "Skip action countdowns": "Sans compte à rebours",
    "Skip action countdowns?": "Supprimer les comptes à rebours ?",
    "Skip Countdowns": "Supprimer",
    "Stardive can send messages, post, make payments, or delete items immediately, even if it misunderstands you. You won’t have time to cancel. This stays on until you turn it off.":
        "Stardive pourra envoyer des messages, publier, payer ou supprimer immédiatement, même s’il vous comprend mal. Vous n’aurez pas le temps d’annuler. Ce réglage reste actif jusqu’à ce que vous le désactiviez.",
    "Actions run without a countdown. Turn this off to restore the time to cancel.": "Les actions se lancent sans compte à rebours. Désactivez pour retrouver le délai d’annulation.",
    "By default, Stardive gives you three seconds to cancel actions it identifies as risky.": "Par défaut, Stardive vous laisse trois secondes pour annuler les actions jugées risquées.",
    "Diagnostics": "Diagnostic",
    "Recent taps": "Derniers taps",
    "No recent taps": "Aucun tap récent",
    "Newest first. Each attempted tap shows the target, screen coordinates and age of the screen used to choose it. Up to 20 entries stay in memory until the app quits.":
        "Les plus récents en premier. Chaque tap indique la cible, les coordonnées et l’âge de l’écran utilisé. Jusqu’à 20 entrées restent en mémoire jusqu’à la fermeture de l’app.",
    "Clear tap history": "Effacer l’historique",
    "Actions and voice input": "Actions et entrée vocale",
    "Optional live transcription": "Transcription en direct (facultatif)",
    "Saved": "Enregistrée",
    "Add": "Ajouter",
    "New API key": "Nouvelle clé API",
    "Paste API key": "Collez la clé API",
    "Enter a single key without spaces.": "Entrez une seule clé, sans espace.",
    "Save Replacement": "Enregistrer le remplacement",
    "Save Key": "Enregistrer la clé",
    "Cancel Replacement": "Annuler le remplacement",
    "Saved in Keychain": "Enregistrée dans le trousseau",
    "Replace Key": "Remplacer la clé",
    "The saved key stays in use until you save its replacement.": "La clé actuelle reste utilisée tant que vous n’enregistrez pas la nouvelle.",
    "OpenRouter powers actions and can also transcribe your voice.": "OpenRouter pilote les actions et peut aussi transcrire votre voix.",
    "Soniox transcribes as you speak. Without a key, Automatic uses Apple Speech.": "Soniox transcrit pendant que vous parlez. Sans clé, Automatique utilise Apple Speech.",
    "Test Connection": "Tester la connexion",
    "Checks the key with %@ without sending audio or screenshots.": "Vérifie la clé auprès de %@ sans envoyer d’audio ni de capture.",
    "Get API key from %@": "Obtenir une clé chez %@",
    "Remove Key": "Supprimer la clé",
    "Remove %@ key?": "Supprimer la clé %@ ?",
    "Remove": "Supprimer",
    "This deletes the key from this iPhone. It won’t revoke it at %@.": "La clé est supprimée de cet iPhone, mais reste valide chez %@.",
    "Keychain": "Trousseau",
    "OK": "OK",
    "Couldn’t read the key. Reopen Settings and try again.": "Impossible de lire la clé. Rouvrez les Réglages et réessayez.",
    "Couldn’t remove the key. Try again.": "Impossible de supprimer la clé. Réessayez.",
    "Couldn’t save the key. Try again.": "Impossible d’enregistrer la clé. Réessayez.",
    "Connection successful. Key accepted.": "Connexion réussie. Clé acceptée.",
    "Access denied. Check the key and its permissions.": "Accès refusé. Vérifiez la clé et ses droits.",
    "Too many requests. Try again later.": "Trop de requêtes. Réessayez plus tard.",
    "Couldn’t verify this key. Try again later.": "Impossible de vérifier la clé. Réessayez plus tard.",
    "Couldn’t connect. Check your internet connection.": "Connexion impossible. Vérifiez votre accès à Internet.",
    # Local AI
    "Local AI": "IA locale",
    "On": "Activée",
    "Off": "Désactivée",
    "no model": "aucun modèle",
    "Run actions on your own computer": "Piloter avec votre propre ordinateur",
    "Free and private: use a model on your own computer through Ollama and Tailscale.": "Gratuit et privé : utilisez un modèle sur votre ordinateur, via Ollama et Tailscale.",
    "Actions run on your computer. The Actions choice below is used only as the OpenRouter fallback.": "Les actions sont décidées par votre ordinateur. Le choix Actions ci-dessous ne sert que de secours OpenRouter.",
    "Use Local AI for actions": "Utiliser l’IA locale",
    "Screenshots and your instructions go only to your computer. No API key or account is needed.": "Les captures d’écran et vos ordres ne vont qu’à votre ordinateur. Aucune clé ni compte n’est nécessaire.",
    "Computer": "Ordinateur",
    "The address of Ollama, LM Studio or another OpenAI-compatible server. With Tailscale, use the computer’s name from the Tailscale app.":
        "L’adresse d’Ollama, LM Studio ou d’un autre serveur compatible OpenAI. Avec Tailscale, utilisez le nom de l’ordinateur indiqué dans l’app Tailscale.",
    "Model": "Modèle",
    "Choose…": "Choisir…",
    "It must read images. Test Connection lists the models on the computer.": "Il doit savoir lire les images. Tester la connexion liste les modèles de l’ordinateur.",
    "Use OpenRouter if the computer fails": "Utiliser OpenRouter si l’ordinateur échoue",
    "Needs an OpenRouter key. Without one, a failed request stops the task.": "Nécessite une clé OpenRouter. Sans elle, une requête échouée arrête la tâche.",
    "When on, a screenshot can go to OpenRouter after a failure on the computer.": "Si activé, une capture peut partir vers OpenRouter après un échec de l’ordinateur.",
    "Enter an address such as http://my-pc.tail1234.ts.net:8434": "Entrez une adresse comme http://mon-pc.tail1234.ts.net:8434",
    "The computer answered, but not like an OpenAI-compatible server.": "L’ordinateur a répondu, mais pas comme un serveur compatible OpenAI.",
    "Connected, but the server has no models. Pull one first, e.g. ollama pull qwen3-vl:8b-instruct": "Connecté, mais le serveur n’a aucun modèle. Téléchargez-en un, par ex. ollama pull qwen3-vl:8b-instruct",
    "Connected. %ld model(s) found.": "Connecté. %ld modèle(s) trouvé(s).",
    "Couldn’t reach the computer. Check that it is on, that Ollama runs, and that Tailscale is connected on both devices.":
        "Ordinateur injoignable. Vérifiez qu’il est allumé, qu’Ollama tourne et que Tailscale est connecté sur les deux appareils.",
    # OpenRouter model and provider pickers
    "Action Model": "Modèle d’actions",
    "Routing": "Routage",
    "Provider": "Fournisseur",
    "Reasoning": "Raisonnement",
    "Updating OpenRouter models…": "Mise à jour des modèles OpenRouter…",
    "Providers unavailable. Retry": "Fournisseurs indisponibles. Réessayer",
    "OpenRouter base prices per 1M tokens. Images and provider rates can change the total.": "Prix de base OpenRouter pour 1 M de tokens. Les images et les tarifs des fournisseurs peuvent changer le total.",
    "Ultra Fast may cost more. Falls back to priority, then standard endpoints.": "Ultra rapide peut coûter plus cher. Repli sur les points d’accès prioritaires, puis standard.",
    "This provider overrides routing. Choose “Use routing preference” to reset it.": "Ce fournisseur remplace le routage. Choisissez « Use routing preference » pour revenir au réglage.",
    "Choosing a provider overrides routing for this model. If it’s unavailable, OpenRouter won’t try another provider. Rates are USD per 1M tokens.":
        "Choisir un fournisseur remplace le routage pour ce modèle. S’il est indisponible, OpenRouter n’en essaiera pas d’autre. Tarifs en USD pour 1 M de tokens.",
}

WIDGET_KEYS = {"Say what you want done.", "Cancel (%lld)", "Listening", "Thinking", "Done", "Stop", "Cancel", "Confirming"}


def escape(text):
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def write(path, keys):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("/* Generated by tools/localize_fr.py. Edit the table there. */\n\n")
        for key in sorted(keys):
            f.write(f'"{escape(key)}" = "{escape(FR[key])}";\n')


UI_CALL = re.compile(r'\b(?:Text|Label|Button|Toggle|Section|navigationTitle|NavigationLink|LabeledContent|Picker|TextField|SecureField|alert)\(\s*"((?:[^"\\]|\\.)*)"')
TR_CALL = re.compile(r'\btr\(')
LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"')


def tr_literals(source):
    """String literals inside tr( … ), following parentheses."""
    for m in TR_CALL.finditer(source):
        depth, i = 1, m.end()
        while depth and i < len(source):
            depth += {"(": 1, ")": -1}.get(source[i], 0)
            i += 1
        yield from LITERAL.findall(source[m.end():i - 1])


def ui_keys():
    found = set()
    for path in glob.glob(os.path.join(ROOT, "App", "*.swift")) + glob.glob(os.path.join(ROOT, "Widgets", "*.swift")):
        source = open(path, encoding="utf-8").read()
        for literal in list(UI_CALL.findall(source)) + list(tr_literals(source)):
            key = re.sub(r"\\\(seconds\)", "%lld", literal)
            key = re.sub(r"\\\([^)]*\)", "%@", key)
            if re.search(r"[A-Za-z]{2}", key) and "http" not in key[:5] and ":" not in key[:12] or key.startswith("Enter an address"):
                found.add(key)
    return found


if __name__ == "__main__":
    write(os.path.join(ROOT, "App", "fr.lproj", "Localizable.strings"), FR.keys())
    write(os.path.join(ROOT, "Widgets", "fr.lproj", "Localizable.strings"), WIDGET_KEYS)
    missing = sorted(k for k in ui_keys() if k not in FR and k not in ("Stardive",) and not k.startswith("%@"))
    for key in missing:
        print("missing:", key)
    sys.exit(1 if missing else 0)
