# Bibliothèque personnelle

Le projet comprend une interface graphique CustomTkinter et un programme en
ligne de commande. Les deux utilisent la même logique C++.

Exécute les commandes depuis le dossier `agent/` du dépôt.

## Git Bash sous Windows

Ces commandes utilisent Python 3.13 64 bits et Zig. Si Python est installé
ailleurs, adapte le chemin `python_exe`.

### Compiler et lancer l’interface graphique

```bash
python_root="$(cygpath -m "$LOCALAPPDATA")/Python/pythoncore-3.13-64"
python_exe="$python_root/python.exe"

"$python_exe" -m pip install customtkinter pybind11 ziglang
pybind_include="$("$python_exe" -c 'import pybind11; print(pybind11.get_include())')"

mkdir -p build
"$python_exe" -m ziglang c++ -std=c++17 -shared \
    -I "$pybind_include" -I "$python_root/include" \
    bindings.cpp library.cpp book.cpp user.cpp filemanager.cpp \
    "$python_root/libs/python313.lib" \
    -o build/bibliotheque_sauvegardes.pyd

export PYTHONPATH="$(cygpath -m "$PWD/build")"
"$python_exe" -c "import bibliotheque_sauvegardes; print('Module C++ chargé')"
"$python_exe" livres.py -d data
```

Utilise le même interpréteur Python pour compiler le module et lancer
l’interface.

### Compiler et lancer le programme en ligne de commande

Dans le même terminal Git Bash, avec Zig installé et `python_exe` défini
comme ci-dessus :

```bash
mkdir -p build
"$python_exe" -m ziglang c++ -std=c++17 \
    main.cpp library.cpp book.cpp user.cpp filemanager.cpp \
    -o build/bibliotheque.exe
./build/bibliotheque.exe -d data
```

## Devcontainer Linux

### Compiler et lancer l’interface graphique

CMake compile à la fois le module pybind11 et le programme en ligne de
commande. Pour ouvrir la fenêtre, le devcontainer doit avoir accès à
l’affichage graphique de ta machine.

```bash
python3 -m venv --system-site-packages build/.venv
source build/.venv/bin/activate
python -m pip install customtkinter

cmake -S . -B build -DBIBLIOTHEQUE_PYTHON=ON -DPython_EXECUTABLE="$VIRTUAL_ENV/bin/python"
cmake --build build

export PYTHONPATH="$PWD/build"
python -c "import bibliotheque_sauvegardes; print('Module C++ chargé')"
python livres.py -d data
```

### Compiler et lancer le programme en ligne de commande

Pour compiler uniquement le programme en ligne de commande :

```bash
cmake -S . -B build -DBIBLIOTHEQUE_PYTHON=OFF
cmake --build build
./build/bibliotheque -d data
```

Si tu as déjà compilé l’interface avec CMake, tu peux directement exécuter
`./build/bibliotheque -d data`.

## Données et sauvegardes

L’option `-d data` indique le dossier contenant `books.txt` et `users.txt`.
Au démarrage, `FileManager` charge ces fichiers dans l’instance de
`Library` partagée par les cinq écrans. Un emprunt ou un retour actualise le
catalogue et les statistiques pendant la session.

**Sauvegarder les données** écrit l’état courant dans les deux fichiers.
**Créer une sauvegarde** copie les fichiers déjà enregistrés vers des fichiers
`.backup`.
