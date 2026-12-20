import Foundation

public enum OpenRouterRouting: String, CaseIterable, Sendable {
    case recommended, ultrafast, latency, throughput, price
}

public enum ActionPreset: String, CaseIterable, Sendable {
    case deepSeek = "deepseek/deepseek-v4.1-flash-1214"
    case terra = "openai/gpt-6.1-terra"
    case gemini = "google/gemini-3.5-flash"
    case opus = "anthropic/claude-opus-5.5"
}

extension ChatCompletionsActionModel {
    /// How long inkling-2-small reasons before it answers. Reasoning always stays on: with it
    /// off, the model leaked its thinking into the answer.
    public enum InklingReasoning: String, Sendable {
        /// The endpoint's default effort. The most accurate setting measured.
        case standard
        /// `reasoning_effort` "low": about 300 ms faster, but in testing it often answered with
        /// no action or a mis-aimed point tap.
        case low
        /// `reasoning_effort` "minimal": faster still, and less reliable than `low`.
        case minimal
    }

    /// inkling-2-small on Cerebras, the primary when there is no OpenRouter key. `max_tokens` leaves room for about 1,000
    /// reasoning tokens plus the answer.
    public static func inkling(apiKey: String, reasoning: InklingReasoning = .standard) -> ChatCompletionsActionModel {
        var extraBody: [String: JSONValue] = ["max_tokens": 2000, "stream_options": ["include_usage": true]]
        if reasoning != .standard { extraBody["reasoning_effort"] = .string(reasoning.rawValue) }
        return ChatCompletionsActionModel(Configuration(
            endpoint: URL(string: "https://api.cerebras.ai/v1/chat/completions")!,
            apiKey: apiKey,
            model: "inkling-2-small",
            name: reasoning == .standard ? "inkling-2-small" : "inkling-2-small (\(reasoning.rawValue) reasoning)",
            extraBody: extraBody,
            timeout: 10
        ))
    }

    /// The OpenRouter endpoint every OpenRouter preset posts to.
    private static let openRouter = URL(string: "https://openrouter.ai/api/v1/chat/completions")!

    public static func geminiFlash(apiKey: String) -> ChatCompletionsActionModel {
        openRouterModel(id: ActionPreset.gemini.rawValue, apiKey: apiKey)
    }

    public static func opus(apiKey: String) -> ChatCompletionsActionModel {
        openRouterModel(id: ActionPreset.opus.rawValue, apiKey: apiKey)
    }

    /// DeepSeek V4.1 Flash (the December 14 build) through OpenRouter, the fast primary: about
    /// 0.3 to 0.5 s to its first action, with its default reasoning (some 30 tokens a look).
    ///
    /// Only the providers' fast tiers are used, quickest first; all three were equally accurate.
    /// The ordinary tiers of the same model run at a third of the speed, so a request is never
    /// routed to them: when all three fast tiers are down the request fails and the caller's
    /// fallback model answers.
    public static func deepSeekFlash(apiKey: String) -> ChatCompletionsActionModel {
        openRouterModel(id: ActionPreset.deepSeek.rawValue, apiKey: apiKey)
    }

    /// openai/gpt-6.1-terra on OpenAI's priority tier through OpenRouter: accurate, about 1.1 s
    /// to its first action. Falls back to OpenAI's ordinary tier when the priority one is down.
    public static func terraFast(apiKey: String) -> ChatCompletionsActionModel {
        openRouterModel(id: ActionPreset.terra.rawValue, apiKey: apiKey)
    }

