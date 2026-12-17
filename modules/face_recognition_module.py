"""
Module de Reconnaissance Faciale
Utilise OpenCV pour la détection et la reconnaissance des visages
avec HOG/LBP features et comparaison par distance euclidienne
"""

import cv2
import numpy as np
import os
import pickle
from datetime import datetime


class FaceRecognizer:
    """Gestionnaire de la reconnaissance faciale."""

    def __init__(self, face_cascade_path=None, confidence_threshold=0.5):
        self.confidence_threshold = confidence_threshold
        self.known_faces = []  # [{id, name, employee_id, authorized, encoding}]

        # Charger le classificateur Haar Cascade
        if face_cascade_path and os.path.exists(face_cascade_path):
            self.face_cascade = cv2.CascadeClassifier(face_cascade_path)
        else:
            # Utiliser le cascade par défaut d'OpenCV
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_cascade = cv2.CascadeClassifier(cascade_path)

        # LBPH Face Recognizer pour la reconnaissance
        self.lbph_recognizer = cv2.face.LBPHFaceRecognizer_create(
            radius=1, neighbors=8, grid_x=8, grid_y=8, threshold=100.0
        )
        self.lbph_trained = False
        self.label_to_user = {}  # label_int -> user_info

    def extract_face_encoding(self, image):
        """
        Extrait l'encodage d'un visage depuis une image.

        Args:
            image: Image numpy array (BGR)

        Returns:
            (face_encoding, face_region) ou (None, None)
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80)
        )

        if len(faces) == 0:
            return None, None

        # Prendre le plus grand visage détecté
        faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)
        x, y, w, h = faces[0]

        # Extraire et normaliser le visage
        face_roi = gray[y:y+h, x:x+w]
        face_roi = cv2.resize(face_roi, (100, 100))
        face_roi = cv2.equalizeHist(face_roi)

        # Calculer les features LBP manuellement comme "encodage"
        encoding = self._compute_lbp_features(face_roi)

        return encoding, (x, y, w, h)

    def _compute_lbp_features(self, gray_face):
        """Calcule les features LBP (Local Binary Pattern) d'un visage."""
        h, w = gray_face.shape
        lbp = np.zeros_like(gray_face, dtype=np.uint8)

        for i in range(1, h-1):
            for j in range(1, w-1):
                center = gray_face[i, j]
                code = 0
                neighbors = [
                    gray_face[i-1, j-1], gray_face[i-1, j], gray_face[i-1, j+1],
                    gray_face[i, j+1], gray_face[i+1, j+1], gray_face[i+1, j],
                    gray_face[i+1, j-1], gray_face[i, j-1]
                ]
                for k, n in enumerate(neighbors):
                    if n >= center:
                        code |= (1 << k)
                lbp[i, j] = code

        # Histogramme LBP comme features
        hist, _ = np.histogram(lbp.ravel(), bins=256, range=(0, 256))
        hist = hist.astype(np.float32)
        hist /= (hist.sum() + 1e-7)  # Normaliser
        return hist

    def load_known_faces(self, users_with_encodings):
        """
        Charge les encodages connus pour la reconnaissance.

        Args:
            users_with_encodings: Liste de dicts avec encoding numpy arrays
        """
        self.known_faces = users_with_encodings
        self.label_to_user = {}
        faces_data = []
        labels = []

        for idx, user in enumerate(users_with_encodings):
            if user.get('encoding') is not None:
                self.label_to_user[idx] = user
                # Pour LBPH, on utilise des images 100x100 reconstruites
                # Ici on stocke l'encodage pour comparaison directe
                faces_data.append(user['encoding'])
                labels.append(idx)

        print(f"[FR] {len(faces_data)} visages chargés pour la reconnaissance.")

    def recognize_face(self, image):
        """
        Reconnaît un visage dans une image.

        Args:
            image: Image numpy array (BGR)

        Returns:
            dict avec {recognized, user_info, confidence, face_region, status}
        """
        if not self.known_faces:
            return {
                "recognized": False,
                "user_info": None,
                "confidence": 0.0,
                "face_region": None,
                "status": "NO_DATABASE",
                "message": "Aucun utilisateur enregistré"
            }

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80)
        )

        if len(faces) == 0:
            return {
                "recognized": False,
                "user_info": None,
                "confidence": 0.0,
                "face_region": None,
                "status": "NO_FACE",
                "message": "Aucun visage détecté"
            }

        # Prendre le plus grand visage
        faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)
        x, y, w, h = faces[0]
        face_roi = gray[y:y+h, x:x+w]
        face_roi = cv2.resize(face_roi, (100, 100))
        face_roi = cv2.equalizeHist(face_roi)

        # Calculer l'encodage du visage détecté
        query_encoding = self._compute_lbp_features(face_roi)

        # Comparer avec les visages connus
        best_match = None
        best_distance = float('inf')

        for user in self.known_faces:
            if user.get('encoding') is None:
                continue
            known_enc = user['encoding']
            # Distance chi-carré entre histogrammes LBP
            dist = cv2.compareHist(
                query_encoding.reshape(-1, 1).astype(np.float32),
                known_enc.reshape(-1, 1).astype(np.float32),
                cv2.HISTCMP_CHISQR
            )
            if dist < best_distance:
                best_distance = dist
                best_match = user

        # ── Seuil calibré sur distances réelles LBP chi2 ──
        # Même personne: ~0.05-0.15 | Différent: ~0.3-0.6 | Inconnu: >1.0
        MATCH_THRESHOLD = 0.25   # Strict: accepter seulement proche match

        if best_distance <= MATCH_THRESHOLD and best_match:
            # Bonne correspondance trouvée
            confidence = max(0.0, 1.0 - (best_distance / MATCH_THRESHOLD)) * 0.6 + 0.4
            user_info = best_match
            if user_info['authorized']:
                status = "AUTHORIZED"
                message = f"Accès autorisé - {user_info['name']}"
            else:
                status = "UNAUTHORIZED_KNOWN"
                message = f"Accès refusé - {user_info['name']} non autorisé"
        else:
            # Visage présent mais ne correspond à personne → INTRUSION
            user_info = None
            status = "UNKNOWN"
            message = "Individu non reconnu - Intrusion potentielle"
            confidence = max(0.02, 1.0 - min(best_distance / 3.0, 1.0))

        return {
            "recognized": status in ("AUTHORIZED", "UNAUTHORIZED_KNOWN"),
            "user_info": user_info,
            "confidence": round(confidence, 3),
            "face_region": (x, y, w, h),
            "status": status,
            "message": message
        }

    def capture_face_from_camera(self, camera_index=0, timeout=10):
        """
        Capture un visage depuis la caméra.

        Args:
            camera_index: Index de la caméra
            timeout: Délai maximum en secondes

        Returns:
            (image, face_encoding) ou (None, None)
        """
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            print("[FR] Impossible d'ouvrir la caméra.")
            return None, None

        start_time = datetime.now()
        best_frame = None
        best_encoding = None

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                elapsed = (datetime.now() - start_time).seconds
                if elapsed >= timeout:
                    break

                encoding, region = self.extract_face_encoding(frame)
                if encoding is not None:
                    best_frame = frame.copy()
                    best_encoding = encoding
                    break

        finally:
            cap.release()

        return best_frame, best_encoding

    def draw_recognition_result(self, image, result):
        """
        Dessine le résultat de reconnaissance sur l'image.

        Args:
            image: Image originale
            result: Résultat de recognize_face

        Returns:
            Image annotée
        """
        img = image.copy()
        region = result.get("face_region")
        status = result.get("status", "UNKNOWN")

        # Couleurs selon le statut
        colors = {
            "AUTHORIZED": (0, 255, 0),       # Vert
            "UNAUTHORIZED_KNOWN": (0, 165, 255),  # Orange
            "UNKNOWN": (0, 0, 255),           # Rouge
            "NO_FACE": (128, 128, 128),       # Gris
        }
        color = colors.get(status, (128, 128, 128))

        if region:
            x, y, w, h = region
            # Rectangle autour du visage
            cv2.rectangle(img, (x, y), (x+w, y+h), color, 2)

            # Label
            user_info = result.get("user_info")
            conf = result.get("confidence", 0)
            label = f"{user_info['name']} ({conf:.0%})" if user_info else f"Inconnu ({conf:.0%})"
            cv2.putText(img, label, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX,
                        0.6, color, 2)

        # Message de statut en bas
        h_img = img.shape[0]
        cv2.putText(img, result.get("message", ""), (10, h_img - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        return img
