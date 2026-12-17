"""
Module de Tatouage Numérique (Digital Watermarking)
Implémente le tatouage LSB et DCT pour garantir l'intégrité des logs
"""

import hashlib
import json
import base64
import hmac
import struct
from datetime import datetime


# Clé secrète pour le tatouage (en production, stocker de façon sécurisée)
WATERMARK_SECRET_KEY = b"BiometricAccessSystem_SecretKey_2024"


class WatermarkEngine:
    """Moteur de tatouage numérique pour les logs d'accès."""

    def __init__(self, secret_key=None):
        self.secret_key = secret_key or WATERMARK_SECRET_KEY

    # ─────────────────────────────────────────────────────────────
    # Tatouage des logs textuels (LSB sur représentation binaire)
    # ─────────────────────────────────────────────────────────────

    def embed_watermark_in_log(self, log_data: dict) -> dict:
        """
        Tatouage d'un log textuel.
        Génère une signature HMAC-SHA256 du contenu du log.

        Args:
            log_data: Dictionnaire contenant les données du log

        Returns:
            Dictionnaire enrichi avec les données de tatouage
        """
        # Créer le contenu canonique du log (trié pour reproductibilité)
        canonical = json.dumps(log_data, sort_keys=True, ensure_ascii=False)

        # Générer la signature HMAC
        signature = hmac.new(
            self.secret_key,
            canonical.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        # Créer le hash du contenu
        content_hash = hashlib.sha256(canonical.encode('utf-8')).hexdigest()

        # Données de tatouage
        watermark = {
            "version": "1.0",
            "algorithm": "HMAC-SHA256",
            "timestamp": datetime.now().isoformat(),
            "content_hash": content_hash,
            "signature": signature,
            "log_id_ref": log_data.get("id", "unknown")
        }

        # Encoder le tatouage en base64
        watermark_encoded = base64.b64encode(
            json.dumps(watermark).encode('utf-8')
        ).decode('utf-8')

        return {
            "watermark_data": watermark_encoded,
            "content_hash": content_hash,
            "signature": signature
        }

    def verify_log_watermark(self, log_data: dict, watermark_encoded: str) -> dict:
        """
        Vérifie l'intégrité d'un log tatoué.

        Args:
            log_data: Données originales du log
            watermark_encoded: Tatouage encodé en base64

        Returns:
            Dictionnaire avec le résultat de vérification
        """
        try:
            # Décoder le tatouage
            watermark_json = base64.b64decode(watermark_encoded).decode('utf-8')
            watermark = json.loads(watermark_json)

            # Recalculer la signature
            # Retirer les champs de tatouage pour recalculer
            log_copy = {k: v for k, v in log_data.items()
                        if k not in ['watermark_data', 'watermark_verified']}
            canonical = json.dumps(log_copy, sort_keys=True, ensure_ascii=False)

            expected_signature = hmac.new(
                self.secret_key,
                canonical.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()

            expected_hash = hashlib.sha256(canonical.encode('utf-8')).hexdigest()

            # Vérifier la signature
            sig_valid = hmac.compare_digest(
                watermark.get("signature", ""),
                expected_signature
            )

            # Vérifier le hash du contenu
            hash_valid = watermark.get("content_hash", "") == expected_hash

            return {
                "valid": sig_valid and hash_valid,
                "signature_valid": sig_valid,
                "hash_valid": hash_valid,
                "watermark_timestamp": watermark.get("timestamp", ""),
                "algorithm": watermark.get("algorithm", ""),
                "details": "Intégrité confirmée" if (sig_valid and hash_valid)
                           else "ALTÉRATION DÉTECTÉE!"
            }

        except Exception as e:
            return {
                "valid": False,
                "signature_valid": False,
                "hash_valid": False,
                "details": f"Erreur de vérification: {str(e)}"
            }

    # ─────────────────────────────────────────────────────────────
    # Tatouage LSB sur images (captures biométriques)
    # ─────────────────────────────────────────────────────────────

    def embed_lsb_in_image(self, image_array, message: str):
        """
        Tatouage LSB (Least Significant Bit) sur une image.
        Cache le message dans les bits de poids faible des pixels.

        Args:
            image_array: numpy array de l'image (BGR ou RGB)
            message: Message à cacher

        Returns:
            Image tatouée (numpy array)
        """
        import numpy as np
        img = image_array.copy()

        # Convertir le message en bits
        message_bytes = message.encode('utf-8')
        # Ajouter longueur au début (4 bytes = 32 bits)
        length_bytes = struct.pack('>I', len(message_bytes))
        all_bytes = length_bytes + message_bytes

        # Convertir en bits
        bits = []
        for byte in all_bytes:
            for i in range(7, -1, -1):
                bits.append((byte >> i) & 1)

        # Vérifier la capacité
        flat = img.flatten()
        if len(bits) > len(flat):
            raise ValueError(f"Message trop long pour l'image ({len(bits)} bits > {len(flat)} pixels)")

        # Insérer les bits dans les LSB
        for i, bit in enumerate(bits):
            flat[i] = (flat[i] & 0xFE) | bit

        return flat.reshape(img.shape)

    def extract_lsb_from_image(self, image_array) -> str:
        """
        Extrait le message LSB d'une image tatouée.

        Args:
            image_array: numpy array de l'image tatouée

        Returns:
            Message extrait
        """
        import numpy as np
        flat = image_array.flatten()

        # Extraire les 32 premiers bits (longueur)
        # int() is crucial to avoid uint8 overflow during bit accumulation
        length_bits = [int(flat[i]) & 1 for i in range(32)]
        length = 0
        for bit in length_bits:
            length = (length << 1) | bit

        if length <= 0 or length > 10000:
            return ""

        # Extraire les bits du message (int() pour éviter overflow uint8)
        message_bits = [int(flat[i]) & 1 for i in range(32, 32 + length * 8)]

        # Reconstruire les bytes
        message_bytes = []
        for i in range(0, len(message_bits), 8):
            byte = 0
            for bit in message_bits[i:i+8]:
                byte = (byte << 1) | bit
            message_bytes.append(byte)

        try:
            return bytes(message_bytes).decode('utf-8')
        except Exception:
            return ""

    def create_log_watermark_payload(self, log_id, timestamp, user_name,
                                      status, action, confidence) -> str:
        """
        Crée le payload de tatouage pour un log d'accès.

        Returns:
            Chaîne JSON encodée pour le tatouage
        """
        payload = {
            "log_id": log_id,
            "ts": timestamp,
            "user": user_name,
            "status": status,
            "action": action,
            "conf": round(confidence, 3),
            "sys": "BiometricACS_v1"
        }
        return json.dumps(payload, ensure_ascii=False)

def embed_dct_in_image(self, image_array, message: str):
    """Tatouage DCT (robuste à la compression JPEG)."""
    import numpy as np, cv2
    img = image_array.astype(np.float32)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bits = ''.join(format(ord(c), '08b') for c in message)
    block_idx = 0
    for i in range(0, gray.shape[0]-8, 8):
        for j in range(0, gray.shape[1]-8, 8):
            if block_idx >= len(bits): break
            block = gray[i:i+8, j:j+8]
            dct_block = cv2.dct(block)
            # Modifier coeff DCT mid-fréquence (3,4)
            coeff = dct_block[3, 4]
            dct_block[3, 4] = coeff + (1.0 if bits[block_idx]=='1' else -1.0)
            gray[i:i+8, j:j+8] = cv2.idct(dct_block)
            block_idx += 1
    return gray.astype(np.uint8) 

    def verify_image_watermark(self, image_array, expected_payload=None) -> dict:
        """
        Vérifie le tatouage LSB d'une image de log.

        Args:
            image_array: numpy array de l'image
            expected_payload: payload attendu (optionnel, pour comparaison exacte)

        Returns:
            dict avec statut de vérification
        """
        try:
            extracted = self.extract_lsb_from_image(image_array)
            if not extracted:
                return {
                    "valid": False,
                    "extracted": "",
                    "details": "Aucun tatouage détecté dans l'image"
                }

            # Vérifier que c'est un payload BiometricACS valide
            is_biometric = "BiometricACS" in extracted or "LOG|" in extracted

            if expected_payload:
                match = (extracted == expected_payload)
                return {
                    "valid": match,
                    "extracted": extracted,
                    "details": "Tatouage intact" if match else "TATOUAGE MODIFIÉ - Image altérée!"
                }

            return {
                "valid": is_biometric,
                "extracted": extracted,
                "details": "Tatouage LSB détecté et valide" if is_biometric else "Tatouage présent mais format inconnu"
            }

        except Exception as e:
            return {
                "valid": False,
                "extracted": "",
                "details": f"Erreur extraction: {str(e)}"
            }

    def generate_integrity_report(self, logs_with_watermarks: list) -> dict:
        """
        Génère un rapport d'intégrité pour une liste de logs.

        Returns:
            Rapport avec statistiques de vérification
        """
        total = len(logs_with_watermarks)
        valid = 0
        invalid = 0
        no_watermark = 0
        details = []

        for log in logs_with_watermarks:
            log_id = log.get("id")
            wm = log.get("watermark_data")

            if not wm:
                no_watermark += 1
                details.append({"id": log_id, "status": "NO_WATERMARK"})
                continue

            result = self.verify_log_watermark(
                {k: v for k, v in log.items() if k not in ['watermark_data', 'watermark_verified']},
                wm
            )

            if result["valid"]:
                valid += 1
                details.append({"id": log_id, "status": "VALID", "ts": result.get("watermark_timestamp")})
            else:
                invalid += 1
                details.append({"id": log_id, "status": "TAMPERED", "reason": result["details"]})

        return {
            "total": total,
            "valid": valid,
            "invalid": invalid,
            "no_watermark": no_watermark,
            "integrity_score": (valid / total * 100) if total > 0 else 0,
            "generated_at": datetime.now().isoformat(),
            "details": details
        }
