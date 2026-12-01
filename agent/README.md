# Construire le projet
Vous pouvez utiliser un dev container de base C++ de VScode.
Le projet utilise cmake, pensez à l'inclure dans votre dev container.

Voici les lignes de commandes pour compiler le projet:
```
$ mkdir build
$ cd build
$ cmake ..
$ make
```

# Répertoire data

Il contient 2 fichiers `books.txt`et `users.txt` que vous pouvez utilisez pour tester votre code.
Pour ca il suffit de donner chemin vers le repertoire data avec l'application `bibliotheque -d <chemin verrs data>`

## Interface graphique

Dans le devcontainer, depuis `agent/` et avec CustomTkinter installé dans ton
environnement Python, compile le module qui relie l’interface à `Library` et à `FileManager` :

```bash
cmake -S . -B build -DBIBLIOTHEQUE_PYTHON=ON -DPython_EXECUTABLE="$(command -v python3)"
cmake --build build
PYTHONPATH="$PWD/build" python3 livres.py -d data
```

**Sauvegarder les données** écrit l’état courant dans `books.txt` et
`users.txt`. **Créer une sauvegarde** copie les fichiers déjà enregistrés vers
les fichiers `.backup`, selon les mêmes règles que le menu C++.

Au démarrage, `FileManager` charge les deux fichiers dans une instance de
`Library` partagée par les cinq écrans. Un emprunt ou un retour actualise le
catalogue et les statistiques pendant la session. Le bouton **Sauvegarder les
données** enregistre cette même instance.
