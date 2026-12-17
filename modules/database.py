"""
Module de gestion de la base de données SQLite
Gère les utilisateurs, les logs d'accès et les watermarks
"""

import sqlite3
import os
import hashlib
from datetime import datetime


class DatabaseManager:
    """Gestionnaire de la base de données SQLite."""

    def __init__(self, db_path="database/access_control.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

    def get_connection(self):
        """Retourne une connexion à la base de données."""
        return sqlite3.connect(self.db_path)

    def initialize(self):
        """Initialise la structure de la base de données."""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Table des utilisateurs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                employee_id TEXT UNIQUE NOT NULL,
                role TEXT NOT NULL DEFAULT 'employee',
                authorized INTEGER NOT NULL DEFAULT 1,
                face_encoding BLOB,
                face_image_path TEXT,
                created_at TEXT NOT NULL,
                created_by TEXT DEFAULT 'admin'
            )
        """)

        # Table des logs d'accès
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS access_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                user_id INTEGER,
                user_name TEXT,
                employee_id TEXT,
                action TEXT NOT NULL,
                status TEXT NOT NULL,
                confidence REAL DEFAULT 0.0,
                watermark_data TEXT,
                watermark_verified INTEGER DEFAULT 0,
                image_path TEXT,
                notes TEXT
            )
        """)

        # Table admin
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS admin_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # Créer admin par défaut
        admin_password = hashlib.sha256("admin123".encode()).hexdigest()
        cursor.execute("""
            INSERT OR IGNORE INTO admin_users (username, password_hash, created_at)
            VALUES (?, ?, ?)
        """, ("admin", admin_password, datetime.now().isoformat()))

        conn.commit()
        conn.close()
        print("[DB] Base de données initialisée avec succès.")

    def verify_admin(self, username, password):
        """Vérifie les credentials admin."""
        conn = self.get_connection()
        cursor = conn.cursor()
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        cursor.execute(
            "SELECT id FROM admin_users WHERE username=? AND password_hash=?",
            (username, password_hash)
        )
        result = cursor.fetchone()
        conn.close()
        return result is not None

    def add_user(self, name, employee_id, role, authorized, face_encoding=None, face_image_path=None):
        """Ajoute un nouvel utilisateur."""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            import pickle
            encoding_blob = pickle.dumps(face_encoding) if face_encoding is not None else None
            cursor.execute("""
                INSERT INTO users (name, employee_id, role, authorized, face_encoding, face_image_path, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (name, employee_id, role, 1 if authorized else 0,
                  encoding_blob, face_image_path, datetime.now().isoformat()))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()

    def get_all_users(self):
        """Retourne tous les utilisateurs."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, employee_id, role, authorized, face_image_path, created_at
            FROM users ORDER BY name
        """)
        users = cursor.fetchall()
        conn.close()
        return users

    def get_user_by_id(self, user_id):
        """Retourne un utilisateur par son ID."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id=?", (user_id,))
        user = cursor.fetchone()
        conn.close()
        return user

    def get_face_encodings(self):
        """Retourne tous les encodages de visages pour la reconnaissance."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, employee_id, authorized, face_encoding, role
            FROM users WHERE face_encoding IS NOT NULL
        """)
        users = cursor.fetchall()
        conn.close()

        import pickle
        result = []
        for user in users:
            if user[4]:
                try:
                    encoding = pickle.loads(user[4])
                    result.append({
                        'id': user[0],
                        'name': user[1],
                        'employee_id': user[2],
                        'authorized': bool(user[3]),
                        'encoding': encoding,
                        'role': user[5] if len(user) > 5 else 'Employé'
                    })
                except Exception:
                    pass
        return result

    def update_user_authorization(self, user_id, authorized):
        """Met à jour le statut d'autorisation d'un utilisateur."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET authorized=? WHERE id=?",
            (1 if authorized else 0, user_id)
        )
        conn.commit()
        conn.close()

    def delete_user(self, user_id):
        """Supprime un utilisateur."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE id=?", (user_id,))
        conn.commit()
        conn.close()

    def add_log(self, user_name, employee_id, action, status,
                confidence=0.0, watermark_data=None, image_path=None,
                user_id=None, notes=None):
        """Ajoute une entrée dans les logs d'accès."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO access_logs
            (timestamp, user_id, user_name, employee_id, action, status,
             confidence, watermark_data, image_path, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(), user_id, user_name, employee_id,
            action, status, confidence, watermark_data, image_path, notes
        ))
        log_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return log_id

    def update_log_watermark(self, log_id, watermark_data, verified=False):
        """Met à jour les données de watermark d'un log."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE access_logs SET watermark_data=?, watermark_verified=? WHERE id=?",
            (watermark_data, 1 if verified else 0, log_id)
        )
        conn.commit()
        conn.close()

    def get_logs(self, limit=100, status_filter=None):
        """Retourne les logs d'accès."""
        conn = self.get_connection()
        cursor = conn.cursor()
        if status_filter:
            cursor.execute("""
                SELECT * FROM access_logs WHERE status=?
                ORDER BY timestamp DESC LIMIT ?
            """, (status_filter, limit))
        else:
            cursor.execute("""
                SELECT * FROM access_logs ORDER BY timestamp DESC LIMIT ?
            """, (limit,))
        logs = cursor.fetchall()
        conn.close()
        return logs

    def get_log_by_id(self, log_id):
        """Retourne un log par son ID."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM access_logs WHERE id=?", (log_id,))
        log = cursor.fetchone()
        conn.close()
        return log
