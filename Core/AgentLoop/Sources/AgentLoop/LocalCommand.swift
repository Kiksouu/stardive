import Foundation

/// An utterance the loop acts on itself, at once, without asking the model.
///
/// A command is recognised only when it is the whole utterance after normalising: case and
/// punctuation are ignored, filler words ("please", "okay", "now", "just", "um", "uh") are
/// dropped and an immediately repeated word counts once, so "Stop!", "please stop" and
/// "stop stop stop" all stop. French works the same way, accents ignored: "Arrête !", "accueil",
/// "descends". A longer instruction that merely contains a command, such as
/// "stop the timer" or "scroll down and tap Save", goes to the model.
///
/// "Go back" is deliberately absent: iOS has no universal back, so the model handles it.
enum LocalCommand: Equatable {
    /// Halt the current task and any countdown.
    case stop
    /// Press Home.
    case home
    /// Reveal content further down the page.
    case scrollDown
    /// Reveal content further up the page.
    case scrollUp

    init?(utterance: String) {
        switch Self.normalised(utterance) {
        case "stop", "stop it", "cancel", "cancel it", "cancel that", "never mind", "nevermind",
             // French
             "arrete", "arretes", "arrete toi", "arrete tout", "stoppe", "annule", "annuler",
             "laisse tomber", "cest bon", "pause":
            self = .stop
        case "home", "go home",
             "accueil", "ecran daccueil", "retour accueil", "retour a laccueil", "va a laccueil":
            self = .home
        case "scroll down",
             "descends", "descend", "defile vers le bas", "fais defiler vers le bas", "scrolle vers le bas", "vers le bas":
            self = .scrollDown
        case "scroll up",
             "monte", "remonte", "defile vers le haut", "fais defiler vers le haut", "scrolle vers le haut", "vers le haut":
            self = .scrollUp
        default:
            return nil
        }
    }

    private static let filler: Set<String> = [
        "please", "ok", "okay", "now", "just", "um", "uh",
        // French, without accents or apostrophes: "s'il te plaît", "euh", "bon", "maintenant"
        "sil", "te", "vous", "plait", "euh", "bon", "maintenant", "daccord",
    ]

    /// Lower-case words joined by single spaces, without punctuation, filler or stutters.
    static func normalised(_ utterance: String) -> String {
        var words: [String] = []
        let spoken = utterance.lowercased()
            .folding(options: .diacriticInsensitive, locale: Locale(identifier: "fr"))
            .replacingOccurrences(of: "'", with: "")
            .replacingOccurrences(of: "\u{2019}", with: "")
            .split(whereSeparator: { !$0.isLetter && !$0.isNumber })
        for word in spoken.map(String.init) where !filler.contains(word) && word != words.last {
            words.append(word)
        }
        return words.joined(separator: " ")
    }
}
