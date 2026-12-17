"""
Module d'Alertes et Notifications
Gère les alertes en cas d'accès non autorisé ou d'intrusion
"""

import os
import json
import smtplib
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from datetime import datetime


class AlertSystem:
    """Système d'alertes et notifications."""

    def __init__(self, config_path="database/alert_config.json"):
        self.config_path = config_path
        self.config = self._load_config()
        self.alert_callbacks = []  # Callbacks UI pour afficher les alertes

    def _load_config(self):
        """Charge la configuration des alertes."""
        default_config = {
            "email_enabled": False,
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_user": "",
            "smtp_password": "",
            "alert_recipients": [],
            "alert_sound": True,
            "log_alerts": True
        }

        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    return {**default_config, **json.load(f)}
            except Exception:
                pass
        return default_config

    def save_config(self, config):
        """Sauvegarde la configuration."""
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        self.config = config
        with open(self.config_path, 'w') as f:
            json.dump(config, f, indent=2)

    def register_callback(self, callback):
        """Enregistre un callback UI pour les alertes."""
        self.alert_callbacks.append(callback)

    def trigger_alert(self, alert_type, message, details=None, image_path=None):
        """
        Déclenche une alerte selon son type.

        Args:
            alert_type: 'UNAUTHORIZED', 'IMPOSTOR', 'SYSTEM'
            message: Message d'alerte
            details: Détails supplémentaires (dict)
            image_path: Chemin vers l'image de capture (optionnel)
        """
        alert = {
            "type": alert_type,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "details": details or {}
        }

        print(f"[ALERT] {alert_type}: {message}")

        # Notifier les callbacks UI
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                print(f"[ALERT] Erreur callback: {e}")

        # Envoyer email si configuré
        if self.config.get("email_enabled") and self.config.get("alert_recipients"):
            threading.Thread(
                target=self._send_email_alert,
                args=(alert, image_path),
                daemon=True
            ).start()

    def _send_email_alert(self, alert, image_path=None):
        """Envoie une alerte par email."""
        try:
            msg = MIMEMultipart('mixed')
            msg['Subject'] = f"[ALERTE SÉCURITÉ] {alert['type']} - Système de Contrôle d'Accès"
            msg['From'] = self.config['smtp_user']
            msg['To'] = ", ".join(self.config['alert_recipients'])

            # Corps HTML
            html_body = f"""
            <html><body style="font-family: Arial, sans-serif;">
            <div style="background: #ff0000; color: white; padding: 10px; border-radius: 5px;">
                <h2>⚠️ ALERTE DE SÉCURITÉ</h2>
            </div>
            <div style="padding: 20px; border: 1px solid #ddd; margin-top: 10px;">
                <p><strong>Type:</strong> {alert['type']}</p>
                <p><strong>Message:</strong> {alert['message']}</p>
                <p><strong>Horodatage:</strong> {alert['timestamp']}</p>
                <p><strong>Détails:</strong></p>
                <pre>{json.dumps(alert.get('details', {}), indent=2, ensure_ascii=False)}</pre>
            </div>
            <p style="color: gray; font-size: 12px;">
                Système de Contrôle d'Accès Biométrique - ING-4-SSIRF
            </p>
            </body></html>
            """

            msg.attach(MIMEText(html_body, 'html'))

            # Ajouter l'image si disponible
            if image_path and os.path.exists(image_path):
                with open(image_path, 'rb') as f:
                    img = MIMEImage(f.read())
                    img.add_header('Content-Disposition', 'attachment',
                                   filename=os.path.basename(image_path))
                    msg.attach(img)

            # Envoyer
            with smtplib.SMTP(self.config['smtp_host'], self.config['smtp_port']) as server:
                server.starttls()
                server.login(self.config['smtp_user'], self.config['smtp_password'])
                server.send_message(msg)

            print(f"[ALERT] Email envoyé à {self.config['alert_recipients']}")

        except Exception as e:
            print(f"[ALERT] Erreur envoi email: {e}")

    def get_alert_level(self, status):
        """Retourne le niveau d'alerte selon le statut."""
        levels = {
            "AUTHORIZED": "INFO",
            "UNAUTHORIZED_KNOWN": "WARNING",
            "UNKNOWN": "CRITICAL",
            "SYSTEM": "INFO"
        }
        return levels.get(status, "INFO")
