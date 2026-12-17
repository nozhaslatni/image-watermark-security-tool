"""
Script de migration - Re-signe tous les logs existants avec le bon format de types.
À exécuter UNE SEULE FOIS après la mise à jour.

Usage: python fix_watermarks.py
"""

import sys
import os
import sqlite3
import json
import base64
import hashlib
import hmac
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Clé secrète (doit correspondre à celle dans watermark.py)
SECRET_KEY = b"BiometricAccessSystem_SecretKey_2024"


def resign_all_logs(db_path="database/access_control.db"):
    """Re-signe tous les logs avec les types corrects."""

    if not os.path.exists(db_path):
        print(f"❌ Base de données non trouvée: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Récupérer tous les logs
    cursor.execute("""
        SELECT id, timestamp, user_name, employee_id, action, status, confidence
        FROM access_logs
        ORDER BY id
    """)
    logs = cursor.fetchall()

    print(f"📋 {len(logs)} logs trouvés dans la base de données.")
    print("🔄 Re-signature en cours...\n")

    fixed = 0
    errors = 0

    for log in logs:
        log_id, timestamp, user_name, employee_id, action, status, confidence = log

        try:
            # ── Construire le dict avec types EXACTEMENT normalisés ──
            log_data = {
                "id":          int(log_id),
                "timestamp":   str(timestamp or ""),
                "user_name":   str(user_name or ""),
                "employee_id": str(employee_id or ""),   # toujours string
                "action":      str(action or ""),
                "status":      str(status or ""),
                "confidence":  float(round(float(confidence or 0), 10))
            }

            # Générer le canonical JSON (trié)
            canonical = json.dumps(log_data, sort_keys=True, ensure_ascii=False)

            # Calculer signature HMAC-SHA256
            signature = hmac.new(
                SECRET_KEY,
                canonical.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()

            # Calculer hash du contenu
            content_hash = hashlib.sha256(canonical.encode('utf-8')).hexdigest()

            # Créer le watermark
            watermark = {
                "version": "1.0",
                "algorithm": "HMAC-SHA256",
                "timestamp": datetime.now().isoformat(),
                "content_hash": content_hash,
                "signature": signature,
                "log_id_ref": log_id
            }

            watermark_encoded = base64.b64encode(
                json.dumps(watermark).encode('utf-8')
            ).decode('utf-8')

            # Mettre à jour en DB
            cursor.execute(
                "UPDATE access_logs SET watermark_data=?, watermark_verified=0 WHERE id=?",
                (watermark_encoded, log_id)
            )

            fixed += 1
            print(f"  ✅ Log #{log_id:3d} | {str(timestamp)[:19]:20s} | {str(user_name):15s} | {str(status):20s} | conf={float(confidence or 0):.3f}")

        except Exception as e:
            errors += 1
            print(f"  ❌ Log #{log_id} - Erreur: {e}")

    conn.commit()
    conn.close()

    print(f"\n{'='*60}")
    print(f"✅ Re-signature terminée!")
    print(f"   Logs corrigés : {fixed}")
    print(f"   Erreurs       : {errors}")
    print(f"{'='*60}")
    print("\n💡 Vous pouvez maintenant vérifier les tatouages dans l'application.")
    print("   Tous les logs existants seront désormais VALIDES.")
    print("   Modifiez un champ pour tester la détection d'altération.")


def verify_all_logs(db_path="database/access_control.db"):
    """Vérifie tous les logs après migration."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, timestamp, user_name, employee_id, action, status,
               confidence, watermark_data
        FROM access_logs ORDER BY id
    """)
    logs = cursor.fetchall()
    conn.close()

    print(f"\n🔍 Vérification de {len(logs)} logs...\n")
    all_ok = True

    for log in logs:
        log_id, ts, uname, empid, action, status, conf, wm_data = log

        if not wm_data:
            print(f"  ⚠️  Log #{log_id} - Pas de tatouage")
            continue

        try:
            wm_decoded = json.loads(base64.b64decode(wm_data))

            log_data = {
                "id":          int(log_id),
                "timestamp":   str(ts or ""),
                "user_name":   str(uname or ""),
                "employee_id": str(empid or ""),
                "action":      str(action or ""),
                "status":      str(status or ""),
                "confidence":  float(round(float(conf or 0), 10))
            }

            canonical = json.dumps(log_data, sort_keys=True, ensure_ascii=False)
            expected_sig = hmac.new(SECRET_KEY, canonical.encode(), hashlib.sha256).hexdigest()
            expected_hash = hashlib.sha256(canonical.encode()).hexdigest()

            sig_ok = hmac.compare_digest(wm_decoded.get("signature",""), expected_sig)
            hash_ok = wm_decoded.get("content_hash","") == expected_hash
            valid = sig_ok and hash_ok

            if not valid:
                all_ok = False

            icon = "✅" if valid else "❌"
            print(f"  {icon} Log #{log_id:3d} | {str(uname):12s} | {str(status):20s} | {'VALIDE' if valid else 'ALTÉRÉ'}")

        except Exception as e:
            print(f"  ❌ Log #{log_id} - Erreur: {e}")
            all_ok = False

    print(f"\n{'='*60}")
    print(f"Résultat global: {'✅ TOUS VALIDES' if all_ok else '⚠️  Certains logs ont des problèmes'}")
    print(f"{'='*60}")


if __name__ == "__main__":
    print("=" * 60)
    print("  MIGRATION DES TATOUAGES - BiometricACS")
    print("=" * 60)
    print()

    resign_all_logs()
    verify_all_logs()