    public static func openRouterModel(
        id: String, apiKey: String, routing: OpenRouterRouting? = nil,
        effort: String? = nil, providerTag: String? = nil
    ) -> ChatCompletionsActionModel {
        var config = Configuration(
            endpoint: openRouter, apiKey: apiKey, model: id,
            extraBody: ["max_tokens": 2000, "usage": ["include": true]]
        )
        switch ActionPreset(rawValue: id) {
        case .deepSeek:
            config.name = "deepseek-v4.1-flash"
            config.timeout = 8
            config.extraBody["provider"] = [
                "order": ["modal/fast", "fireworks/ultrafast", "particle-ai/us/fast"],
                "allow_fallbacks": false
            ]
        case .terra:
            config.name = "gpt-6.1-terra"
            config.timeout = 15
            config.extraBody["provider"] = ["order": ["openai/fast", "openai"], "allow_fallbacks": false]
        case .gemini:
            config.name = "gemini-3.5-flash"
            config.timeout = 15
            config.coordinates = .normalized1000
        case .opus:
            config.name = "claude-opus-5.5"
        case nil:
            if id.hasPrefix("google/gemini-") { config.coordinates = .normalized1000 }
        }
        // OpenRouter's explicit order supersedes sorting, so never send both.
        if let providerTag {
            config.extraBody["provider"] = ["order": [.string(providerTag)], "allow_fallbacks": false]
        } else if let routing, routing != .recommended || config.extraBody["provider"] == nil {
            let sort: String
            switch routing {
            case .ultrafast:
                config.extraBody["service_tier"] = "ultrafast"
                sort = "latency"
            case .recommended, .latency: sort = "latency"
            case .throughput, .price: sort = routing.rawValue
            }
            config.extraBody["provider"] = ["sort": .string(sort), "allow_fallbacks": true]
        }
        if let effort {
            config.extraBody["reasoning"] = ["effort": .string(effort)]
        }
        return ChatCompletionsActionModel(config)
    }

    /// A model served by the user's own computer through an OpenAI-compatible endpoint, such as
    /// Ollama (`http://<computer>:11434/v1/chat/completions`), LM Studio or llama.cpp's server.
    /// No key is needed; the bearer token is a placeholder those servers ignore. The timeout is
    /// generous because the first request after a while loads the model into memory.
    public static func local(endpoint: URL, model: String, timeout: TimeInterval = 60) -> ChatCompletionsActionModel {
        ChatCompletionsActionModel(Configuration(
            endpoint: endpoint,
            apiKey: "local",
            model: model,
            name: "local: \(model)",
            extraBody: ["max_tokens": 1000, "temperature": 0],
            timeout: timeout
        ))
    }

    /// The chat-completions URL for a server address typed by the user: `http://pc:11434`,
    /// `http://pc:11434/v1` and the full URL all give `http://pc:11434/v1/chat/completions`.
    /// A bare host gets `http://`. Nil when the text is not an http(s) address.
    public static func localEndpoint(from text: String) -> URL? {
        var value = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !value.isEmpty else { return nil }
        if !value.contains("://") { value = "http://" + value }
        while value.hasSuffix("/") { value.removeLast() }
        if value.hasSuffix("/chat/completions") {
            // Already complete.
        } else if value.hasSuffix("/v1") {
            value += "/chat/completions"
        } else {
            value += "/v1/chat/completions"
        }
        guard let url = URL(string: value), let scheme = url.scheme?.lowercased(),
              scheme == "http" || scheme == "https", url.host?.isEmpty == false else { return nil }
        return url
    }

    /// openai/gpt-6.1-terra on GMI Cloud: accurate, but takes about 3 to 5 seconds. Used only
    /// when there is no OpenRouter key.
    public static func terra(apiKey: String) -> ChatCompletionsActionModel {
        ChatCompletionsActionModel(Configuration(
            endpoint: URL(string: "https://api.gmi-serving.com/v1/chat/completions")!,
            apiKey: apiKey,
            model: "openai/gpt-6.1-terra",
            name: "gpt-6.1-terra",
            extraBody: ["stream_options": ["include_usage": true]]
        ))
    }

    /// google/gemini-3.5-flash-lite on GMI Cloud. It writes tap points as 0-1000 of the screen
    /// whatever the prompt says, so it is shown and read positions that way.
    public static func flashLite(apiKey: String) -> ChatCompletionsActionModel {
        ChatCompletionsActionModel(Configuration(
            endpoint: URL(string: "https://api.gmi-serving.com/v1/chat/completions")!,
            apiKey: apiKey,
            model: "google/gemini-3.5-flash-lite",
            name: "gemini-3.5-flash-lite",
            extraBody: ["stream_options": ["include_usage": true]],
            coordinates: .normalized1000
        ))
    }
}
