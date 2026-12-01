#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <filesystem>
#include <stdexcept>

#include "filemanager.h"

namespace py = pybind11;

namespace {

template <typename T>
std::vector<T> copies(const std::vector<T*>& elements) {
    std::vector<T> resultats;
    resultats.reserve(elements.size());
    for (const T* element : elements) {
        resultats.push_back(*element);
    }
    return resultats;
}

}  // namespace

PYBIND11_MODULE(bibliotheque_sauvegardes, module) {
    py::class_<Book>(module, "Livre")
        .def(py::init<const std::string&, const std::string&, const std::string&>())
        .def_property_readonly("titre", &Book::getTitle)
        .def_property_readonly("auteur", &Book::getAuthor)
        .def_property_readonly("isbn", &Book::getISBN)
        .def_property_readonly("disponible", &Book::getAvailability)
        .def_property_readonly("emprunteur", &Book::getBorrowerId);

    py::class_<User>(module, "Utilisateur")
        .def(py::init<const std::string&, const std::string&>())
        .def_property_readonly("nom", &User::getName)
        .def_property_readonly("identifiant", &User::getUserId)
        .def_property_readonly("emprunts", &User::getBorrowedBooks);

    py::class_<Library>(module, "Library")
        .def(py::init<>())
        .def("addBook", &Library::addBook)
        .def("removeBook", &Library::removeBook)
        .def("getAllBooks", [](Library& bibliotheque) {
            return copies(bibliotheque.getAllBooks());
        })
        .def("getAvailableBooks", [](Library& bibliotheque) {
            return copies(bibliotheque.getAvailableBooks());
        })
        .def("addUser", &Library::addUser)
        .def("hasUser", [](Library& bibliotheque, const std::string& id) {
            return bibliotheque.findUserById(id) != nullptr;
        })
        .def("getAllUsers", [](Library& bibliotheque) {
            return copies(bibliotheque.getAllUsers());
        })
        .def("checkOutBook", &Library::checkOutBook)
        .def("returnBook", &Library::returnBook)
        .def("getTotalBooks", &Library::getTotalBooks)
        .def("getAvailableBookCount", &Library::getAvailableBookCount)
        .def("getCheckedOutBookCount", &Library::getCheckedOutBookCount);

    py::class_<FileManager>(module, "FileManager")
        .def(py::init<const std::string&, const std::string&>())
        .def("loadLibraryData", &FileManager::loadLibraryData)
        .def("saveLibraryData", &FileManager::saveLibraryData)
        .def("createBackup", [](FileManager& gestionnaire) {
            try {
                gestionnaire.createBackup();
            } catch (const std::filesystem::filesystem_error& erreur) {
                throw std::runtime_error(erreur.what());
            }
        });
        
}
