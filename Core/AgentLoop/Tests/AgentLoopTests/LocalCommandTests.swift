import XCTest
@testable import AgentLoop

final class LocalCommandTests: XCTestCase {
    func testStopCommands() {
        for utterance in ["stop", "Stop.", "STOP!", "cancel", "Cancel that", "never mind", "Nevermind.", "stop it", "Okay, stop please", "stop stop stop"] {
            XCTAssertEqual(LocalCommand(utterance: utterance), .stop, utterance)
        }
    }

    func testNavigationCommands() {
        XCTAssertEqual(LocalCommand(utterance: "Go home."), .home)
        XCTAssertEqual(LocalCommand(utterance: "home"), .home)
        XCTAssertEqual(LocalCommand(utterance: "Please go home now"), .home)
        XCTAssertEqual(LocalCommand(utterance: "Scroll down."), .scrollDown)
        XCTAssertEqual(LocalCommand(utterance: "scroll up, please"), .scrollUp)
    }

    func testFrenchCommands() {
        for utterance in ["Arrête !", "arrête-toi", "Stoppe.", "Annule s'il te plaît", "laisse tomber", "Euh, arrête"] {
            XCTAssertEqual(LocalCommand(utterance: utterance), .stop, utterance)
        }
        XCTAssertEqual(LocalCommand(utterance: "Accueil."), .home)
        XCTAssertEqual(LocalCommand(utterance: "Écran d’accueil"), .home)
        XCTAssertEqual(LocalCommand(utterance: "Descends"), .scrollDown)
        XCTAssertEqual(LocalCommand(utterance: "Défile vers le bas s'il vous plaît"), .scrollDown)
        XCTAssertEqual(LocalCommand(utterance: "Remonte"), .scrollUp)
    }

    func testAFrenchCommandInsideALongerInstructionIsNotLocal() {
        for utterance in ["arrête le minuteur", "annule mon alarme de demain", "descends et touche Enregistrer",
                          "ouvre l'app Maison", "n'arrête pas"] {
            XCTAssertNil(LocalCommand(utterance: utterance), utterance)
        }
    }

    func testACommandInsideALongerInstructionIsNotLocal() {
        for utterance in ["stop the timer", "cancel my alarm for tomorrow", "scroll down and tap Save", "go home and open Maps",
                          "open the Home app", "don't stop", "go back", "back", "please", ""] {
            XCTAssertNil(LocalCommand(utterance: utterance), utterance)
        }
    }
}
