import os
import json

def ensure_default_alert_config(config_path="database/alert_config.json"):
    """
    Assure qu'un fichier de configuration des alertes par défaut existe.
    Si le fichier n'existe pas, il est créé avec les valeurs par défaut.
    """
    if not os.path.exists(config_path):
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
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
        try:
            with open(config_path, 'w') as f:
                json.dump(default_config, f, indent=2)
            print(f"[Alerts Patch] Fichier de configuration des alertes par défaut créé à: {config_path}")
        except Exception as e:
            print(f"[Alerts Patch] Erreur lors de la création du fichier de configuration: {e}")

# Exemple d'utilisation (peut être appelé au démarrage de l'application)
if __name__ == "__main__":
    ensure_default_alert_config()
