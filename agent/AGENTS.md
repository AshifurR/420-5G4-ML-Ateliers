# AGENTS.md

Projet C++17 « bibliothèque » (CMake, cible `bibliotheque`) : application CLI de gestion de livres et d'utilisateurs. Les menus, messages et erreurs sont en français — conserver cette langue.

Aucun test, linter, CI ni manifeste racine : ne pas en chercher.

## Compilation et exécution

Depuis `agent/` :

```bash
cmake -S . -B build
cmake --build build
./build/bibliotheque -d data
```

- Utiliser le devcontainer (`agent/.devcontainer`). Le projet est configuré pour Linux/GCC : `-Wall -Wextra -Wpedantic`, `make` et `system("cls || clear")`. Un build MSVC natif sous Windows n'est pas prévu.
- `file(GLOB SOURCES "*.cpp")` : après ajout/suppression d'un `.cpp`, relancer `cmake -S . -B build`, sinon le fichier n'est pas compilé.
- `-d` / `--data-dir` est optionnel dans le code mais requis en pratique : sans lui, les chemins de fichiers sont vides et la sauvegarde échoue. Le README contient une coquille (`<chemin verrs data>`) ; les vrais drapeaux sont `--data-dir` et `-d`.

## Format des données

Fichiers texte, un enregistrement par ligne, champs séparés par `|` :

- `data/books.txt` : `titre|auteur|isbn|1|0|borrowerId` — `1` = disponible, `0` = emprunté.
- `data/users.txt` : `nom|userId|isbn1,isbn2` — le troisième champ est une liste d'ISBN empruntés séparés par des virgules.

Les modifications restent en mémoire : l'écriture disque n'a lieu qu'à l'option 12 du menu ou à la sortie (option 0).

## Architecture

- `main.cpp` : boucle de menu et parsing des arguments ; toute la logique métier est déléguée.
- `Library` (`library.*`) : possède les `Book` et `User` via `unique_ptr`. Les getters renvoient des pointeurs bruts valides jusqu'à la prochaine mutation de la collection.
- `FileManager` (`filemanager.*`) : chargement/sauvegarde et copie de secours (`.backup`).
- `Book` / `User` (`book.*`, `user.*`) : modèle et sérialisation `toFileFormat` / `fromFileFormat`.

## Conventions

- Messages de commit avec préfixe entre crochets : `[FEAT]`, `[REMISE]`, `[SAUVEGARDE]`.
- `.gitignore` à la racine n'exclut que `analyse_image/data`.
