import ActionModels
import Foundation
import Observation

/// An action model on the user's own computer (Ollama, LM Studio, llama.cpp), reached over the
/// local network or a private VPN such as Tailscale. When it is on, it replaces the OpenRouter
/// models, so no API key and no cloud account are needed for actions.
@MainActor @Observable
final class LocalModel {
    private let defaults: UserDefaults

    var enabled: Bool {
        didSet { defaults.set(enabled, forKey: "localEnabled") }
    }
    /// The server as typed, such as `http://my-pc.tail1234.ts.net:8434`.
    var address: String {
        didSet { defaults.set(address, forKey: "localAddress") }
    }
    var model: String {
        didSet { defaults.set(model, forKey: "localModel") }
    }
    /// Ask OpenRouter when the computer doesn't answer. Needs an OpenRouter key; off by default
    /// so screenshots never leave the user's devices unless they choose so.
    var cloudFallback: Bool {
        didSet { defaults.set(cloudFallback, forKey: "localCloudFallback") }
    }

    private(set) var available: [String] = []
    private(set) var checking = false
    private(set) var checkMessage: String?
    private(set) var checkSucceeded = false

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        enabled = defaults.bool(forKey: "localEnabled")
        address = defaults.string(forKey: "localAddress") ?? ""
        model = defaults.string(forKey: "localModel") ?? ""
        cloudFallback = defaults.bool(forKey: "localCloudFallback")
    }

    var endpoint: URL? { ChatCompletionsActionModel.localEndpoint(from: address) }

    var isReady: Bool { enabled && endpoint != nil && !model.trimmingCharacters(in: .whitespaces).isEmpty }

    var title: String { "Local · \(model.isEmpty ? tr("no model") : model)" }

    func actionModel() -> ChatCompletionsActionModel? {
        guard isReady, let endpoint else { return nil }
        return .local(endpoint: endpoint, model: model.trimmingCharacters(in: .whitespaces))
    }

    /// Lists the server's models (`GET …/v1/models`), which also proves the phone can reach it.
    func check() async {
        guard !checking else { return }
        guard let endpoint else {
            checkSucceeded = false
            checkMessage = tr("Enter an address such as http://my-pc.tail1234.ts.net:8434")
            return
        }
        checking = true
        checkMessage = nil
        defer { checking = false }
        let modelsURL = endpoint.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("models")
        let session = URLSession(configuration: .ephemeral)
        defer { session.invalidateAndCancel() }
        do {
            let (data, response) = try await session.data(for: URLRequest(url: modelsURL, timeoutInterval: 8))
            guard (response as? HTTPURLResponse)?.statusCode == 200,
                  let json = try JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let rows = json["data"] as? [[String: Any]] else {
                checkSucceeded = false
                checkMessage = tr("The computer answered, but not like an OpenAI-compatible server.")
                return
            }
            available = rows.compactMap { $0["id"] as? String }.sorted()
            if model.isEmpty, let first = available.first { model = first }
            checkSucceeded = true
            checkMessage = available.isEmpty
                ? tr("Connected, but the server has no models. Pull one first, e.g. ollama pull qwen3-vl:8b-instruct")
                : String(format: tr("Connected. %ld model(s) found."), available.count)
        } catch {
            checkSucceeded = false
            checkMessage = tr("Couldn’t reach the computer. Check that it is on, that Ollama runs, and that Tailscale is connected on both devices.")
        }
    }
}
