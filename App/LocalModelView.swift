import SwiftUI

/// Settings → Local AI: run actions on the user's own computer instead of OpenRouter.
struct LocalModelRow: View {
    @EnvironmentObject private var session: SessionController

    var body: some View {
        let local = session.localModel
        NavigationLink {
            LocalModelEditor(local: local)
        } label: {
            HStack(spacing: 12) {
                Image(systemName: "desktopcomputer")
                    .font(.body.weight(.medium))
                    .foregroundStyle(.white)
                    .frame(width: 34, height: 34)
                    .background(Color.teal, in: .rect(cornerRadius: 9))
                VStack(alignment: .leading, spacing: 3) {
                    Text("Local AI")
                    Text(local.enabled ? local.title : tr("Run actions on your own computer"))
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .lineLimit(1)
                }
                Spacer()
                Text(local.enabled ? tr("On") : tr("Off")).foregroundStyle(local.enabled ? .green : .secondary)
            }
            .padding(.vertical, 5)
        }
        .accessibilityIdentifier("local-ai")
    }
}

private struct LocalModelEditor: View {
    @Bindable var local: LocalModel
    @EnvironmentObject private var session: SessionController
    @State private var testing = false

    var body: some View {
        Form {
            Section {
                Toggle("Use Local AI for actions", isOn: $local.enabled)
                    .accessibilityIdentifier("local-enabled")
            } footer: {
                Text("Screenshots and your instructions go only to your computer. No API key or account is needed.")
            }

            Section {
                TextField("http://my-pc.tail1234.ts.net:8434", text: $local.address)
                    .keyboardType(.URL)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .accessibilityIdentifier("local-address")
                    .onSubmit { testing = true }
                Button {
                    testing = true
                } label: {
                    HStack {
                        Label("Test Connection", systemImage: "network")
                        Spacer()
                        if local.checking { ProgressView() }
                    }
                }
                .disabled(local.checking || local.address.isEmpty)
                .accessibilityIdentifier("local-test")
                if let message = local.checkMessage {
                    Label(message, systemImage: local.checkSucceeded ? "checkmark.circle.fill" : "exclamationmark.triangle.fill")
                        .foregroundStyle(local.checkSucceeded ? Color.green : Color.orange)
                        .font(.subheadline)
                }
            } header: {
                Text("Computer")
            } footer: {
                Text("The address of Ollama, LM Studio or another OpenAI-compatible server. With Tailscale, use the computer’s name from the Tailscale app.")
            }

            Section {
                if local.available.isEmpty {
                    TextField("qwen3-vl:8b-instruct", text: $local.model)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .accessibilityIdentifier("local-model")
                } else {
                    Picker("Model", selection: $local.model) {
                        if !local.available.contains(local.model) {
                            Text(local.model.isEmpty ? "Choose…" : local.model).tag(local.model)
                        }
                        ForEach(local.available, id: \.self) { Text($0).tag($0) }
                    }
                    .accessibilityIdentifier("local-model")
                }
            } header: {
                Text("Model")
            } footer: {
                Text("It must read images. Test Connection lists the models on the computer.")
            }

            Section {
                Toggle("Use OpenRouter if the computer fails", isOn: $local.cloudFallback)
                    .disabled(SecretStore.get(.openrouter) == nil)
            } footer: {
                Text(tr(SecretStore.get(.openrouter) == nil
                     ? "Needs an OpenRouter key. Without one, a failed request stops the task."
                     : "When on, a screenshot can go to OpenRouter after a failure on the computer."))
            }
        }
        .disabled(!session.canConfigure)
        .navigationTitle("Local AI")
        .onChange(of: local.enabled) { session.settingsDidChange() }
        .task(id: testing) {
            guard testing else { return }
            await local.check()
            testing = false
        }
    }
}
