import argparse
from dataclasses import dataclass
from pathlib import Path
from tkinter import messagebox, ttk
from unicodedata import combining, normalize

import customtkinter as ctk


NAVY = "#20304f"
ACTIVE = "#486499"
GRAY = "#dce0e6"
TEXT = "#101827"
BORDER = "#b4becd"
TOUS = "Tous les livres"
DISPONIBLES = "Disponibles"


@dataclass(frozen=True)
class Livre:
    titre: str
    auteur: str
    isbn: str
    disponible: bool


def charger_livres(chemin):
    livres = []
    for numero, ligne in enumerate(chemin.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not ligne.strip():
            continue
        champs = ligne.split("|")
        if len(champs) < 4 or champs[3] not in ("0", "1"):
            raise ValueError(f"Enregistrement invalide à la ligne {numero} de {chemin}.")
        titre, auteur, isbn, statut = champs[:4]
        livres.append(Livre(titre, auteur, isbn, statut == "1"))
    return livres


def normaliser(texte):
    return "".join(
        caractere for caractere in normalize("NFD", texte.casefold())
        if not combining(caractere)
    )


def filtrer_livres(livres, champ, recherche, disponibles):
    terme = normaliser(recherche.strip())
    return [
        livre for livre in livres
        if (livre.disponible or not disponibles)
        and terme in normaliser(livre.titre if champ == "Titre" else livre.auteur)
    ]


class EcranLivres(ctk.CTk):
    def __init__(self, livres):
        super().__init__(fg_color="#edf0f5")
        self.title("Bibliothèque personnelle — Livres")
        self.geometry("1150x700")
        self.minsize(850, 480)
        self.livres = livres
        self.recherche = ("Titre", "")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.creer_navigation()

        contenu = ctk.CTkFrame(self, fg_color="transparent")
        contenu.grid(row=0, column=1, sticky="nsew", padx=18, pady=22)
        contenu.grid_columnconfigure(0, weight=1)
        contenu.grid_rowconfigure(3, weight=1)

        en_tete = ctk.CTkFrame(contenu, fg_color="transparent")
        en_tete.grid(row=0, column=0, sticky="ew", pady=(0, 22))
        ctk.CTkLabel(en_tete, text="Livres", text_color=TEXT,
                     font=ctk.CTkFont(size=38, weight="bold")).pack(side="left")
        self.bouton(en_tete, "+ Ajouter un livre", state="disabled").pack(side="right")

        self.creer_recherche(contenu)
        self.filtre = ctk.CTkSegmentedButton(
            contenu, values=[TOUS, DISPONIBLES], command=self.actualiser,
            height=38, fg_color=GRAY, selected_color=NAVY, selected_hover_color=ACTIVE,
            unselected_color="#556179", unselected_hover_color=ACTIVE,
            text_color="white", font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.filtre.set(TOUS)
        self.filtre.grid(row=2, column=0, sticky="w", pady=(20, 16))

        self.creer_tableau(contenu)
        pied = ctk.CTkFrame(contenu, fg_color="transparent")
        pied.grid(row=4, column=0, sticky="ew", pady=(14, 0))
        self.compteur = ctk.CTkLabel(pied, text_color=TEXT, font=ctk.CTkFont(size=15))
        self.compteur.pack(side="left")
        self.bouton(pied, "Supprimer le livre sélectionné", state="disabled").pack(side="right")
        self.actualiser()

    @staticmethod
    def bouton(parent, texte, **options):
        couleurs = dict(fg_color=NAVY, hover_color=ACTIVE, text_color="white",
                        text_color_disabled="#e1e6ee")
        couleurs.update(options)
        return ctk.CTkButton(parent, text=texte, height=38,
                             font=ctk.CTkFont(size=14), **couleurs)

    def creer_navigation(self):
        navigation = ctk.CTkFrame(self, width=195, corner_radius=0, fg_color="#16243d")
        navigation.grid(row=0, column=0, sticky="ns")
        navigation.pack_propagate(False)
        ctk.CTkLabel(navigation, text="Bibliothèque\npersonnelle", justify="left",
                     text_color="white", font=ctk.CTkFont(size=22, weight="bold")).pack(
                         anchor="w", padx=16, pady=(22, 24))
        self.bouton(navigation, "Livres", fg_color=ACTIVE, anchor="w",
                    command=self.reinitialiser).pack(fill="x", padx=8, pady=4)
        for rubrique in ("Utilisateurs", "Emprunts et retours", "Statistiques", "Sauvegardes"):
            self.bouton(navigation, rubrique, fg_color="#303e58", anchor="w",
                        state="disabled").pack(fill="x", padx=8, pady=4)
        self.bouton(navigation, "Quitter", command=self.destroy, fg_color="#394760",
                    anchor="w").pack(side="bottom", fill="x", padx=8, pady=16)

    def creer_recherche(self, parent):
        barre = ctk.CTkFrame(parent, fg_color="#f8f9fb", border_width=1, border_color=BORDER)
        barre.grid(row=1, column=0, sticky="ew")
        barre.grid_columnconfigure(1, weight=1)
        self.champ = ctk.CTkOptionMenu(
            barre, values=["Titre", "Auteur"], width=115, height=38,
            fg_color=GRAY, button_color=GRAY, button_hover_color=BORDER, text_color=TEXT,
        )
        self.champ.grid(row=0, column=0, padx=(12, 8), pady=12)
        self.saisie = ctk.CTkEntry(
            barre, placeholder_text="Rechercher un livre", height=38,
            fg_color="white", text_color=TEXT, border_color=BORDER,
        )
        self.saisie.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=12)
        self.saisie.bind("<Return>", self.lancer_recherche)
        self.bouton(barre, "Rechercher", width=100, command=self.lancer_recherche).grid(
            row=0, column=2, padx=(0, 8), pady=12)
        self.bouton(barre, "Réinitialiser", width=100, command=self.reinitialiser,
                    fg_color=GRAY, hover_color=BORDER, text_color=TEXT).grid(
                        row=0, column=3, padx=(0, 12), pady=12)

    def creer_tableau(self, parent):
        cadre = ctk.CTkFrame(parent, fg_color="white", border_color=BORDER, border_width=1)
        cadre.grid(row=3, column=0, sticky="nsew")
        cadre.grid_columnconfigure(0, weight=1)
        cadre.grid_rowconfigure(0, weight=1)

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Livres.Treeview", background="white", fieldbackground="white",
                        foreground=TEXT, rowheight=36, font=("Segoe UI", 11),
                        borderwidth=0)
        style.configure("Livres.Treeview.Heading", background=GRAY, foreground=TEXT,
                        font=("Segoe UI", 11, "bold"), padding=(8, 10))
        style.map("Livres.Treeview", background=[("selected", "#cbdcf7")],
                  foreground=[("selected", TEXT)])
        colonnes = ("Titre", "Auteur", "ISBN", "Statut")
        self.tableau = ttk.Treeview(cadre, columns=colonnes, show="headings",
                                    selectmode="browse", style="Livres.Treeview")
        for colonne, largeur, minimum in zip(colonnes, (250, 220, 180, 120), (125, 120, 130, 95)):
            self.tableau.heading(colonne, text=colonne, anchor="w")
            self.tableau.column(colonne, width=largeur, minwidth=minimum, anchor="w")
        self.tableau.grid(row=0, column=0, sticky="nsew", padx=(1, 0), pady=1)
        barre = ctk.CTkScrollbar(cadre, command=self.tableau.yview, fg_color="white")
        barre.grid(row=0, column=1, sticky="ns", padx=(0, 2), pady=2)
        self.tableau.configure(yscrollcommand=barre.set)

    def lancer_recherche(self, _evenement=None):
        self.recherche = (self.champ.get(), self.saisie.get())
        self.actualiser()

    def reinitialiser(self):
        self.champ.set("Titre")
        self.saisie.delete(0, "end")
        self.filtre.set(TOUS)
        self.lancer_recherche()

    def actualiser(self, _valeur=None):
        champ, texte = self.recherche
        livres = filtrer_livres(self.livres, champ, texte, self.filtre.get() == DISPONIBLES)
        self.tableau.delete(*self.tableau.get_children())
        for livre in livres:
            statut = "Disponible" if livre.disponible else "Emprunté"
            self.tableau.insert("", "end", values=(livre.titre, livre.auteur, livre.isbn, statut))
        nombre = len(livres)
        libelle = "livre affiché" if nombre == 1 else "livres affichés"
        self.compteur.configure(text=f"{nombre} {libelle}")


def main():
    parser = argparse.ArgumentParser(description="Afficher le catalogue de la bibliothèque.")
    parser.add_argument("-d", "--data-dir", type=Path,
                        default=Path(__file__).resolve().parent / "data",
                        help="répertoire contenant books.txt")
    args = parser.parse_args()
    ctk.set_appearance_mode("light")
    try:
        livres = charger_livres(args.data_dir / "books.txt")
    except (OSError, ValueError) as erreur:
        fenetre = ctk.CTk()
        fenetre.withdraw()
        messagebox.showerror("Catalogue indisponible", str(erreur), parent=fenetre)
        fenetre.destroy()
        return 1
    EcranLivres(livres).mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
