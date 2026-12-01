import argparse
from dataclasses import dataclass, replace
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


@dataclass(frozen=True)
class Utilisateur:
    nom: str
    identifiant: str
    emprunts: str = ""


def charger_utilisateurs(chemin):
    try:
        lignes = chemin.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return []
    utilisateurs = []
    for numero, ligne in enumerate(lignes, 1):
        if not ligne.strip():
            continue
        champs = ligne.split("|")
        if len(champs) not in (2, 3) or not all(champs[:2]):
            raise ValueError(f"Enregistrement invalide à la ligne {numero} de {chemin}.")
        utilisateurs.append(Utilisateur(*champs))
    return utilisateurs


def sauvegarder_livres(chemin, livres):
    lignes = (
        f"{livre.titre}|{livre.auteur}|{livre.isbn}|{int(livre.disponible)}|{livre.emprunteur}"
        for livre in livres
    )
    sauvegarder_lignes(chemin, lignes)


def sauvegarder_lignes(chemin, lignes):
    temporaire = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=chemin.parent, delete=False
        ) as fichier:
            temporaire = Path(fichier.name)
            for ligne in lignes:
                fichier.write(ligne + "\n")
        temporaire.replace(chemin)
    finally:
        if temporaire is not None:
            temporaire.unlink(missing_ok=True)


def normaliser(texte):
    return "".join(
        caractere for caractere in normalize("NFD", texte.casefold())
        if not combining(caractere)
    )


