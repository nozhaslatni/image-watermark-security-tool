import sqlite3, json, base64, hmac, hashlib

SECRET = b"BiometricAccessSystem_SecretKey_2024"

def verifier(log_id):
    conn = sqlite3.connect("database/access_control.db")
    c = conn.cursor()
    c.execute("SELECT id,timestamp,user_name,employee_id,action,status,confidence,watermark_data FROM access_logs WHERE id=?", (log_id,))
    row = c.fetchone()
    conn.close()
    log_id2,ts,uname,empid,action,status,conf,wm = row
    log_data = {
        "id": int(log_id2),
        "timestamp": str(ts),
        "user_name": str(uname),
        "employee_id": str(empid),
        "action": str(action),
        "status": str(status),
        "confidence": float(round(float(conf), 10))
    }
    wm_dec = json.loads(base64.b64decode(wm))
    canonical = json.dumps(log_data, sort_keys=True, ensure_ascii=False)
    expected = hmac.new(SECRET, canonical.encode(), hashlib.sha256).hexdigest()
    valid = hmac.compare_digest(wm_dec.get("signature",""), expected)
    print(f"Log #{log_id2} | status={status} | confiance={conf:.3f}")
    print(f"Resultat : {'OK INTEGRE' if valid else 'ALTERATION DETECTEE !'}")
    print()

def modifier(log_id, nouveau_status):
    conn = sqlite3.connect("database/access_control.db")
    c = conn.cursor()
    c.execute("UPDATE access_logs SET status=? WHERE id=?", (nouveau_status, log_id))
    conn.commit()
    conn.close()
    print(f">>> Log #{log_id} modifie : status = {nouveau_status}")

print("="*50)
print("AVANT falsification - log #6 est UNKNOWN")
print("="*50)
verifier(6)

print("="*50)
print("Falsification : UNKNOWN -> AUTHORIZED")
print("="*50)
modifier(6, "AUTHORIZED")
verifier(6)

print("="*50)
print("Remise en etat original")
print("="*50)
modifier(6, "UNKNOWN")
verifier(6)

input("Appuie sur Entree pour fermer...")