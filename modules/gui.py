"""
Interface Graphique Principale
Système de Contrôle d'Accès Biométrique avec Tatouage des Logs
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import cv2
import numpy as np
from PIL import Image, ImageTk
import threading
import os
import json
import base64
from datetime import datetime

from modules.face_recognition_module import FaceRecognizer
from modules.watermark import WatermarkEngine
from modules.alerts import AlertSystem


# ─────────────────────────────────────────────────────────────────────────────
# Palette de couleurs
# ─────────────────────────────────────────────────────────────────────────────
COLORS = {
    "bg_dark":      "#0d1117",
    "bg_panel":     "#161b22",
    "bg_card":      "#21262d",
    "accent_blue":  "#58a6ff",
    "accent_green": "#3fb950",
    "accent_red":   "#f85149",
    "accent_orange":"#d29922",
    "accent_purple":"#bc8cff",
    "text_primary": "#e6edf3",
    "text_secondary":"#8b949e",
    "border":       "#30363d",
    "success":      "#238636",
    "warning":      "#9e6a03",
    "danger":       "#8b1a1a",
}


class MainApplication:
    """Application principale du système de contrôle d'accès."""

    def __init__(self, root, db):
        self.root = root
        self.db = db
        self.recognizer = FaceRecognizer()
        self.watermark = WatermarkEngine()
        self.alert_system = AlertSystem()
        self.alert_system.register_callback(self._on_alert)

        self.camera_running = False
        self.camera_thread = None
        self.cap = None
        self.current_user = None  # Admin connecté

        self._setup_window()
        self._setup_styles()
        self._show_login()

    # ─────────────────────────────────────────────────────────────
    # Setup
    # ─────────────────────────────────────────────────────────────

    def _setup_window(self):
        """Configure la fenêtre principale."""
        self.root.title("Système de Contrôle d'Accès Biométrique")
        self.root.geometry("1280x800")
        self.root.configure(bg=COLORS["bg_dark"])
        self.root.resizable(True, True)
        self.root.minsize(1100, 700)

        # Icône (optionnelle)
        try:
            self.root.iconbitmap("assets/icon.ico")
        except Exception:
            pass

    def _setup_styles(self):
        """Configure les styles TTK."""
        style = ttk.Style()
        style.theme_use('clam')

        style.configure("Dark.TFrame", background=COLORS["bg_dark"])
        style.configure("Panel.TFrame", background=COLORS["bg_panel"])
        style.configure("Card.TFrame", background=COLORS["bg_card"])

        style.configure("Title.TLabel",
                        background=COLORS["bg_dark"],
                        foreground=COLORS["accent_blue"],
                        font=("Courier New", 14, "bold"))

        style.configure("Header.TLabel",
                        background=COLORS["bg_panel"],
                        foreground=COLORS["text_primary"],
                        font=("Segoe UI", 11, "bold"))

        style.configure("Body.TLabel",
                        background=COLORS["bg_panel"],
                        foreground=COLORS["text_secondary"],
                        font=("Segoe UI", 9))

        style.configure("Card.TLabel",
                        background=COLORS["bg_card"],
                        foreground=COLORS["text_primary"],
                        font=("Segoe UI", 10))

        # Treeview
        style.configure("Treeview",
                        background=COLORS["bg_card"],
                        foreground=COLORS["text_primary"],
                        fieldbackground=COLORS["bg_card"],
                        rowheight=28,
                        font=("Segoe UI", 9))
        style.configure("Treeview.Heading",
                        background=COLORS["bg_panel"],
                        foreground=COLORS["accent_blue"],
                        font=("Segoe UI", 9, "bold"))
        style.map("Treeview",
                  background=[("selected", COLORS["accent_blue"])],
                  foreground=[("selected", COLORS["bg_dark"])])

        # Notebook
        style.configure("TNotebook",
                        background=COLORS["bg_dark"],
                        borderwidth=0)
        style.configure("TNotebook.Tab",
                        background=COLORS["bg_panel"],
                        foreground=COLORS["text_secondary"],
                        padding=[15, 8],
                        font=("Segoe UI", 9))
        style.map("TNotebook.Tab",
                  background=[("selected", COLORS["bg_card"])],
                  foreground=[("selected", COLORS["accent_blue"])])

        # Scrollbar
        style.configure("Vertical.TScrollbar",
                        background=COLORS["bg_panel"],
                        troughcolor=COLORS["bg_dark"],
                        arrowcolor=COLORS["text_secondary"])

    # ─────────────────────────────────────────────────────────────
    # Login
    # ─────────────────────────────────────────────────────────────

    def _show_login(self):
        """Affiche l'écran de connexion admin."""
        self.login_frame = tk.Frame(self.root, bg=COLORS["bg_dark"])
        self.login_frame.pack(fill="both", expand=True)

        # Centrer le contenu
        center = tk.Frame(self.login_frame, bg=COLORS["bg_dark"])
        center.place(relx=0.5, rely=0.5, anchor="center")

        # Logo / Titre
        tk.Label(center,
                 text="🔐 CONTRÔLE D'ACCÈS BIOMÉTRIQUE",
                 bg=COLORS["bg_dark"], fg=COLORS["accent_blue"],
                 font=("Courier New", 20, "bold")).pack(pady=(0, 5))

        tk.Label(center,
                 text="Système de Surveillance avec Tatouage Numérique",
                 bg=COLORS["bg_dark"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 10)).pack(pady=(0, 40))

        # Card de connexion
        card = tk.Frame(center, bg=COLORS["bg_panel"],
                        highlightbackground=COLORS["border"],
                        highlightthickness=1)
        card.pack(padx=20, pady=10, ipadx=40, ipady=30)

        tk.Label(card, text="Authentification Administrateur",
                 bg=COLORS["bg_panel"], fg=COLORS["text_primary"],
                 font=("Segoe UI", 12, "bold")).pack(pady=(20, 20))

        # Champs
        for label_text, attr in [("Identifiant", "login_user"), ("Mot de passe", "login_pass")]:
            row = tk.Frame(card, bg=COLORS["bg_panel"])
            row.pack(pady=8, padx=30)

            tk.Label(row, text=label_text, bg=COLORS["bg_panel"],
                     fg=COLORS["text_secondary"],
                     font=("Segoe UI", 9), width=12, anchor="w").pack(side="left")

            entry = tk.Entry(row,
                             bg=COLORS["bg_card"],
                             fg=COLORS["text_primary"],
                             insertbackground=COLORS["text_primary"],
                             relief="flat",
                             font=("Segoe UI", 10),
                             width=20,
                             bd=0,
                             highlightthickness=1,
                             highlightbackground=COLORS["border"],
                             highlightcolor=COLORS["accent_blue"])
            if attr == "login_pass":
                entry.configure(show="•")
                entry.bind("<Return>", lambda e: self._do_login())
            entry.pack(side="left", padx=(5, 0), ipady=5, ipadx=5)
            setattr(self, attr, entry)

        # Hint
        tk.Label(card, text="Par défaut: admin / admin123",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 8, "italic")).pack(pady=(5, 15))

        # Bouton
        self._make_button(card, "CONNEXION", self._do_login,
                          COLORS["accent_blue"], COLORS["bg_dark"]).pack(pady=(5, 20), ipadx=20, ipady=5)

        # Status
        self.login_status = tk.Label(card, text="",
                                      bg=COLORS["bg_panel"], fg=COLORS["accent_red"],
                                      font=("Segoe UI", 9))
        self.login_status.pack(pady=(0, 10))

        # Pré-remplir
        self.login_user.insert(0, "admin")

    def _do_login(self):
        """Traite la connexion."""
        username = self.login_user.get().strip()
        password = self.login_pass.get()

        if self.db.verify_admin(username, password):
            self.current_user = username
            self.login_frame.destroy()
            self._build_main_ui()
        else:
            self.login_status.configure(text="⚠ Identifiants incorrects")

    # ─────────────────────────────────────────────────────────────
    # Interface principale
    # ─────────────────────────────────────────────────────────────

    def _build_main_ui(self):
        """Construit l'interface principale."""
        # Topbar
        self._build_topbar()

        # Contenu principal avec sidebar
        main = tk.Frame(self.root, bg=COLORS["bg_dark"])
        main.pack(fill="both", expand=True)

        # Sidebar
        self._build_sidebar(main)

        # Zone de contenu
        self.content_frame = tk.Frame(main, bg=COLORS["bg_dark"])
        self.content_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        # Afficher la vue par défaut
        self._show_access_control()

        # Charger les encodages
        self._reload_face_database()

    def _build_topbar(self):
        """Construit la barre supérieure."""
        topbar = tk.Frame(self.root, bg=COLORS["bg_panel"], height=55)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        # Logo
        tk.Label(topbar,
                 text="  🔐 BiometricACS",
                 bg=COLORS["bg_panel"], fg=COLORS["accent_blue"],
                 font=("Courier New", 14, "bold")).pack(side="left", padx=20)

        tk.Label(topbar,
                 text="Système de Contrôle d'Accès Biométrique avec Tatouage Numérique",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 9)).pack(side="left", padx=5)

        # Infos droite
        self.clock_label = tk.Label(topbar, text="",
                                     bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                                     font=("Segoe UI", 9))
        self.clock_label.pack(side="right", padx=20)

        tk.Label(topbar, text=f"👤 {self.current_user}",
                 bg=COLORS["bg_panel"], fg=COLORS["accent_green"],
                 font=("Segoe UI", 9)).pack(side="right", padx=10)

        self._update_clock()

    def _update_clock(self):
        """Met à jour l'horloge."""
        now = datetime.now().strftime("%d/%m/%Y  %H:%M:%S")
        self.clock_label.configure(text=f"🕐 {now}")
        self.root.after(1000, self._update_clock)

    def _build_sidebar(self, parent):
        """Construit la barre latérale."""
        sidebar = tk.Frame(parent, bg=COLORS["bg_panel"], width=200)
        sidebar.pack(side="left", fill="y", padx=(10, 0), pady=10)
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="NAVIGATION",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 8, "bold")).pack(pady=(15, 5), padx=10, anchor="w")

        nav_items = [
            ("🎥  Contrôle d'Accès", self._show_access_control),
            ("👥  Utilisateurs", self._show_users),
            ("📋  Historique des Logs", self._show_logs),
            ("🔍  Vérif. Tatouage", self._show_watermark_verify),
            ("⚙️   Configuration", self._show_settings),
        ]

        self.nav_buttons = []
        for text, cmd in nav_items:
            btn = tk.Button(sidebar, text=text,
                            bg=COLORS["bg_panel"], fg=COLORS["text_primary"],
                            font=("Segoe UI", 9), relief="flat",
                            anchor="w", padx=15, pady=8,
                            activebackground=COLORS["bg_card"],
                            activeforeground=COLORS["accent_blue"],
                            cursor="hand2",
                            command=lambda c=cmd, b=None: self._nav_click(c, b))
            btn.pack(fill="x", padx=5, pady=1)
            self.nav_buttons.append(btn)

        # Séparateur
        tk.Frame(sidebar, bg=COLORS["border"], height=1).pack(
            fill="x", padx=10, pady=15)

        # Stats rapides
        tk.Label(sidebar, text="STATS RAPIDES",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 8, "bold")).pack(padx=10, anchor="w")

        self.stats_frame = tk.Frame(sidebar, bg=COLORS["bg_panel"])
        self.stats_frame.pack(fill="x", padx=10, pady=5)
        self._update_sidebar_stats()

    def _nav_click(self, cmd, btn):
        cmd()

    def _update_sidebar_stats(self):
        """Met à jour les stats de la sidebar."""
        for w in self.stats_frame.winfo_children():
            w.destroy()

        users = self.db.get_all_users()
        logs = self.db.get_logs(limit=50)

        authorized = sum(1 for u in users if u[4] == 1)
        alerts_today = sum(1 for l in logs
                           if l[6] in ("UNAUTHORIZED_KNOWN", "UNKNOWN")
                           and l[1][:10] == datetime.now().strftime("%Y-%m-%d"))

        for label, value, color in [
            ("Utilisateurs", len(users), COLORS["accent_blue"]),
            ("Autorisés", authorized, COLORS["accent_green"]),
            ("Alertes (auj.)", alerts_today, COLORS["accent_red"]),
        ]:
            row = tk.Frame(self.stats_frame, bg=COLORS["bg_panel"])
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, bg=COLORS["bg_panel"],
                     fg=COLORS["text_secondary"], font=("Segoe UI", 8)).pack(side="left")
            tk.Label(row, text=str(value), bg=COLORS["bg_panel"],
                     fg=color, font=("Segoe UI", 9, "bold")).pack(side="right")

    def _clear_content(self):
        """Vide la zone de contenu."""
        for w in self.content_frame.winfo_children():
            w.destroy()

    def _make_button(self, parent, text, command, bg, fg, width=None):
        """Crée un bouton stylisé."""
        btn = tk.Button(parent, text=text, command=command,
                        bg=bg, fg=fg,
                        font=("Segoe UI", 9, "bold"),
                        relief="flat", cursor="hand2",
                        activebackground=fg, activeforeground=bg,
                        padx=12, pady=6)
        if width:
            btn.configure(width=width)
        return btn

    # ─────────────────────────────────────────────────────────────
    # Vue 1: Contrôle d'Accès (Caméra)
    # ─────────────────────────────────────────────────────────────

    def _show_access_control(self):
        """Affiche la vue de contrôle d'accès avec caméra."""
        self._clear_content()
        self._stop_camera()

        frame = tk.Frame(self.content_frame, bg=COLORS["bg_dark"])
        frame.pack(fill="both", expand=True)

        # Titre
        tk.Label(frame, text="🎥 CONTRÔLE D'ACCÈS EN TEMPS RÉEL",
                 bg=COLORS["bg_dark"], fg=COLORS["accent_blue"],
                 font=("Courier New", 13, "bold")).pack(anchor="w", pady=(0, 10))

        # Ligne principale
        row = tk.Frame(frame, bg=COLORS["bg_dark"])
        row.pack(fill="both", expand=True)

        # --- Panneau caméra ---
        cam_panel = tk.Frame(row, bg=COLORS["bg_panel"],
                              highlightbackground=COLORS["border"], highlightthickness=1)
        cam_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # Canvas caméra
        self.cam_canvas = tk.Canvas(cam_panel, bg="#000000",
                                     width=640, height=480)
        self.cam_canvas.pack(padx=10, pady=10)

        # Message initial
        self.cam_canvas.create_text(320, 240,
                                     text="Caméra désactivée\nCliquez sur 'Démarrer' pour commencer",
                                     fill=COLORS["text_secondary"],
                                     font=("Segoe UI", 12),
                                     justify="center")

        # Boutons caméra
        btn_row = tk.Frame(cam_panel, bg=COLORS["bg_panel"])
        btn_row.pack(pady=(0, 10))

        self.start_cam_btn = self._make_button(
            btn_row, "▶  Démarrer Caméra",
            self._start_camera, COLORS["accent_green"], "white")
        self.start_cam_btn.pack(side="left", padx=5)

        self.stop_cam_btn = self._make_button(
            btn_row, "⏹  Arrêter",
            self._stop_camera, COLORS["accent_red"], "white")
        self.stop_cam_btn.pack(side="left", padx=5)
        self.stop_cam_btn.configure(state="disabled")

        self._make_button(
            btn_row, "📸  Capture Manuelle",
            self._manual_capture, COLORS["bg_card"], COLORS["text_primary"]
        ).pack(side="left", padx=5)

        # --- Panneau résultat ---
        result_panel = tk.Frame(row, bg=COLORS["bg_panel"], width=320,
                                 highlightbackground=COLORS["border"], highlightthickness=1)
        result_panel.pack(side="right", fill="y")
        result_panel.pack_propagate(False)

        tk.Label(result_panel, text="RÉSULTAT D'ACCÈS",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=15, pady=(15, 5))

        # Indicateur de statut
        self.status_indicator = tk.Label(result_panel,
                                          text="⬤  EN ATTENTE",
                                          bg=COLORS["bg_panel"],
                                          fg=COLORS["text_secondary"],
                                          font=("Courier New", 14, "bold"))
        self.status_indicator.pack(pady=10)

        # Informations utilisateur
        self.user_info_frame = tk.Frame(result_panel, bg=COLORS["bg_card"],
                                         highlightbackground=COLORS["border"],
                                         highlightthickness=1)
        self.user_info_frame.pack(fill="x", padx=10, pady=5)

        info_fields = [
            ("Nom", "info_name"),
            ("ID Employé", "info_empid"),
            ("Rôle", "info_role"),
            ("Confiance", "info_conf"),
            ("Statut", "info_status_text"),
            ("Heure", "info_time"),
        ]

        for label_text, attr in info_fields:
            row_f = tk.Frame(self.user_info_frame, bg=COLORS["bg_card"])
            row_f.pack(fill="x", padx=10, pady=3)
            tk.Label(row_f, text=f"{label_text}:",
                     bg=COLORS["bg_card"], fg=COLORS["text_secondary"],
                     font=("Segoe UI", 8), width=10, anchor="w").pack(side="left")
            lbl = tk.Label(row_f, text="—",
                           bg=COLORS["bg_card"], fg=COLORS["text_primary"],
                           font=("Segoe UI", 9, "bold"), anchor="w")
            lbl.pack(side="left")
            setattr(self, attr, lbl)

        # Tatouage
        tk.Frame(result_panel, bg=COLORS["border"], height=1).pack(
            fill="x", padx=10, pady=10)

        tk.Label(result_panel, text="TATOUAGE DU LOG",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=15)

        self.wm_status_label = tk.Label(result_panel,
                                         text="En attente...",
                                         bg=COLORS["bg_panel"],
                                         fg=COLORS["text_secondary"],
                                         font=("Segoe UI", 8),
                                         wraplength=280, justify="left")
        self.wm_status_label.pack(anchor="w", padx=15, pady=5)

        # Alertes récentes
        tk.Frame(result_panel, bg=COLORS["border"], height=1).pack(
            fill="x", padx=10, pady=10)

        tk.Label(result_panel, text="DERNIÈRES ALERTES",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=15)

        self.alerts_listbox = tk.Listbox(result_panel,
                                          bg=COLORS["bg_card"],
                                          fg=COLORS["text_primary"],
                                          selectbackground=COLORS["accent_blue"],
                                          font=("Segoe UI", 8),
                                          height=6,
                                          relief="flat",
                                          bd=0)
        self.alerts_listbox.pack(fill="x", padx=10, pady=5)

    def _start_camera(self):
        """Démarre la caméra."""
        if self.camera_running:
            return

        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            messagebox.showerror("Erreur", "Impossible d'ouvrir la caméra.\nVérifiez que votre webcam est connectée.")
            return

        self.camera_running = True
        self.start_cam_btn.configure(state="disabled")
        self.stop_cam_btn.configure(state="normal")

        self.camera_thread = threading.Thread(target=self._camera_loop, daemon=True)
        self.camera_thread.start()

    def _stop_camera(self):
        """Arrête la caméra."""
        self.camera_running = False
        if self.cap:
            self.cap.release()
            self.cap = None

        try:
            if hasattr(self, 'start_cam_btn'):
                self.start_cam_btn.configure(state="normal")
                self.stop_cam_btn.configure(state="disabled")
        except Exception:
            pass

    def _camera_loop(self):
        """Boucle principale de la caméra (thread séparé)."""
        last_recognition = 0
        recognition_interval = 2.0  # Reconnaître toutes les 2 secondes

        while self.camera_running and self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                break

            import time
            current_time = time.time()

            # Reconnaissance périodique
            if current_time - last_recognition >= recognition_interval:
                t_start = time.time()
                result = self.recognizer.recognize_face(frame)
                t_elapsed = time.time() - t_start
                if result["status"] != "NO_FACE":
                    self.root.after(0, lambda r=result, f=frame.copy(), t=t_elapsed:
                                    self._process_recognition_result(r, f, t))
                    last_recognition = current_time

            # Dessiner le résultat sur le frame
            # Afficher dans le canvas
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(frame_rgb)
            pil_img = pil_img.resize((640, 480), Image.LANCZOS)
            photo = ImageTk.PhotoImage(pil_img)

            try:
                self.cam_canvas.create_image(0, 0, anchor="nw", image=photo)
                self.cam_canvas.image = photo
            except Exception:
                break

        self.camera_running = False

    def _process_recognition_result(self, result, frame, recognition_time=None):
        """Traite et enregistre un résultat de reconnaissance."""
        status = result["status"]
        user_info = result.get("user_info")
        confidence = result.get("confidence", 0)

        # Mettre à jour l'UI
        colors = {
            "AUTHORIZED": COLORS["accent_green"],
            "UNAUTHORIZED_KNOWN": COLORS["accent_orange"],
            "UNKNOWN": COLORS["accent_red"],
        }
        icons = {
            "AUTHORIZED": "✅",
            "UNAUTHORIZED_KNOWN": "⚠️",
            "UNKNOWN": "🚨",
        }
        color = colors.get(status, COLORS["text_secondary"])
        icon = icons.get(status, "❓")

        # Indicateur
        status_texts = {
            "AUTHORIZED": "⬤  ACCÈS AUTORISÉ",
            "UNAUTHORIZED_KNOWN": "⬤  ACCÈS REFUSÉ",
            "UNKNOWN": "⬤  INTRUSION!",
        }
        self.status_indicator.configure(
            text=status_texts.get(status, "⬤  EN ATTENTE"),
            fg=color
        )

        # Infos utilisateur
        if user_info:
            self.info_name.configure(text=user_info.get("name", "—"), fg=color)
            self.info_empid.configure(text=user_info.get("employee_id", "—"))
            self.info_role.configure(text=user_info.get("role", "Employé"))
            self.info_conf.configure(text=f"{confidence:.1%}")
            self.info_status_text.configure(text=status, fg=color)
        else:
            self.info_name.configure(text="Inconnu", fg=COLORS["accent_red"])
            self.info_empid.configure(text="—")
            self.info_role.configure(text="—")
            self.info_conf.configure(text=f"{confidence:.1%}")
            self.info_status_text.configure(text="NON RECONNU", fg=COLORS["accent_red"])

        time_str = datetime.now().strftime("%H:%M:%S")
        if recognition_time is not None:
            time_str += f"  ({recognition_time*1000:.0f}ms)"
        self.info_time.configure(text=time_str)

        # Enregistrer le log avec tatouage
        self._log_access_event(result, frame)

        # Déclencher alerte si nécessaire
        if status in ("UNAUTHORIZED_KNOWN", "UNKNOWN"):
            alert_msgs = {
                "UNAUTHORIZED_KNOWN": f"Accès refusé à {user_info['name'] if user_info else 'inconnu'}",
                "UNKNOWN": "Individu non reconnu détecté - Intrusion potentielle"
            }
            self.alert_system.trigger_alert(
                alert_type=status,
                message=alert_msgs.get(status, "Alerte sécurité"),
                details={"confidence": confidence, "user": user_info.get("name", "?") if user_info else "Inconnu"}
            )
            # Alerte visuelle popup
            popup_msg = {
                "UNAUTHORIZED_KNOWN": f"⚠️ ACCÈS REFUSÉ\n\nUtilisateur: {user_info['name'] if user_info else 'Inconnu'}\nCet utilisateur n'est pas autorisé à accéder.",
                "UNKNOWN": f"🚨 INTRUSION DÉTECTÉE!\n\nIndividu non reconnu détecté.\nConfiance: {confidence:.1%}\nAction requise immédiatement!"
            }
            self.root.after(100, lambda m=popup_msg.get(status, "Alerte sécurité"): messagebox.showwarning("⚠ ALERTE SÉCURITÉ", m))

    def _log_access_event(self, result, frame):
        """Enregistre l'événement d'accès dans les logs avec tatouage."""
        status = result["status"]
        user_info = result.get("user_info")
        confidence = result.get("confidence", 0)

        user_name = user_info["name"] if user_info else "Inconnu"
        employee_id = user_info["employee_id"] if user_info else "N/A"
        user_id = user_info["id"] if user_info else None

        # Sauvegarder la capture
        image_path = None
        if status in ("UNAUTHORIZED_KNOWN", "UNKNOWN"):
            os.makedirs("logs_watermarked", exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_path = f"logs_watermarked/capture_{ts}_{status}.jpg"

            # Tatouage LSB sur l'image
            try:
                wm_message = f"LOG|{ts}|{user_name}|{status}|{confidence:.3f}|BiometricACS"
                wm_img = self.watermark.embed_lsb_in_image(frame, wm_message)
                cv2.imwrite(image_path, wm_img)
            except Exception as e:
                cv2.imwrite(image_path, frame)

        # Créer le log
        log_id = self.db.add_log(
            user_name=user_name,
            employee_id=employee_id,
            action="FACE_RECOGNITION",
            status=status,
            confidence=confidence,
            image_path=image_path,
            user_id=user_id
        )

        # Générer et appliquer le tatouage au log
        log_data = {
            "id": log_id,
            "timestamp": datetime.now().isoformat(),
            "user_name": user_name,
            "employee_id": employee_id,
            "action": "FACE_RECOGNITION",
            "status": status,
            "confidence": confidence
        }

        wm_result = self.watermark.embed_watermark_in_log(log_data)
        self.db.update_log_watermark(log_id, wm_result["watermark_data"])

        # Mettre à jour UI
        self.wm_status_label.configure(
            text=f"✓ Log #{log_id} tatoué\nHash: {wm_result['content_hash'][:32]}...",
            fg=COLORS["accent_green"]
        )

    def _manual_capture(self):
        """Capture manuelle depuis la caméra."""
        if not self.camera_running or not self.cap:
            messagebox.showwarning("Attention", "La caméra n'est pas active.")
            return

        ret, frame = self.cap.read()
        if ret:
            result = self.recognizer.recognize_face(frame)
            self._process_recognition_result(result, frame)
            messagebox.showinfo("Capture", f"Capture effectuée\nRésultat: {result['message']}")

    # ─────────────────────────────────────────────────────────────
    # Vue 2: Gestion des Utilisateurs
    # ─────────────────────────────────────────────────────────────

    def _show_users(self):
        """Affiche la gestion des utilisateurs."""
        self._clear_content()
        self._stop_camera()

        frame = tk.Frame(self.content_frame, bg=COLORS["bg_dark"])
        frame.pack(fill="both", expand=True)

        # Header
        header = tk.Frame(frame, bg=COLORS["bg_dark"])
        header.pack(fill="x", pady=(0, 10))

        tk.Label(header, text="👥 GESTION DES UTILISATEURS",
                 bg=COLORS["bg_dark"], fg=COLORS["accent_blue"],
                 font=("Courier New", 13, "bold")).pack(side="left")

        self._make_button(header, "+ Ajouter Utilisateur",
                          self._add_user_dialog,
                          COLORS["accent_green"], "white").pack(side="right", padx=5)

        self._make_button(header, "🔄 Rafraîchir",
                          self._refresh_users,
                          COLORS["bg_card"], COLORS["text_primary"]).pack(side="right", padx=5)

        # Table
        table_frame = tk.Frame(frame, bg=COLORS["bg_panel"],
                                highlightbackground=COLORS["border"], highlightthickness=1)
        table_frame.pack(fill="both", expand=True)

        cols = ("ID", "Nom", "ID Employé", "Rôle", "Statut", "Visage", "Créé le")
        self.users_tree = ttk.Treeview(table_frame, columns=cols, show="headings",
                                        selectmode="browse", style="Treeview")

        widths = [50, 160, 120, 100, 100, 80, 160]
        for col, w in zip(cols, widths):
            self.users_tree.heading(col, text=col)
            self.users_tree.column(col, width=w, anchor="center")

        # Scrollbar
        vsb = ttk.Scrollbar(table_frame, orient="vertical",
                             command=self.users_tree.yview)
        self.users_tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.users_tree.pack(fill="both", expand=True, padx=5, pady=5)

        # Tags couleurs
        self.users_tree.tag_configure("authorized", foreground=COLORS["accent_green"])
        self.users_tree.tag_configure("unauthorized", foreground=COLORS["accent_red"])

        # Boutons d'action
        actions = tk.Frame(frame, bg=COLORS["bg_dark"])
        actions.pack(fill="x", pady=10)

        self._make_button(actions, "✏️  Modifier Autorisation",
                          self._toggle_authorization,
                          COLORS["accent_orange"], "white").pack(side="left", padx=5)

        self._make_button(actions, "📷  Enregistrer Visage",
                          self._register_face,
                          COLORS["accent_blue"], "white").pack(side="left", padx=5)

        self._make_button(actions, "🗑️  Supprimer",
                          self._delete_user,
                          COLORS["accent_red"], "white").pack(side="left", padx=5)

        self._load_users_table()

    def _load_users_table(self):
        """Charge les données dans la table des utilisateurs."""
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)

        users = self.db.get_all_users()
        for user in users:
            uid, name, emp_id, role, authorized, face_path, created = user
            status = "✅ Autorisé" if authorized else "❌ Refusé"
            has_face = "✓" if face_path else "✗"
            tag = "authorized" if authorized else "unauthorized"
            created_str = created[:10] if created else "—"
            self.users_tree.insert("", "end",
                                    values=(uid, name, emp_id, role, status, has_face, created_str),
                                    tags=(tag,))

    def _refresh_users(self):
        self._load_users_table()
        self._reload_face_database()

    def _add_user_dialog(self):
        """Dialogue d'ajout d'utilisateur."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Ajouter un Utilisateur")
        dialog.geometry("450x380")
        dialog.configure(bg=COLORS["bg_panel"])
        dialog.resizable(False, False)
        dialog.grab_set()

        tk.Label(dialog, text="NOUVEL UTILISATEUR",
                 bg=COLORS["bg_panel"], fg=COLORS["accent_blue"],
                 font=("Courier New", 12, "bold")).pack(pady=15)

        fields = {}
        form_data = [
            ("Nom complet *", "name", False),
            ("ID Employé *", "employee_id", False),
            ("Rôle", "role", False),
        ]

        for label, key, is_pass in form_data:
            row = tk.Frame(dialog, bg=COLORS["bg_panel"])
            row.pack(pady=8, padx=30, fill="x")
            tk.Label(row, text=label, bg=COLORS["bg_panel"],
                     fg=COLORS["text_secondary"],
                     font=("Segoe UI", 9), width=15, anchor="w").pack(side="left")
            entry = tk.Entry(row, bg=COLORS["bg_card"],
                             fg=COLORS["text_primary"],
                             insertbackground=COLORS["text_primary"],
                             relief="flat", font=("Segoe UI", 10), width=20,
                             highlightthickness=1,
                             highlightbackground=COLORS["border"],
                             highlightcolor=COLORS["accent_blue"])
            if is_pass:
                entry.configure(show="•")
            entry.pack(side="left", ipady=5, ipadx=5)
            fields[key] = entry

        fields["role"].insert(0, "Employé")

        # Autorisation
        auth_var = tk.BooleanVar(value=True)
        auth_row = tk.Frame(dialog, bg=COLORS["bg_panel"])
        auth_row.pack(pady=8, padx=30, fill="x")
        tk.Label(auth_row, text="Autorisé", bg=COLORS["bg_panel"],
                 fg=COLORS["text_secondary"],
                 font=("Segoe UI", 9), width=15, anchor="w").pack(side="left")
        tk.Checkbutton(auth_row, variable=auth_var,
                       bg=COLORS["bg_panel"], fg=COLORS["text_primary"],
                       activebackground=COLORS["bg_panel"],
                       selectcolor=COLORS["bg_card"],
                       font=("Segoe UI", 9)).pack(side="left")

        status_lbl = tk.Label(dialog, text="",
                               bg=COLORS["bg_panel"], fg=COLORS["accent_red"],
                               font=("Segoe UI", 9))
        status_lbl.pack(pady=5)

        def save():
            name = fields["name"].get().strip()
            emp_id = fields["employee_id"].get().strip()
            role = fields["role"].get().strip() or "Employé"

            if not name or not emp_id:
                status_lbl.configure(text="⚠ Nom et ID employé obligatoires")
                return

            uid = self.db.add_user(name, emp_id, role, auth_var.get())
            if uid:
                self._load_users_table()
                self._reload_face_database()
                messagebox.showinfo("Succès", f"Utilisateur '{name}' ajouté avec ID #{uid}")
                dialog.destroy()
            else:
                status_lbl.configure(text="⚠ ID Employé déjà existant")

        btn_row = tk.Frame(dialog, bg=COLORS["bg_panel"])
        btn_row.pack(pady=15)
        self._make_button(btn_row, "Enregistrer", save,
                          COLORS["accent_green"], "white").pack(side="left", padx=10)
        self._make_button(btn_row, "Annuler", dialog.destroy,
                          COLORS["bg_card"], COLORS["text_primary"]).pack(side="left", padx=10)

    def _toggle_authorization(self):
        """Bascule l'autorisation d'un utilisateur."""
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Sélectionnez un utilisateur.")
            return

        item = self.users_tree.item(selected[0])
        user_id = item["values"][0]
        current_auth = "✅" in str(item["values"][4])

        new_auth = not current_auth
        self.db.update_user_authorization(user_id, new_auth)
        self._load_users_table()
        self._reload_face_database()

        status_msg = "autorisé" if new_auth else "non autorisé"
        messagebox.showinfo("Mis à jour", f"Utilisateur maintenant {status_msg}.")

    def _register_face(self):
        """Enregistre le visage d'un utilisateur depuis la caméra."""
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Sélectionnez un utilisateur.")
            return

        item = self.users_tree.item(selected[0])
        user_id = item["values"][0]
        user_name = item["values"][1]

        if not messagebox.askyesno("Enregistrer Visage",
                                    f"Enregistrer le visage de {user_name}?\n"
                                    "Assurez-vous d'être face à la caméra."):
            return

        # Capture depuis caméra
        cap_dialog = tk.Toplevel(self.root)
        cap_dialog.title(f"Capture - {user_name}")
        cap_dialog.geometry("680x560")
        cap_dialog.configure(bg=COLORS["bg_panel"])
        cap_dialog.grab_set()

        tk.Label(cap_dialog,
                 text=f"Positionnez votre visage face à la caméra\nEnregistrement pour: {user_name}",
                 bg=COLORS["bg_panel"], fg=COLORS["text_primary"],
                 font=("Segoe UI", 10), justify="center").pack(pady=10)

        canvas = tk.Canvas(cap_dialog, bg="black", width=640, height=480)
        canvas.pack()

        status_lbl = tk.Label(cap_dialog, text="Démarrage...",
                               bg=COLORS["bg_panel"], fg=COLORS["accent_blue"],
                               font=("Segoe UI", 9))
        status_lbl.pack(pady=5)

        cap_local = [None]
        running = [True]
        captured_data = [None]

        def cam_thread():
            cap_local[0] = cv2.VideoCapture(0)
            if not cap_local[0].isOpened():
                status_lbl.configure(text="Erreur caméra!")
                return

            while running[0]:
                ret, frame = cap_local[0].read()
                if not ret:
                    break

                # Détecter visage
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self.recognizer.face_cascade.detectMultiScale(
                    gray, 1.1, 5, minSize=(80, 80))

                display = frame.copy()
                if len(faces) > 0:
                    x, y, w, h = sorted(faces, key=lambda f: f[2]*f[3], reverse=True)[0]
                    cv2.rectangle(display, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    status_lbl.configure(text="✅ Visage détecté - Cliquez 'Capturer'",
                                          fg=COLORS["accent_green"])
                    captured_data[0] = (frame.copy(), (x, y, w, h))
                else:
                    status_lbl.configure(text="⚠ Aucun visage détecté",
                                          fg=COLORS["accent_orange"])
                    captured_data[0] = None

                frame_rgb = cv2.cvtColor(display, cv2.COLOR_BGR2RGB)
                pil = Image.fromarray(frame_rgb).resize((640, 480))
                photo = ImageTk.PhotoImage(pil)
                try:
                    canvas.create_image(0, 0, anchor="nw", image=photo)
                    canvas.image = photo
                except Exception:
                    break

        def do_capture():
            if captured_data[0] is None:
                messagebox.showwarning("Attention", "Aucun visage détecté.")
                return

            frame, _ = captured_data[0]
            encoding, region = self.recognizer.extract_face_encoding(frame)

            if encoding is None:
                messagebox.showerror("Erreur", "Impossible d'extraire l'encodage.")
                return

            # Sauvegarder l'image
            os.makedirs("assets/faces", exist_ok=True)
            face_path = f"assets/faces/user_{user_id}.jpg"
            cv2.imwrite(face_path, frame)

            # Mettre à jour en DB
            import pickle
            conn = self.recognizer.__class__
            db_conn = self.db.get_connection()
            cursor = db_conn.cursor()
            cursor.execute(
                "UPDATE users SET face_encoding=?, face_image_path=? WHERE id=?",
                (pickle.dumps(encoding), face_path, user_id)
            )
            db_conn.commit()
            db_conn.close()

            running[0] = False
            if cap_local[0]:
                cap_local[0].release()

            self._load_users_table()
            self._reload_face_database()
            cap_dialog.destroy()
            messagebox.showinfo("Succès", f"Visage de {user_name} enregistré avec succès!")

        def on_close():
            running[0] = False
            if cap_local[0]:
                cap_local[0].release()
            cap_dialog.destroy()

        btn_row = tk.Frame(cap_dialog, bg=COLORS["bg_panel"])
        btn_row.pack(pady=5)
        self._make_button(btn_row, "📸 Capturer", do_capture,
                          COLORS["accent_green"], "white").pack(side="left", padx=10)
        self._make_button(btn_row, "Annuler", on_close,
                          COLORS["bg_card"], COLORS["text_primary"]).pack(side="left", padx=10)

        cap_dialog.protocol("WM_DELETE_WINDOW", on_close)
        threading.Thread(target=cam_thread, daemon=True).start()

    def _delete_user(self):
        """Supprime un utilisateur."""
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Sélectionnez un utilisateur.")
            return

        item = self.users_tree.item(selected[0])
        user_id = item["values"][0]
        user_name = item["values"][1]

        if messagebox.askyesno("Confirmer", f"Supprimer l'utilisateur '{user_name}'?"):
            self.db.delete_user(user_id)
            self._load_users_table()
            self._reload_face_database()

    # ─────────────────────────────────────────────────────────────
    # Vue 3: Historique des Logs
    # ─────────────────────────────────────────────────────────────

    def _show_logs(self):
        """Affiche l'historique des logs."""
        self._clear_content()
        self._stop_camera()

        frame = tk.Frame(self.content_frame, bg=COLORS["bg_dark"])
        frame.pack(fill="both", expand=True)

        # Header
        header = tk.Frame(frame, bg=COLORS["bg_dark"])
        header.pack(fill="x", pady=(0, 10))

        tk.Label(header, text="📋 HISTORIQUE DES ACCÈS",
                 bg=COLORS["bg_dark"], fg=COLORS["accent_blue"],
                 font=("Courier New", 13, "bold")).pack(side="left")

        # Filtre
        filter_frame = tk.Frame(header, bg=COLORS["bg_dark"])
        filter_frame.pack(side="right")

        tk.Label(filter_frame, text="Filtre:",
                 bg=COLORS["bg_dark"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(0, 5))

        self.log_filter = ttk.Combobox(filter_frame,
                                        values=["Tous", "AUTHORIZED", "UNAUTHORIZED_KNOWN", "UNKNOWN"],
                                        width=20, state="readonly")
        self.log_filter.set("Tous")
        self.log_filter.pack(side="left", padx=5)
        self.log_filter.bind("<<ComboboxSelected>>", lambda e: self._load_logs_table())

        self._make_button(filter_frame, "🔄", self._load_logs_table,
                          COLORS["bg_card"], COLORS["text_primary"]).pack(side="left", padx=5)

        # Table
        table_frame = tk.Frame(frame, bg=COLORS["bg_panel"],
                                highlightbackground=COLORS["border"], highlightthickness=1)
        table_frame.pack(fill="both", expand=True)

        cols = ("ID", "Horodatage", "Utilisateur", "ID Emp.", "Action", "Statut", "Confiance", "Tatoué")
        self.logs_tree = ttk.Treeview(table_frame, columns=cols, show="headings",
                                       selectmode="browse")

        widths = [50, 170, 140, 100, 140, 160, 80, 80]
        for col, w in zip(cols, widths):
            self.logs_tree.heading(col, text=col)
            self.logs_tree.column(col, width=w, anchor="center")

        vsb = ttk.Scrollbar(table_frame, orient="vertical",
                             command=self.logs_tree.yview)
        self.logs_tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.logs_tree.pack(fill="both", expand=True, padx=5, pady=5)

        # Tags
        self.logs_tree.tag_configure("authorized", foreground=COLORS["accent_green"])
        self.logs_tree.tag_configure("unauthorized", foreground=COLORS["accent_orange"])
        self.logs_tree.tag_configure("unknown", foreground=COLORS["accent_red"])

        # Actions
        actions = tk.Frame(frame, bg=COLORS["bg_dark"])
        actions.pack(fill="x", pady=5)

        self._make_button(actions, "🔍 Vérifier Tatouage",
                          self._verify_selected_log,
                          COLORS["accent_blue"], "white").pack(side="left", padx=5)

        self._make_button(actions, "📊 Rapport d'Intégrité",
                          self._generate_integrity_report,
                          COLORS["accent_purple"], "white").pack(side="left", padx=5)

        self._make_button(actions, "🖼️ Vérifier Image LSB",
                          self._verify_image_lsb,
                          COLORS["accent_orange"], "white").pack(side="left", padx=5)

        self._load_logs_table()

    def _load_logs_table(self):
        """Charge les logs dans la table."""
        for item in self.logs_tree.get_children():
            self.logs_tree.delete(item)

        filter_val = getattr(self, 'log_filter', None)
        status_filter = filter_val.get() if filter_val and filter_val.get() != "Tous" else None

        logs = self.db.get_logs(limit=200, status_filter=status_filter)

        for log in logs:
            log_id, ts, user_id, user_name, emp_id, action, status, confidence, wm_data, wm_verified, img_path, notes = log
            ts_short = ts[:19].replace("T", " ") if ts else "—"
            conf_str = f"{float(confidence):.1%}" if confidence else "—"
            wm_str = "✓" if wm_data else "✗"

            tag = "authorized" if status == "AUTHORIZED" else \
                  "unauthorized" if status == "UNAUTHORIZED_KNOWN" else "unknown"

            self.logs_tree.insert("", "end",
                                   values=(log_id, ts_short, user_name or "—",
                                           emp_id or "—", action, status,
                                           conf_str, wm_str),
                                   tags=(tag,))

    def _verify_selected_log(self):
        """Vérifie le tatouage du log sélectionné."""
        selected = self.logs_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Sélectionnez un log.")
            return

        item = self.logs_tree.item(selected[0])
        log_id = item["values"][0]

        log = self.db.get_log_by_id(log_id)
        if not log:
            messagebox.showerror("Erreur", "Log introuvable.")
            return

        log_id, ts, user_id, user_name, emp_id, action, status, confidence, wm_data, wm_verified, img_path, notes = log

        if not wm_data:
            messagebox.showwarning("Pas de Tatouage", "Ce log ne contient pas de tatouage.")
            return

        # Vérifier
        log_dict = {
            "id": log_id,
            "timestamp": ts,
            "user_name": user_name,
            "employee_id": emp_id,
            "action": action,
            "status": status,
            "confidence": confidence
        }

        result = self.watermark.verify_log_watermark(log_dict, wm_data)

        # Afficher résultat
        result_dialog = tk.Toplevel(self.root)
        result_dialog.title("Vérification du Tatouage")
        result_dialog.geometry("480x320")
        result_dialog.configure(bg=COLORS["bg_panel"])
        result_dialog.grab_set()

        is_valid = result["valid"]
        color = COLORS["accent_green"] if is_valid else COLORS["accent_red"]
        icon = "✅" if is_valid else "❌"
        title = "INTÉGRITÉ CONFIRMÉE" if is_valid else "ALTÉRATION DÉTECTÉE!"

        tk.Label(result_dialog, text=f"{icon} {title}",
                 bg=COLORS["bg_panel"], fg=color,
                 font=("Courier New", 14, "bold")).pack(pady=20)

        info_frame = tk.Frame(result_dialog, bg=COLORS["bg_card"],
                               highlightbackground=COLORS["border"], highlightthickness=1)
        info_frame.pack(fill="x", padx=20, pady=5)

        details = [
            ("Log ID", str(log_id)),
            ("Utilisateur", user_name or "—"),
            ("Statut", status),
            ("Signature", "✓ Valide" if result["signature_valid"] else "✗ Invalide"),
            ("Hash", "✓ Valide" if result["hash_valid"] else "✗ Invalide"),
            ("Tatoué le", result.get("watermark_timestamp", "—")[:19] if result.get("watermark_timestamp") else "—"),
            ("Algorithme", result.get("algorithm", "—")),
        ]

        for label, value in details:
            row = tk.Frame(info_frame, bg=COLORS["bg_card"])
            row.pack(fill="x", padx=15, pady=3)
            tk.Label(row, text=f"{label}:", bg=COLORS["bg_card"],
                     fg=COLORS["text_secondary"],
                     font=("Segoe UI", 9), width=15, anchor="w").pack(side="left")
            val_color = COLORS["accent_red"] if "✗" in value else COLORS["text_primary"]
            tk.Label(row, text=value, bg=COLORS["bg_card"],
                     fg=val_color,
                     font=("Segoe UI", 9, "bold")).pack(side="left")

        self._make_button(result_dialog, "Fermer", result_dialog.destroy,
                          COLORS["bg_card"], COLORS["text_primary"]).pack(pady=15)

    def _generate_integrity_report(self):
        """Génère un rapport d'intégrité complet."""
        logs = self.db.get_logs(limit=500)

        logs_dicts = []
        for log in logs:
            log_id, ts, user_id, user_name, emp_id, action, status, confidence, wm_data, wm_verified, img_path, notes = log
            logs_dicts.append({
                "id": log_id,
                "timestamp": ts,
                "user_name": user_name,
                "employee_id": emp_id,
                "action": action,
                "status": status,
                "confidence": confidence,
                "watermark_data": wm_data
            })

        report = self.watermark.generate_integrity_report(logs_dicts)

        # Afficher rapport
        report_dialog = tk.Toplevel(self.root)
        report_dialog.title("Rapport d'Intégrité")
        report_dialog.geometry("560x440")
        report_dialog.configure(bg=COLORS["bg_panel"])
        report_dialog.grab_set()

        tk.Label(report_dialog, text="📊 RAPPORT D'INTÉGRITÉ DES LOGS",
                 bg=COLORS["bg_panel"], fg=COLORS["accent_blue"],
                 font=("Courier New", 12, "bold")).pack(pady=15)

        # Stats
        stats_frame = tk.Frame(report_dialog, bg=COLORS["bg_card"],
                                highlightbackground=COLORS["border"], highlightthickness=1)
        stats_frame.pack(fill="x", padx=20, pady=5)

        score = report["integrity_score"]
        score_color = COLORS["accent_green"] if score >= 90 else \
                      COLORS["accent_orange"] if score >= 70 else COLORS["accent_red"]

        tk.Label(stats_frame, text=f"Score d'Intégrité: {score:.1f}%",
                 bg=COLORS["bg_card"], fg=score_color,
                 font=("Courier New", 16, "bold")).pack(pady=10)

        for label, value, color in [
            ("Total logs analysés", report["total"], COLORS["text_primary"]),
            ("Logs valides (tatouage OK)", report["valid"], COLORS["accent_green"]),
            ("Logs altérés", report["invalid"], COLORS["accent_red"]),
            ("Sans tatouage", report["no_watermark"], COLORS["accent_orange"]),
        ]:
            row = tk.Frame(stats_frame, bg=COLORS["bg_card"])
            row.pack(fill="x", padx=20, pady=3)
            tk.Label(row, text=f"{label}:", bg=COLORS["bg_card"],
                     fg=COLORS["text_secondary"],
                     font=("Segoe UI", 9), width=30, anchor="w").pack(side="left")
            tk.Label(row, text=str(value), bg=COLORS["bg_card"],
                     fg=color, font=("Segoe UI", 10, "bold")).pack(side="left")

        tk.Label(report_dialog,
                 text=f"Généré le: {report['generated_at'][:19].replace('T', ' ')}",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 8)).pack(pady=5)

        self._make_button(report_dialog, "Fermer", report_dialog.destroy,
                          COLORS["bg_card"], COLORS["text_primary"]).pack(pady=10)

    # ─────────────────────────────────────────────────────────────
    # Vue 4: Vérification Tatouage
    # ─────────────────────────────────────────────────────────────

    def _show_watermark_verify(self):
        """Vue de vérification manuelle des tatouages."""
        self._clear_content()
        self._stop_camera()

        frame = tk.Frame(self.content_frame, bg=COLORS["bg_dark"])
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="🔍 VÉRIFICATION DU TATOUAGE NUMÉRIQUE",
                 bg=COLORS["bg_dark"], fg=COLORS["accent_blue"],
                 font=("Courier New", 13, "bold")).pack(anchor="w", pady=(0, 15))

        # Explication
        info = tk.Frame(frame, bg=COLORS["bg_panel"],
                         highlightbackground=COLORS["border"], highlightthickness=1)
        info.pack(fill="x", pady=(0, 15))

        tk.Label(info,
                 text="Le tatouage numérique garantit l'intégrité des logs d'accès.\n"
                      "Chaque log est signé avec HMAC-SHA256. Toute modification du log "
                      "invalidera la signature et révélera l'altération.",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 9), justify="left", wraplength=800).pack(padx=15, pady=10)

        # Zone de vérification manuelle
        row = tk.Frame(frame, bg=COLORS["bg_dark"])
        row.pack(fill="both", expand=True)

        # Panneau gauche: entrée
        left = tk.Frame(row, bg=COLORS["bg_panel"],
                         highlightbackground=COLORS["border"], highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        tk.Label(left, text="DONNÉES DU LOG",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=15, pady=(10, 5))

        fields = {}
        for label, key in [("Timestamp", "timestamp"), ("Utilisateur", "user_name"),
                             ("ID Employé", "employee_id"), ("Action", "action"),
                             ("Statut", "status"), ("Confiance", "confidence")]:
            row_f = tk.Frame(left, bg=COLORS["bg_panel"])
            row_f.pack(fill="x", padx=15, pady=3)
            tk.Label(row_f, text=f"{label}:", bg=COLORS["bg_panel"],
                     fg=COLORS["text_secondary"],
                     font=("Segoe UI", 9), width=12, anchor="w").pack(side="left")
            entry = tk.Entry(row_f, bg=COLORS["bg_card"],
                             fg=COLORS["text_primary"],
                             insertbackground=COLORS["text_primary"],
                             relief="flat", font=("Segoe UI", 9), width=25,
                             highlightthickness=1,
                             highlightbackground=COLORS["border"])
            entry.pack(side="left", ipady=4, ipadx=4)
            fields[key] = entry

        tk.Label(left, text="WATERMARK (base64):",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=15, pady=(10, 3))

        wm_text = tk.Text(left, bg=COLORS["bg_card"],
                           fg=COLORS["text_primary"],
                           insertbackground=COLORS["text_primary"],
                           relief="flat", font=("Courier New", 8),
                           height=4, width=50,
                           highlightthickness=1,
                           highlightbackground=COLORS["border"])
        wm_text.pack(padx=15, pady=(0, 10), fill="x")

        def load_from_db():
            """Charge depuis la sélection dans logs."""
            log_id_str = simpledialog.askstring("Log ID", "Entrez l'ID du log:")
            if not log_id_str:
                return
            try:
                log_id = int(log_id_str)
                log = self.db.get_log_by_id(log_id)
                if not log:
                    messagebox.showerror("Erreur", "Log non trouvé.")
                    return
                log_id, ts, user_id, user_name, emp_id, action, status, confidence, wm_data, wm_verified, img_path, notes = log

                fields["timestamp"].delete(0, "end")
                fields["timestamp"].insert(0, ts or "")
                fields["user_name"].delete(0, "end")
                fields["user_name"].insert(0, user_name or "")
                fields["employee_id"].delete(0, "end")
                fields["employee_id"].insert(0, emp_id or "")
                fields["action"].delete(0, "end")
                fields["action"].insert(0, action or "")
                fields["status"].delete(0, "end")
                fields["status"].insert(0, status or "")
                fields["confidence"].delete(0, "end")
                fields["confidence"].insert(0, str(confidence or ""))

                wm_text.delete("1.0", "end")
                wm_text.insert("1.0", wm_data or "")

            except ValueError:
                messagebox.showerror("Erreur", "ID invalide.")

        btn_row = tk.Frame(left, bg=COLORS["bg_panel"])
        btn_row.pack(padx=15, pady=5)

        self._make_button(btn_row, "📂 Charger depuis DB",
                          load_from_db, COLORS["bg_card"], COLORS["text_primary"]).pack(side="left", padx=5)

        # Panneau droit: résultat
        right = tk.Frame(row, bg=COLORS["bg_panel"], width=300,
                          highlightbackground=COLORS["border"], highlightthickness=1)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        tk.Label(right, text="RÉSULTAT",
                 bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=15, pady=(10, 5))

        self.verify_result_label = tk.Label(right, text="—",
                                             bg=COLORS["bg_panel"],
                                             fg=COLORS["text_secondary"],
                                             font=("Courier New", 16, "bold"))
        self.verify_result_label.pack(pady=20)

        self.verify_details = tk.Text(right, bg=COLORS["bg_card"],
                                       fg=COLORS["text_primary"],
                                       relief="flat", font=("Segoe UI", 9),
                                       height=12, width=32,
                                       highlightthickness=1,
                                       highlightbackground=COLORS["border"],
                                       state="disabled")
        self.verify_details.pack(padx=10, pady=5, fill="x")

        def do_verify():
            log_data = {k: fields[k].get().strip() for k in fields}
            try:
                log_data["id"] = int(log_data.get("timestamp", "1").split("T")[0].replace("-", ""))
            except Exception:
                log_data["id"] = 0

            wm = wm_text.get("1.0", "end").strip()
            if not wm:
                messagebox.showwarning("Attention", "Entrez les données du tatouage.")
                return

            result = self.watermark.verify_log_watermark(log_data, wm)
            is_valid = result["valid"]
            color = COLORS["accent_green"] if is_valid else COLORS["accent_red"]
            icon = "✅" if is_valid else "❌"

            self.verify_result_label.configure(
                text=f"{icon} {'VALIDE' if is_valid else 'ALTÉRÉ!'}",
                fg=color
            )

            details_text = json.dumps({
                "Signature": "✓" if result["signature_valid"] else "✗",
                "Hash": "✓" if result["hash_valid"] else "✗",
                "Détails": result["details"],
                "Algo": result.get("algorithm", "—"),
                "Timestamp WM": result.get("watermark_timestamp", "—")[:19] if result.get("watermark_timestamp") else "—"
            }, indent=2, ensure_ascii=False)

            self.verify_details.configure(state="normal")
            self.verify_details.delete("1.0", "end")
            self.verify_details.insert("1.0", details_text)
            self.verify_details.configure(state="disabled")

        self._make_button(right, "🔍 VÉRIFIER", do_verify,
                          COLORS["accent_blue"], "white").pack(pady=10, ipadx=20, ipady=5)

    # ─────────────────────────────────────────────────────────────
    # Vue 5: Configuration
    # ─────────────────────────────────────────────────────────────

    def _show_settings(self):
        """Affiche la configuration."""
        self._clear_content()
        self._stop_camera()

        frame = tk.Frame(self.content_frame, bg=COLORS["bg_dark"])
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="⚙️ CONFIGURATION DU SYSTÈME",
                 bg=COLORS["bg_dark"], fg=COLORS["accent_blue"],
                 font=("Courier New", 13, "bold")).pack(anchor="w", pady=(0, 15))

        nb = ttk.Notebook(frame)
        nb.pack(fill="both", expand=True)

        # Tab 1: Système
        sys_tab = tk.Frame(nb, bg=COLORS["bg_panel"])
        nb.add(sys_tab, text="  Système  ")

        system_info = [
            ("Version", "1.0.0"),
            ("Module", "Biométrie & Tatouage ING-4-SSIRF"),
            ("Algorithme biométrie", "LBP + OpenCV"),
            ("Algorithme tatouage logs", "HMAC-SHA256"),
            ("Algorithme tatouage images", "LSB (Least Significant Bit)"),
            ("Base de données", "SQLite"),
            ("Seuil de confiance", "50%"),
        ]

        for label, value in system_info:
            row = tk.Frame(sys_tab, bg=COLORS["bg_panel"])
            row.pack(fill="x", padx=20, pady=5)
            tk.Label(row, text=f"{label}:", bg=COLORS["bg_panel"],
                     fg=COLORS["text_secondary"],
                     font=("Segoe UI", 9), width=25, anchor="w").pack(side="left")
            tk.Label(row, text=value, bg=COLORS["bg_panel"],
                     fg=COLORS["text_primary"],
                     font=("Segoe UI", 9, "bold")).pack(side="left")

        # Tab 2: Email
        email_tab = tk.Frame(nb, bg=COLORS["bg_panel"])
        nb.add(email_tab, text="  Alertes Email  ")

        config = self.alert_system.config
        email_fields = {}

        for label, key, default in [
            ("Serveur SMTP", "smtp_host", "smtp.gmail.com"),
            ("Port SMTP", "smtp_port", "587"),
            ("Email expéditeur", "smtp_user", ""),
            ("Mot de passe", "smtp_password", ""),
            ("Destinataires (virgule)", "alert_recipients_str", ""),
        ]:
            row = tk.Frame(email_tab, bg=COLORS["bg_panel"])
            row.pack(fill="x", padx=20, pady=8)
            tk.Label(row, text=f"{label}:", bg=COLORS["bg_panel"],
                     fg=COLORS["text_secondary"],
                     font=("Segoe UI", 9), width=22, anchor="w").pack(side="left")
            entry = tk.Entry(row, bg=COLORS["bg_card"],
                             fg=COLORS["text_primary"],
                             insertbackground=COLORS["text_primary"],
                             relief="flat", font=("Segoe UI", 9), width=30,
                             highlightthickness=1,
                             highlightbackground=COLORS["border"])
            if "password" in key.lower():
                entry.configure(show="•")
            current_val = config.get(key, default)
            if key == "alert_recipients_str":
                current_val = ", ".join(config.get("alert_recipients", []))
            elif key == "smtp_port":
                current_val = str(config.get("smtp_port", 587))
            entry.insert(0, str(current_val))
            entry.pack(side="left", ipady=4, ipadx=4)
            email_fields[key] = entry

        enabled_var = tk.BooleanVar(value=config.get("email_enabled", False))
        en_row = tk.Frame(email_tab, bg=COLORS["bg_panel"])
        en_row.pack(fill="x", padx=20, pady=8)
        tk.Label(en_row, text="Activer emails:", bg=COLORS["bg_panel"],
                 fg=COLORS["text_secondary"],
                 font=("Segoe UI", 9), width=22, anchor="w").pack(side="left")
        tk.Checkbutton(en_row, variable=enabled_var,
                       bg=COLORS["bg_panel"], fg=COLORS["text_primary"],
                       activebackground=COLORS["bg_panel"],
                       selectcolor=COLORS["bg_card"],
                       font=("Segoe UI", 9)).pack(side="left")

        def save_email_config():
            new_config = {
                "email_enabled": enabled_var.get(),
                "smtp_host": email_fields["smtp_host"].get().strip(),
                "smtp_port": int(email_fields["smtp_port"].get() or 587),
                "smtp_user": email_fields["smtp_user"].get().strip(),
                "smtp_password": email_fields["smtp_password"].get(),
                "alert_recipients": [
                    e.strip() for e in email_fields["alert_recipients_str"].get().split(",")
                    if e.strip()
                ],
                "alert_sound": True,
                "log_alerts": True
            }
            self.alert_system.save_config(new_config)
            messagebox.showinfo("Succès", "Configuration email sauvegardée.")

        self._make_button(email_tab, "💾 Sauvegarder",
                          save_email_config,
                          COLORS["accent_green"], "white").pack(pady=15)

    # ─────────────────────────────────────────────────────────────
    # Utilitaires
    # ─────────────────────────────────────────────────────────────

    def _reload_face_database(self):
        """Recharge les encodages de visages depuis la DB."""
        users = self.db.get_face_encodings()
        self.recognizer.load_known_faces(users)
        print(f"[GUI] {len(users)} visages chargés.")

    def _on_alert(self, alert):
        """Callback pour les alertes."""
        try:
            if hasattr(self, 'alerts_listbox'):
                ts = datetime.now().strftime("%H:%M:%S")
                msg = f"[{ts}] {alert['type']}: {alert['message'][:40]}"
                self.alerts_listbox.insert(0, msg)

                # Limiter à 20 entrées
                if self.alerts_listbox.size() > 20:
                    self.alerts_listbox.delete(20, "end")

                # Colorer selon le type
                if alert['type'] == "UNKNOWN":
                    self.alerts_listbox.itemconfig(0, fg=COLORS["accent_red"])
                elif alert['type'] == "UNAUTHORIZED_KNOWN":
                    self.alerts_listbox.itemconfig(0, fg=COLORS["accent_orange"])

            # Mettre à jour les stats de la sidebar
            self._update_sidebar_stats()

        except Exception as e:
            print(f"[GUI] Erreur callback alerte: {e}")


    def _verify_image_lsb(self):
        """Vérifie le tatouage LSB d'une image de capture."""
        # Chercher l'image du log sélectionné ou laisser choisir un fichier
        image_path = None
        selected = self.logs_tree.selection()

        if selected:
            item = self.logs_tree.item(selected[0])
            log_id = item["values"][0]
            log = self.db.get_log_by_id(log_id)
            if log:
                log_id, ts, user_id, user_name, emp_id, action, status, confidence, wm_data, wm_verified, img_path, notes = log
                if img_path and os.path.exists(img_path):
                    image_path = img_path

        if not image_path:
            image_path = filedialog.askopenfilename(
                title="Choisir une image de log",
                filetypes=[("Images", "*.jpg *.jpeg *.png"), ("Tous", "*.*")],
                initialdir="logs_watermarked"
            )

        if not image_path:
            return

        try:
            import cv2 as cv2_local
            import numpy as np
            img = cv2_local.imread(image_path)
            if img is None:
                messagebox.showerror("Erreur", "Impossible de lire l'image.")
                return

            result = self.watermark.verify_image_watermark(img)

            # Afficher résultat
            dialog = tk.Toplevel(self.root)
            dialog.title("Vérification LSB Image")
            dialog.geometry("520x320")
            dialog.configure(bg=COLORS["bg_panel"])
            dialog.grab_set()

            is_valid = result["valid"]
            color = COLORS["accent_green"] if is_valid else COLORS["accent_red"]
            icon = "✅" if is_valid else "❌"
            title_txt = "TATOUAGE LSB VALIDE" if is_valid else "IMAGE ALTÉRÉE / PAS DE TATOUAGE"

            tk.Label(dialog, text=f"{icon} {title_txt}",
                     bg=COLORS["bg_panel"], fg=color,
                     font=("Courier New", 13, "bold")).pack(pady=20)

            tk.Label(dialog, text=f"Fichier: {os.path.basename(image_path)}",
                     bg=COLORS["bg_panel"], fg=COLORS["text_secondary"],
                     font=("Segoe UI", 9)).pack()

            info_frame = tk.Frame(dialog, bg=COLORS["bg_card"],
                                   highlightbackground=COLORS["border"], highlightthickness=1)
            info_frame.pack(fill="x", padx=20, pady=10)

            tk.Label(info_frame, text="Tatouage extrait:",
                     bg=COLORS["bg_card"], fg=COLORS["text_secondary"],
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(8,2))

            extracted_text = tk.Text(info_frame, bg=COLORS["bg_dark"],
                                      fg=COLORS["accent_green"] if is_valid else COLORS["accent_red"],
                                      font=("Courier New", 8), height=3, relief="flat",
                                      highlightthickness=0)
            extracted_text.pack(fill="x", padx=10, pady=(0,5))
            extracted_text.insert("1.0", result.get("extracted", "(vide)") or "(vide)")
            extracted_text.configure(state="disabled")

            tk.Label(info_frame, text=f"Détails: {result['details']}",
                     bg=COLORS["bg_card"], fg=color,
                     font=("Segoe UI", 9), wraplength=460, justify="left").pack(
                     anchor="w", padx=10, pady=(0,8))

            self._make_button(dialog, "Fermer", dialog.destroy,
                              COLORS["bg_card"], COLORS["text_primary"]).pack(pady=10)

        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de vérification: {str(e)}")

    def __del__(self):
        """Nettoyage à la fermeture."""
        self._stop_camera()
