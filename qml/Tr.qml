pragma Singleton
import QtQuick

// Traducciones. Leer i18n.revision dentro de cada función hace que los textos
// se actualicen solos cuando cambia el idioma.
QtObject {
    function t(key, a0, a1) {
        var rev = i18n.revision
        var args = []
        if (a0 !== undefined) args.push(a0)
        if (a1 !== undefined) args.push(a1)
        return i18n.translate(key, args)
    }

    // plural: Tr.p("count.songs", 3)  ->  "3 canciones"
    function p(key, n) {
        var rev = i18n.revision
        return i18n.plural(key, n)
    }

    // un artista vacío se muestra como "Artista desconocido"
    function artist(raw) {
        var rev = i18n.revision
        if (raw === undefined || raw === null) return ""
        return raw === "" ? i18n.translate("unknown_artist", []) : raw
    }
}
