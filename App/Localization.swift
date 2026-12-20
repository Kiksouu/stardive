import Foundation

/// The language Stardive listens in. The interface follows the iPhone's language on its own
/// (fr.lproj); this setting only picks the speech recognizer's language.
enum SpeechLanguage: String, CaseIterable, Identifiable {
    case french = "fr-FR"
    case english = "en-US"

    var id: String { rawValue }

    var title: String {
        switch self {
        case .french: "Français"
        case .english: "English"
        }
    }

    /// The two-letter code Soniox takes as a language hint.
    var code: String { String(rawValue.prefix(2)) }

    var locale: Locale { Locale(identifier: rawValue) }

    /// French when the iPhone's first preferred language is French, otherwise English.
    static var deviceDefault: SpeechLanguage {
        Locale.preferredLanguages.first?.hasPrefix("fr") == true ? .french : .english
    }
}

/// The French (or other) text for an English status or message, when the app has one; the
/// English text unchanged otherwise. For strings built at run time, such as the Dynamic Island
/// labels, which SwiftUI cannot look up by themselves.
func tr(_ english: String) -> String {
    if english.hasPrefix("Opening ") {
        let app = String(english.dropFirst("Opening ".count))
        return String(format: NSLocalizedString("Opening %@", comment: "Dynamic Island: opening an app"), app)
    }
    return NSLocalizedString(english, comment: "")
}
