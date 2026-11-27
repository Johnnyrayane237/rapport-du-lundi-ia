"""Étape 6 (facultative) : envoyer le rapport par e-mail.

Les accès se règlent dans des variables d'environnement (en local) ou dans les
« secrets » GitHub (en automatique). Rien n'est écrit dans le code.
Sans ces variables, l'envoi est simplement ignoré.
"""

from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage

VARIABLES = ["SMTP_HOTE", "SMTP_UTILISATEUR", "SMTP_MOT_DE_PASSE", "RAPPORT_DESTINATAIRES"]


def envoyer(sujet: str, html: str, texte: str) -> str:
    manquantes = [v for v in VARIABLES if not os.environ.get(v)]
    if manquantes:
        return "Envoi ignoré : variables absentes (" + ", ".join(manquantes) + ")"
    msg = EmailMessage()
    msg["Subject"], msg["From"] = sujet, os.environ["SMTP_UTILISATEUR"]
    msg["To"] = os.environ["RAPPORT_DESTINATAIRES"]
    msg.set_content(texte)
    msg.add_alternative(html, subtype="html")
    with smtplib.SMTP(os.environ["SMTP_HOTE"], int(os.environ.get("SMTP_PORT", "587"))) as serveur:
        serveur.starttls()
        serveur.login(os.environ["SMTP_UTILISATEUR"], os.environ["SMTP_MOT_DE_PASSE"])
        serveur.send_message(msg)
    return f"Rapport envoyé à {msg['To']}"
