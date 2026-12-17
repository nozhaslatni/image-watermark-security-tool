import hashlib
import sqlite3
import time

WORDLIST = [
    "password", "123456", "admin", "admin123", "1234",
    "azerty", "qwerty", "biometric", "tekup", "slatni",
    "ferdaows", "0000", "root", "toor", "pass",
    "Admin", "Admin123", "admin1234", "123456789", "abc123"
]

DB_PATH = "database/access_control.db"

def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()

def get_stored_hash(username):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT password_hash FROM admin_users WHERE username = ?",
            (username,)
        )
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else None
    except sqlite3.Error as e:
        print(f"Erreur DB : {e}")
        return None

def brute_force_attack(target_username):
    print("=" * 55)
    print("   SIMULATION ATTAQUE FORCE BRUTE — BiometricACS")
    print("=" * 55)
    print(f"  Cible           : {target_username}")
    print(f"  Taille wordlist : {len(WORDLIST)} mots de passe")
    print(f"  Methode hash    : SHA-256 (sans salt)")
    print("=" * 55)

    stored_hash = get_stored_hash(target_username)

    if not stored_hash:
        print(f"\n[!] Utilisateur '{target_username}' introuvable en base.")
        return

    print(f"\n[+] Hash recupere en base : {stored_hash[:20]}...")
    print(f"[+] Debut de l'attaque...\n")

    start = time.time()
    found = False

    for i, password in enumerate(WORDLIST):
        attempt_hash = sha256(password)
        match = "✅ MATCH" if attempt_hash == stored_hash else "✗"
        print(f"  [{i+1:02}/{len(WORDLIST)}] '{password:<15}' → {attempt_hash[:20]}... {match}")
        time.sleep(0.05)

        if attempt_hash == stored_hash:
            elapsed = time.time() - start
            print("\n" + "=" * 55)
            print(f"  MOT DE PASSE TROUVE : '{password}'")
            print(f"  Tentatives          : {i+1} / {len(WORDLIST)}")
            print(f"  Temps total         : {elapsed:.3f} secondes")
            print(f"  Blocage declenche   : AUCUN (rate limiting absent)")
            print("=" * 55)
            found = True
            break

    if not found:
        elapsed = time.time() - start
        print("\n" + "=" * 55)
        print(f"  Mot de passe non trouve dans la wordlist")
        print(f"  Tentatives : {len(WORDLIST)} | Temps : {elapsed:.3f}s")
        print("=" * 55)

    print("\n--- VULNERABILITES DETECTEES ---")
    print("  Pas de salt         -> rainbow table possible")
    print("  Pas de rate limiting -> tentatives illimitees")
    print("  Pas de lockout      -> compte jamais bloque")
    print("\n--- CONTRE-MESURES RECOMMANDEES ---")
    print("  Utiliser bcrypt / PBKDF2 avec salt aleatoire")
    print("  Limiter a 3 tentatives puis blocage 30 secondes")
    print("  Logger chaque tentative echouee")
    print("-" * 55)

if __name__ == "__main__":
    brute_force_attack("admin")
    input("\nAppuie sur Entree pour fermer...")