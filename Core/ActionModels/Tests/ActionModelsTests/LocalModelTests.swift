import XCTest
@testable import ActionModels

final class LocalModelTests: XCTestCase {
    func testEndpointFromTypedAddress() {
        let cases = [
            ("http://pc:11434", "http://pc:11434/v1/chat/completions"),
            ("http://pc:11434/", "http://pc:11434/v1/chat/completions"),
            ("http://pc:11434/v1", "http://pc:11434/v1/chat/completions"),
            ("http://pc:11434/v1/chat/completions", "http://pc:11434/v1/chat/completions"),
            ("pc.tail1234.ts.net:8434", "http://pc.tail1234.ts.net:8434/v1/chat/completions"),
            ("  https://box.example/v1/  ", "https://box.example/v1/chat/completions"),
        ]
        for (typed, expected) in cases {
            XCTAssertEqual(ChatCompletionsActionModel.localEndpoint(from: typed)?.absoluteString, expected, typed)
        }
    }

    func testRejectsAddressesThatAreNotHTTP() {
        for typed in ["", "   ", "ftp://pc:21", "http://"] {
            XCTAssertNil(ChatCompletionsActionModel.localEndpoint(from: typed), typed)
        }
    }

    func testLocalModelSendsTheModelNameAndNoRealKey() {
        let model = ChatCompletionsActionModel.local(endpoint: URL(string: "http://pc:11434/v1/chat/completions")!, model: "qwen3-vl:8b")
        XCTAssertEqual(model.name, "local: qwen3-vl:8b")
        XCTAssertEqual(model.configuration.model, "qwen3-vl:8b")
        XCTAssertEqual(model.configuration.apiKey, "local")
        XCTAssertTrue(model.configuration.sendsScreenshot)
    }
}
