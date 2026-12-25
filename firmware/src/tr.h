#pragma once
// Sprache der Oberfläche: 0 = Deutsch, 1 = Englisch.
// Texte stehen paarweise im Code: TX("deutsch", "english").
// Gespeichert separat im Flash (Schlüssel "lang"), damit die Einstellungen
// bei einem Update nicht zurückgesetzt werden.
#include <stdint.h>

extern uint8_t gLang;
inline const char* TX(const char* de, const char* en) { return gLang ? en : de; }
void langSave();   // in storage.cpp (nicht in der PC-Simulation)
