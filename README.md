# 🔐 Système de Contrôle d'Accès Biométrique avec Tatouage des Logs
### Module Biométrie & Tatouage - ING-4-SSIRF | Hamdi Chebbi

---

## 📋 Description

Application de contrôle d'accès par **reconnaissance faciale** intégrant
un mécanisme de **tatouage numérique** pour garantir l'intégrité des
journaux d'accès.

---

## ✅ Fonctionnalités

| Fonctionnalité | Description |
|---|---|
| 🎥 Reconnaissance faciale | Détection et identification en temps réel via OpenCV + LBP |
| 👥 Gestion utilisateurs | Ajout, modification, suppression, autorisation |
| 🖊️ Tatouage des logs | HMAC-SHA256 sur chaque entrée de log |
| 🖼️ Tatouage LSB images | Watermark LSB sur les captures d'intrus |
| 🚨 Alertes | Notification en cas d'accès non autorisé ou d'intrusion |
| 📋 Historique | Consultation des logs avec vérification d'intégrité |
| 📊 Rapport d'intégrité | Score d'intégrité sur l'ensemble des logs |

---

## 🚀 Installation

### 1. Prérequis
- Python 3.9 ou supérieur
- Webcam USB ou intégrée

### 2. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 3. Lancer l'application
```bash
python main.py
```

---

## 🔑 Connexion par défaut

| Champ | Valeur |
|---|---|
| Identifiant | `admin` |
| Mot de passe | `admin123` |

---

## 🏗️ Architecture

```
biometric_access_system/
├── main.py                          # Point d'entrée
├── requirements.txt                 # Dépendances
├── modules/
│   ├── database.py                  # Gestion SQLite
│   ├── face_recognition_module.py   # Reconnaissance LBP + OpenCV
│   ├── watermark.py                 # Moteur HMAC-SHA256 + LSB
│   ├── alerts.py                    # Système d'alertes
│   └── gui.py                       # Interface Tkinter
├── database/
│   └── access_control.db            # Base SQLite (créée auto)
├── assets/
│   └── faces/                       # Photos enregistrées
└── logs_watermarked/                # Captures tatouées des intrus
```

---

## 🔧 Technologies

| Composant | Technologie |
|---|---|
| Interface | Python + Tkinter |
| Reconnaissance | OpenCV + LBP Features |
| Tatouage logs | HMAC-SHA256 (hmac + hashlib) |
| Tatouage images | LSB (Least Significant Bit) |
| Base de données | SQLite3 |
| Notifications | Email SMTP (optionnel) |

---

## 📝 Types d'acteurs

1. **Utilisateur autorisé** → Accès enregistré + log tatoué ✅
2. **Utilisateur connu non autorisé** → Alerte + log tatoué + capture LSB ⚠️
3. **Imposteur (inconnu)** → Alarme + capture tatouée + notification 🚨

---

## 🔍 Vérification du Tatouage

Le tatouage numérique garantit l'intégrité des logs :
- Chaque log est signé avec **HMAC-SHA256**
- Le hash du contenu est stocké dans le watermark
- Toute modification du log invalide la signature
- Le module de vérification compare la signature attendue vs stockée

Pour les images de captures :
- Le watermark **LSB** est embeddé dans les bits de poids faible
- Le message contient : ID log, timestamp, nom, statut, confiance
- Vérifiable par extraction LSB

---

## ⚠️ Conformité RGPD

- Les encodages biométriques sont stockés en base de données locale
- Aucune donnée n'est envoyée à des serveurs tiers
- Les captures d'intrus sont stockées localement dans `logs_watermarked/`
- Les emails d'alerte nécessitent une configuration explicite

---

*Projet réalisé dans le cadre du module Biométrie & Tatouage Numérique - ING-4-SSIRF*
