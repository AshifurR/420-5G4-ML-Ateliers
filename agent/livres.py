import argparse
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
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
    emprunteur: str = ""


def charger_livres(chemin):
    livres = []
    for numero, ligne in enumerate(chemin.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not ligne.strip():
            continue
        champs = ligne.split("|")
        if len(champs) < 4 or champs[3] not in ("0", "1"):
            raise ValueError(f"Enregistrement invalide à la ligne {numero} de {chemin}.")
        titre, auteur, isbn, statut = champs[:4]
        emprunteur = champs[4] if len(champs) >= 5 else ""
        livres.append(Livre(titre, auteur, isbn, statut == "1", emprunteur))
    return livres


def sauvegarder_livres(chemin, livres):
    temporaire = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=chemin.parent, delete=False
        ) as fichier:
            temporaire = Path(fichier.name)
            for livre in livres:
                statut = "1" if livre.disponible else "0"
                fichier.write(
                    f"{livre.titre}|{livre.auteur}|{livre.isbn}|{statut}|{livre.emprunteur}\n"
                )
        temporaire.replace(chemin)
    finally:
        if temporaire is not None:
            temporaire.unlink(missing_ok=True)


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
    def __init__(self, livres, chemin):
        super().__init__(fg_color="#edf0f5")
        self.title("Bibliothèque personnelle — Livres")
        self.geometry("1150x700")
        self.minsize(850, 480)
        self.livres = livres
        self.chemin = chemin
        self.modifie = False
        self.colonne_tri = None
        self.tri_descendant = False
        self.lignes = {}
        self.protocol("WM_DELETE_WINDOW", self.quitter)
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
        self.bouton(en_tete, "+ Ajouter un livre", command=self.ouvrir_ajout).pack(side="right")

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
        self.supprimer = self.bouton(
            pied, "Supprimer le livre sélectionné",
            command=self.supprimer_selection, state="disabled",
        )
        self.supprimer.pack(side="right")
        self.tableau.bind("<<TreeviewSelect>>", self.maj_suppression)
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
        self.bouton(navigation, "Quitter", command=self.quitter, fg_color="#394760",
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
            if colonne in ("Titre", "Auteur"):
                self.tableau.heading(colonne, command=lambda nom=colonne: self.trier(nom))
            self.tableau.column(colonne, width=largeur, minwidth=minimum, anchor="w")
        self.tableau.grid(row=0, column=0, sticky="nsew", padx=(1, 0), pady=1)
        barre = ctk.CTkScrollbar(cadre, command=self.tableau.yview, fg_color="white")
        barre.grid(row=0, column=1, sticky="ns", padx=(0, 2), pady=2)
        self.tableau.configure(yscrollcommand=barre.set)

    def ouvrir_ajout(self):
        dialogue = ctk.CTkToplevel(self)
        dialogue.title("Ajouter un livre")
        dialogue.transient(self)
        dialogue.resizable(False, False)
        formulaire = ctk.CTkFrame(dialogue, fg_color="transparent")
        formulaire.pack(padx=20, pady=16)
        champs = []
        for libelle in ("Titre", "Auteur", "ISBN"):
            ctk.CTkLabel(formulaire, text=libelle).pack(anchor="w")
            entree = ctk.CTkEntry(formulaire, width=320)
            entree.pack(pady=(0, 10))
            champs.append(entree)

        erreur = ctk.CTkLabel(formulaire, text="", text_color="#a32030", wraplength=320)
        erreur.pack(fill="x")

        def valider(_evenement=None):
            titre, auteur, isbn = (champ.get().strip() for champ in champs)
            if not all((titre, auteur, isbn)):
                erreur.configure(text="Renseigne le titre, l’auteur et l’ISBN.")
                return
            if any(caractere in valeur for valeur in (titre, auteur, isbn)
                   for caractere in "|\r\n"):
                erreur.configure(text="Les champs ne peuvent pas contenir de barre verticale.")
                return
            cle_isbn = isbn.replace("-", "").replace(" ", "").casefold()
            if any(livre.isbn.replace("-", "").replace(" ", "").casefold() == cle_isbn
                   for livre in self.livres):
                erreur.configure(text="Un livre possède déjà cet ISBN.")
                return
            self.livres.append(Livre(titre, auteur, isbn, True))
            self.modifie = True
            dialogue.destroy()
            self.reinitialiser()

        actions = ctk.CTkFrame(formulaire, fg_color="transparent")
        actions.pack(fill="x", pady=(8, 0))
        self.bouton(actions, "Annuler", command=dialogue.destroy).pack(side="left")
        self.bouton(actions, "Ajouter", command=valider).pack(side="right")
        dialogue.bind("<Return>", valider)
        dialogue.bind("<Escape>", lambda _evenement: dialogue.destroy())
        dialogue.wait_visibility()
        dialogue.grab_set()
        champs[0].focus_set()

    def livre_selectionne(self):
        selection = self.tableau.selection()
        return self.lignes.get(selection[0]) if selection else None

    def maj_suppression(self, _evenement=None):
        livre = self.livre_selectionne()
        self.supprimer.configure(state="normal" if livre and livre.disponible else "disabled")

    def supprimer_selection(self):
        livre = self.livre_selectionne()
        if livre is None or not livre.disponible:
            return
        if messagebox.askyesno(
            "Supprimer le livre",
            f"Supprimer « {livre.titre} » du catalogue ?",
            parent=self,
        ):
            self.livres = [notice for notice in self.livres if notice is not livre]
            self.modifie = True
            self.actualiser()

    def quitter(self):
        if self.modifie:
            try:
                sauvegarder_livres(self.chemin, self.livres)
            except OSError as erreur:
                messagebox.showerror("Sauvegarde impossible", str(erreur), parent=self)
                return
        self.destroy()

    def trier(self, colonne):
        self.tri_descendant = self.colonne_tri == colonne and not self.tri_descendant
        self.colonne_tri = colonne
        for nom in ("Titre", "Auteur"):
            fleche = " ↓" if self.tri_descendant else " ↑"
            self.tableau.heading(nom, text=nom + (fleche if nom == colonne else ""))
        self.actualiser()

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
        if self.colonne_tri:
            livres.sort(
                key=lambda livre: normaliser(livre.titre if self.colonne_tri == "Titre" else livre.auteur),
                reverse=self.tri_descendant,
            )
        self.tableau.delete(*self.tableau.get_children())
        self.lignes.clear()
        for livre in livres:
            statut = "Disponible" if livre.disponible else "Emprunté"
            ligne = self.tableau.insert(
                "", "end", values=(livre.titre, livre.auteur, livre.isbn, statut)
            )
            self.lignes[ligne] = livre
        self.maj_suppression()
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
    chemin = args.data_dir / "books.txt"
    try:
        livres = charger_livres(chemin)
    except (OSError, ValueError) as erreur:
        fenetre = ctk.CTk()
        fenetre.withdraw()
        messagebox.showerror("Catalogue indisponible", str(erreur), parent=fenetre)
        fenetre.destroy()
        return 1
    EcranLivres(livres, chemin).mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())