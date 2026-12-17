"""
Système de Contrôle d'Accès Biométrique avec Tatouage des Logs
Module Principal - Point d'entrée de l'application
Auteur: Projet ING-4-SSIRF
"""

import tkinter as tk
from tkinter import messagebox
import sys
import os

# Ajouter le répertoire courant au path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.database import DatabaseManager
from modules.gui import MainApplication


def main():
    """Point d'entrée principal de l'application."""
    # Initialiser la base de données
    db = DatabaseManager()
    db.initialize()

    # Lancer l'interface graphique
    root = tk.Tk()
    app = MainApplication(root, db)
    root.mainloop()


if __name__ == "__main__":
    main()