def normaliser_isbn(isbn):
    return isbn.replace("-", "").replace(" ", "").casefold()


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
        self.utilisateurs_modifies = False
        self.chemin_utilisateurs = chemin.with_name("users.txt")
        self.page_utilisateurs = None
        self.page_emprunts = None
        self.page_statistiques = None
        self.utilisateurs = None
        self.colonne_tri = None
        self.tri_descendant = False
        self.lignes = {}
        self.protocol("WM_DELETE_WINDOW", self.quitter)
        self.recherche = ("Titre", "")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.creer_navigation()

        contenu = ctk.CTkFrame(self, fg_color="transparent")
        self.page_livres = contenu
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

        self.tableau = self.creer_tableau(
            contenu, 3, (("Titre", 250, 125), ("Auteur", 220, 120),
                         ("ISBN", 180, 130), ("Statut", 120, 95))
        )
        for colonne in ("Titre", "Auteur"):
            self.tableau.heading(colonne, command=lambda nom=colonne: self.trier(nom))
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
        self.nav_livres = self.bouton(
            navigation, "Livres", fg_color=ACTIVE, anchor="w", command=self.afficher_livres
        )
        self.nav_livres.pack(fill="x", padx=8, pady=4)
        self.nav_utilisateurs = self.bouton(
            navigation, "Utilisateurs", fg_color="#303e58", anchor="w",
            command=self.afficher_utilisateurs,
        )
        self.nav_utilisateurs.pack(fill="x", padx=8, pady=4)
        self.nav_emprunts = self.bouton(
            navigation, "Emprunts et retours", fg_color="#303e58", anchor="w",
            command=self.afficher_emprunts,
        )
        self.nav_emprunts.pack(fill="x", padx=8, pady=4)
        self.nav_statistiques = self.bouton(
            navigation, "Statistiques", fg_color="#303e58", anchor="w",
            command=self.afficher_statistiques,
        )
        self.nav_statistiques.pack(fill="x", padx=8, pady=4)
        self.bouton(navigation, "Sauvegardes", fg_color="#303e58", anchor="w",
                    state="disabled").pack(fill="x", padx=8, pady=4)
        self.bouton(navigation, "Quitter", command=self.quitter, fg_color="#394760",
                    anchor="w").pack(side="bottom", fill="x", padx=8, pady=16)

    def afficher_page(self, page, bouton, titre):
        for cadre in (self.page_livres, self.page_utilisateurs, self.page_emprunts,
                       self.page_statistiques):
            if cadre is not None and cadre is not page:
                cadre.grid_remove()
        page.grid(row=0, column=1, sticky="nsew", padx=18, pady=22)
        self.title(f"Bibliothèque personnelle — {titre}")
        for navigation in (self.nav_livres, self.nav_utilisateurs, self.nav_emprunts,
                            self.nav_statistiques):
            navigation.configure(fg_color=ACTIVE if navigation is bouton else "#303e58")

    def afficher_livres(self):
        if self.page_livres.grid_info():
            self.reinitialiser()
        self.afficher_page(self.page_livres, self.nav_livres, "Livres")

    def initialiser_utilisateurs(self):
        if self.utilisateurs is None:
            try:
                self.utilisateurs = charger_utilisateurs(self.chemin_utilisateurs)
            except (OSError, ValueError) as erreur:
                messagebox.showerror("Utilisateurs indisponibles", str(erreur), parent=self)
                return False
        return True

    def afficher_utilisateurs(self):
        if not self.initialiser_utilisateurs():
            return
        if self.page_utilisateurs is None:
            self.creer_page_utilisateurs()
        self.afficher_page(self.page_utilisateurs, self.nav_utilisateurs, "Utilisateurs")

    def afficher_statistiques(self):
        if not self.initialiser_utilisateurs():
            return

        if self.page_statistiques is None:
            self.creer_page_statistiques()

        total_livres = len(self.livres)
        disponibles = sum(livre.disponible for livre in self.livres)
        valeurs = (total_livres, disponibles, total_livres - disponibles, len(self.utilisateurs))
        for compteur, valeur in zip(self.compteurs_statistiques, valeurs):
            compteur.configure(text=str(valeur))

        self.afficher_page(self.page_statistiques, self.nav_statistiques, "Statistiques")

    def creer_page_statistiques(self):
        page = ctk.CTkFrame(self, fg_color="transparent")
        self.page_statistiques = page
        page.grid_columnconfigure((0, 1), weight=1, uniform="statistiques")
        ctk.CTkLabel(
            page, text="Statistiques", text_color=TEXT,
            font=ctk.CTkFont(size=38, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 22))

        libelles = ("Total des livres", "Livres disponibles", "Livres empruntés",
                    "Total des utilisateurs")
        self.compteurs_statistiques = []
        for index, libelle in enumerate(libelles):
            ligne, colonne = divmod(index, 2)
            carte = ctk.CTkFrame(page, fg_color="#f8f9fb", border_width=1, border_color=BORDER)
            carte.grid(row=ligne + 1, column=colonne, sticky="ew", pady=(0, 16),
                       padx=(0, 8) if colonne == 0 else (8, 0))
            ctk.CTkLabel(carte, text=libelle, text_color=TEXT,
                         font=ctk.CTkFont(size=16, weight="bold")).pack(
                             anchor="w", padx=18, pady=(14, 0))
            compteur = ctk.CTkLabel(carte, text="", text_color=NAVY,
                                    font=ctk.CTkFont(size=36, weight="bold"))
            compteur.pack(anchor="w", padx=18, pady=(2, 14))
            self.compteurs_statistiques.append(compteur)

    def afficher_emprunts(self):
        if not self.initialiser_utilisateurs():
            return
        if self.page_emprunts is None:
            page = ctk.CTkFrame(self, fg_color="transparent")
            self.page_emprunts = page
            page.grid_columnconfigure((0, 1), weight=1, uniform="formulaires")
            ctk.CTkLabel(
                page, text="Emprunts et retours", text_color=TEXT,
                font=ctk.CTkFont(size=38, weight="bold"),
            ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 22))
            self.creer_formulaire_pret(
                page, 0, "Emprunter", ("ISBN", "ID utilisateur"), self.emprunter,
                "Emprunt enregistré.",
            )
            self.creer_formulaire_pret(
                page, 1, "Retourner", ("ISBN",), self.retourner, "Retour enregistré.",
            )
        self.afficher_page(self.page_emprunts, self.nav_emprunts, "Emprunts et retours")

    def creer_formulaire_pret(self, page, colonne, titre, libelles, action, confirmation):
        cadre = ctk.CTkFrame(page, fg_color="#f8f9fb", border_width=1, border_color=BORDER)
        cadre.grid(row=1, column=colonne, sticky="nsew", padx=(0, 8) if colonne == 0 else (8, 0))
        ctk.CTkLabel(cadre, text=titre, text_color=TEXT,
                     font=ctk.CTkFont(size=22, weight="bold")).pack(anchor="w", padx=16, pady=12)
        champs = []
        for libelle in libelles:
            ctk.CTkLabel(cadre, text=libelle, text_color=TEXT).pack(anchor="w", padx=16)
            entree = ctk.CTkEntry(cadre, height=38, border_color=BORDER)
            entree.pack(fill="x", padx=16, pady=(0, 10))
            champs.append(entree)

        resultat = ctk.CTkLabel(cadre, text="", wraplength=240)

        def valider(_evenement=None):
            erreur = action(*(champ.get().strip() for champ in champs))
            if not erreur:
                for champ in champs:
                    champ.delete(0, "end")
                champs[0].focus_set()
            resultat.configure(text=erreur or confirmation,
                               text_color="#a32030" if erreur else "#17603a")

        self.bouton(cadre, titre, command=valider).pack(anchor="w", padx=16, pady=(4, 0))
        resultat.pack(anchor="w", padx=16, pady=10)
        for champ in champs:
            champ.bind("<Return>", valider)

    def index_livre(self, isbn):
        cle = normaliser_isbn(isbn)
        if not cle:
            return None
        return next((i for i, livre in enumerate(self.livres)
                     if normaliser_isbn(livre.isbn) == cle), None)

    def emprunter(self, isbn, identifiant):
        if not isbn or not identifiant:
            return "Renseigne l’ISBN et l’ID utilisateur."
        index = self.index_livre(isbn)
        if index is None:
            return "Aucun livre ne correspond à cet ISBN."
        livre = self.livres[index]
        if not livre.disponible:
            return "Ce livre est déjà emprunté."
        for position, utilisateur in enumerate(self.utilisateurs):
            if utilisateur.identifiant == identifiant:
                emprunts = utilisateur.emprunts.split(",") if utilisateur.emprunts else []
                if livre.isbn not in emprunts:
                    emprunts.append(livre.isbn)
                    self.utilisateurs[position] = replace(utilisateur, emprunts=",".join(emprunts))
                    self.utilisateurs_modifies = True
                self.livres[index] = replace(livre, disponible=False, emprunteur=identifiant)
                self.modifie = True
                self.actualiser()
                return None
        return "Aucun utilisateur ne correspond à cet ID."

    def retourner(self, isbn):
        if not isbn:
            return "Renseigne l’ISBN."
        index = self.index_livre(isbn)
        if index is None:
            return "Aucun livre ne correspond à cet ISBN."
        livre = self.livres[index]
        if livre.disponible:
            return "Ce livre est déjà disponible."
        for position, utilisateur in enumerate(self.utilisateurs):
            emprunts = utilisateur.emprunts.split(",")
            restants = [code for code in emprunts if code != livre.isbn]
            if restants != emprunts:
                self.utilisateurs[position] = replace(utilisateur, emprunts=",".join(restants))
                self.utilisateurs_modifies = True
        self.livres[index] = replace(livre, disponible=True, emprunteur="")
        self.modifie = True
        self.actualiser()
        return None

    def creer_page_utilisateurs(self):
        page = ctk.CTkFrame(self, fg_color="transparent")
        self.page_utilisateurs = page
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)

        en_tete = ctk.CTkFrame(page, fg_color="transparent")
        en_tete.grid(row=0, column=0, sticky="ew", pady=(0, 22))
        ctk.CTkLabel(en_tete, text="Utilisateurs", text_color=TEXT,
                     font=ctk.CTkFont(size=38, weight="bold")).pack(side="left")
        self.bouton(en_tete, "+ Ajouter un utilisateur",
                    command=self.ouvrir_ajout_utilisateur).pack(side="right")
        self.tableau_utilisateurs = self.creer_tableau(
            page, 1, (("Nom", 450, 160), ("ID utilisateur", 250, 120))
        )
        self.actualiser_utilisateurs()

    def actualiser_utilisateurs(self):
        tableau = self.tableau_utilisateurs
        tableau.delete(*tableau.get_children())
        for utilisateur in self.utilisateurs:
            tableau.insert("", "end", values=(utilisateur.nom, utilisateur.identifiant))

    def ouvrir_ajout_utilisateur(self):
        def ajouter(nom, identifiant):
            if not nom or not identifiant:
                return "Renseigne le nom et l’ID utilisateur."
            if any(caractere in nom or caractere in identifiant for caractere in "|\r\n"):
                return "Les champs ne peuvent contenir ni barre verticale ni saut de ligne."
            if any(utilisateur.identifiant == identifiant for utilisateur in self.utilisateurs):
                return "Cet ID utilisateur existe déjà."
            self.utilisateurs.append(Utilisateur(nom, identifiant))
            self.utilisateurs_modifies = True
            self.actualiser_utilisateurs()
            self.tableau_utilisateurs.yview_moveto(1)
            return None

        self.ouvrir_formulaire("Ajouter un utilisateur", ("Nom", "ID utilisateur"), ajouter)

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

    def creer_tableau(self, parent, ligne, colonnes):
        cadre = ctk.CTkFrame(parent, fg_color="white", border_color=BORDER, border_width=1)
        cadre.grid(row=ligne, column=0, sticky="nsew")
        cadre.grid_columnconfigure(0, weight=1)
        cadre.grid_rowconfigure(0, weight=1)

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Bibliotheque.Treeview", background="white", fieldbackground="white",
                        foreground=TEXT, rowheight=36, font=("Segoe UI", 11),
                        borderwidth=0)
        style.configure("Bibliotheque.Treeview.Heading", background=GRAY, foreground=TEXT,
                        font=("Segoe UI", 11, "bold"), padding=(8, 10))
        style.map("Bibliotheque.Treeview", background=[("selected", "#cbdcf7")],
                  foreground=[("selected", TEXT)])
        tableau = ttk.Treeview(
            cadre, columns=[nom for nom, _, _ in colonnes], show="headings",
            selectmode="browse", style="Bibliotheque.Treeview",
        )
        for nom, largeur, minimum in colonnes:
            tableau.heading(nom, text=nom, anchor="w")
            tableau.column(nom, width=largeur, minwidth=minimum, anchor="w")
        tableau.grid(row=0, column=0, sticky="nsew", padx=(1, 0), pady=1)
        barre = ctk.CTkScrollbar(cadre, command=tableau.yview, fg_color="white")
        barre.grid(row=0, column=1, sticky="ns", padx=(0, 2), pady=2)
        tableau.configure(yscrollcommand=barre.set)
        return tableau

    def ouvrir_ajout(self):
        def ajouter(titre, auteur, isbn):
            if not all((titre, auteur, isbn)):
                return "Renseigne le titre, l’auteur et l’ISBN."
            if any(caractere in valeur for valeur in (titre, auteur, isbn)
                   for caractere in "|\r\n"):
                return "Les champs ne peuvent pas contenir de barre verticale."
            cle_isbn = normaliser_isbn(isbn)
            if any(normaliser_isbn(livre.isbn) == cle_isbn for livre in self.livres):
                return "Un livre possède déjà cet ISBN."
            self.livres.append(Livre(titre, auteur, isbn, True))
            self.modifie = True
            self.reinitialiser()
            return None

        self.ouvrir_formulaire("Ajouter un livre", ("Titre", "Auteur", "ISBN"), ajouter)

    def ouvrir_formulaire(self, titre, libelles, ajouter):
        dialogue = ctk.CTkToplevel(self)
        dialogue.title(titre)
        dialogue.transient(self)
        dialogue.resizable(False, False)
        formulaire = ctk.CTkFrame(dialogue, fg_color="transparent")
        formulaire.pack(padx=20, pady=16)
        champs = []
        for libelle in libelles:
            ctk.CTkLabel(formulaire, text=libelle).pack(anchor="w")
            entree = ctk.CTkEntry(formulaire, width=320)
            entree.pack(pady=(0, 10))
            champs.append(entree)

        erreur = ctk.CTkLabel(formulaire, text="", text_color="#a32030", wraplength=320)
        erreur.pack(fill="x")

        def valider(_evenement=None):
            message = ajouter(*(champ.get().strip() for champ in champs))
            if message:
                erreur.configure(text=message)
                return
            dialogue.destroy()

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
        try:
            if self.modifie:
                sauvegarder_livres(self.chemin, self.livres)
                self.modifie = False
            if self.utilisateurs_modifies:
                lignes = (
                    f"{utilisateur.nom}|{utilisateur.identifiant}|{utilisateur.emprunts}"
                    for utilisateur in self.utilisateurs
                )
                sauvegarder_lignes(self.chemin_utilisateurs, lignes)
                self.utilisateurs_modifies = False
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
