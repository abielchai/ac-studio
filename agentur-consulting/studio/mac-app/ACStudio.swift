// AC Studio als Mac-App: eigenes Fenster mit dem lokalen AC Studio (http://localhost:<port>), eigenes Icon im Dock.
// Läuft der Server nicht, startet die App den LaunchAgent (de.agentur-consulting.studio) und wartet, bis er antwortet.
// Bauen: baue_app.sh (swiftc, kein Xcode-Projekt nötig).
// Direkt eine Seite öffnen (Abiel 06.12.): open "acstudio://abnahme/<video-id>" -> http://localhost:<port>/#/abnahme/<video-id> im App-Fenster.
// Steuerkanal (Abiel 06.12., „agent-native“): die Seite holt Claudes Befehle vom Server (/api/steuer) und reicht, was nur die App kann,
// über window.webkit.messageHandlers.ac herein: {"art":"nach_vorn"} und {"art":"bild","nr":n,"pfad":"…/steuer/bild-<n>.png"} (Fensterbild).
import Cocoa
import WebKit

let LABEL = "de.agentur-consulting.studio"

func studioPort() -> Int {
    let pfad = (ProcessInfo.processInfo.environment["AC_EINSTELLUNGEN"] ?? "~/.config/agentur-consulting/einstellungen.json")
    let url = URL(fileURLWithPath: (pfad as NSString).expandingTildeInPath)
    if let d = try? Data(contentsOf: url), let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any],
       let p = j["studio_port"] as? Int { return p }
    return 8800
}

class App: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, NSWindowDelegate, WKScriptMessageHandler {
    var fenster: NSWindow!
    var web: WKWebView!
    let basis = URL(string: "http://localhost:\(studioPort())/")!
    var versuche = 0
    var wach: NSObjectProtocol?                          // hält App Nap fern
    var wunsch: URL?                                      // Seite aus einem acstudio://-Link, wird beim nächsten Laden geöffnet

    func applicationDidFinishLaunching(_ n: Notification) {
        menue()
        let conf = WKWebViewConfiguration()
        conf.mediaTypesRequiringUserActionForPlayback = []
        conf.preferences.isElementFullscreenEnabled = true
        conf.websiteDataStore = .default()
        conf.userContentController.add(self, name: "ac")
        // Steuerkanal muss auch laufen, wenn das Fenster verdeckt ist (Abiel arbeitet im Vollbild-Space): WebKit nicht drosseln, kein App Nap
        if #available(macOS 14.0, *) { conf.preferences.inactiveSchedulingPolicy = .none }
        wach = ProcessInfo.processInfo.beginActivity(options: [.userInitiatedAllowingIdleSystemSleep], reason: "AC Studio Steuerkanal")
        URLCache.shared.removeAllCachedResponses()
        web = WKWebView(frame: .zero, configuration: conf)
        web.navigationDelegate = self
        web.uiDelegate = self
        web.allowsBackForwardNavigationGestures = true
        web.setValue(false, forKey: "drawsBackground")       // kein weißes Aufblitzen beim Laden

        fenster = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1480, height: 940),
                           styleMask: [.titled, .closable, .miniaturizable, .resizable],
                           backing: .buffered, defer: false)
        fenster.title = "AC Studio"
        fenster.titlebarAppearsTransparent = true
        fenster.backgroundColor = .black
        fenster.appearance = NSAppearance(named: .darkAqua)
        fenster.contentView = web
        fenster.delegate = self
        fenster.center()
        fenster.setFrameAutosaveName("ACStudioFenster")
        fenster.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        laden()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ s: NSApplication) -> Bool { true }

    // Beim Beenden am Steuerkanal abmelden, damit Claude sofort weiß, dass die App zu ist (pagehide kommt hier nicht)
    var beendet = false
    func applicationShouldTerminate(_ s: NSApplication) -> NSApplication.TerminateReply {
        guard let web = web else { return .terminateNow }
        let fertig = { if !self.beendet { self.beendet = true; NSApp.reply(toApplicationShouldTerminate: true) } }
        web.evaluateJavaScript("window.__acAbmelden && window.__acAbmelden()") { _, _ in DispatchQueue.main.asyncAfter(deadline: .now() + 0.2, execute: fertig) }
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.0, execute: fertig)
        return .terminateLater
    }

    // Immer aktuell: beim Zurückkommen in die App sofort fragen, ob das Studio einen neuen Stand hat (die Seite lädt dann selbst neu)
    func applicationDidBecomeActive(_ n: Notification) {
        web?.evaluateJavaScript("window.__acPruefen && window.__acPruefen()", completionHandler: nil)
    }

    // Seite nicht ladbar (z. B. Server startet gerade neu): erneut versuchen statt leeres Fenster
    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) {
        if (e as NSError).code == NSURLErrorCancelled { return }
        versuche = 0
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.laden() }
    }

    // WebKit-Prozess abgestürzt: neu laden
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { w.reload() }

    // Server erreichbar? Sonst LaunchAgent anstoßen und warten.
    func laden() {
        var anfrage = URLRequest(url: basis.appendingPathComponent("api/status"))
        anfrage.timeoutInterval = 1.5
        URLSession.shared.dataTask(with: anfrage) { _, antwort, _ in
            DispatchQueue.main.async {
                if (antwort as? HTTPURLResponse)?.statusCode == 200 {
                    let ziel = self.wunsch ?? ((self.web.url?.host == "localhost") ? self.web.url! : self.basis)   // Link-Wunsch, sonst Seite und Unterseite behalten
                    self.wunsch = nil
                    self.web.load(URLRequest(url: ziel, cachePolicy: .reloadIgnoringLocalCacheData))
                } else {
                    if self.versuche == 0 { self.starteServer(); self.warteSeite() }
                    self.versuche += 1
                    if self.versuche < 40 {
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.75) { self.laden() }
                    } else {
                        self.web.loadHTMLString(self.seite("AC Studio startet nicht",
                            "Der Server auf \(self.basis.absoluteString) antwortet nicht. Log: ~/Agentur Consulting/AC Studio/cache/server.log<br>Mit ⌘R erneut versuchen."), baseURL: nil)
                    }
                }
            }
        }.resume()
    }

    // acstudio://<seite>[/<unterseite>] -> dieselbe Seite in der App mit Seitenleiste (http://localhost:<port>/#/<seite>/<unterseite>),
    // z. B. acstudio://abnahme/<video-id>; funktioniert auch, wenn die App über den Link erst startet
    func application(_ s: NSApplication, open urls: [URL]) {
        guard let u = urls.first(where: { $0.scheme == "acstudio" }) else { return }
        let teile = ([u.host ?? ""] + u.pathComponents.filter { $0 != "/" }).filter { !$0.isEmpty }
        guard var k = URLComponents(url: basis, resolvingAgainstBaseURL: false) else { return }
        k.fragment = "/" + teile.joined(separator: "/")
        guard let ziel = k.url else { return }
        wunsch = ziel
        if web != nil { versuche = 0; laden(); fenster.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true) }
    }

    // Nachrichten der Seite (nur vom lokalen Studio)
    func userContentController(_ u: WKUserContentController, didReceive m: WKScriptMessage) {
        let host = m.frameInfo.securityOrigin.host
        guard host == "localhost" || host == "127.0.0.1", let d = m.body as? [String: Any], let art = d["art"] as? String else { return }
        if art == "nach_vorn" { nachVorn() }
        if art == "bild", let nr = d["nr"] as? Int, let pfad = d["pfad"] as? String { bild(nr, pfad, (d["breite"] as? Int) ?? 1600) }
    }

    func nachVorn() {
        if fenster.isMiniaturized { fenster.deminiaturize(nil) }
        fenster.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    func fertig(_ nr: Int, _ ok: Bool, _ ergebnis: [String: Any]) {
        guard let d = try? JSONSerialization.data(withJSONObject: ergebnis), let j = String(data: d, encoding: .utf8) else { return }
        web.evaluateJavaScript("window.__acSteuerFertig && window.__acSteuerFertig(\(nr), \(ok), \(j))", completionHandler: nil)
    }

    // Bild des Fensterinhalts als PNG (höchstens `breite` Pixel breit), nur in den Steuer-Ordner des Studios
    func bild(_ nr: Int, _ pfad: String, _ breite: Int) {
        let url = URL(fileURLWithPath: pfad)
        guard url.lastPathComponent.range(of: "^bild-[0-9]+\\.png$", options: .regularExpression) != nil,
              url.deletingLastPathComponent().lastPathComponent == "steuer" else { fertig(nr, false, ["fehler": "Pfad nicht erlaubt"]); return }
        web.takeSnapshot(with: nil) { bild, fehler in
            guard let bild = bild, let cg = bild.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
                self.fertig(nr, false, ["fehler": fehler?.localizedDescription ?? "kein Bild"]); return }
            let b = min(breite, cg.width), h = Int(Double(cg.height) * Double(b) / Double(cg.width))
            guard let ctx = CGContext(data: nil, width: b, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                                      space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return }
            ctx.interpolationQuality = .high
            ctx.draw(cg, in: CGRect(x: 0, y: 0, width: b, height: h))
            guard let klein = ctx.makeImage(), let png = NSBitmapImageRep(cgImage: klein).representation(using: .png, properties: [:]) else {
                self.fertig(nr, false, ["fehler": "PNG"]); return }
            do { try png.write(to: url); self.fertig(nr, true, ["pfad": pfad, "breite": b, "hoehe": h]) }
            catch { self.fertig(nr, false, ["fehler": error.localizedDescription]) }
        }
    }

    func starteServer() {
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/bin/launchctl")
        p.arguments = ["kickstart", "gui/\(getuid())/\(LABEL)"]
        try? p.run()
    }

    func warteSeite() { web.loadHTMLString(seite("AC Studio startet …", "Einen Moment."), baseURL: nil) }

    func seite(_ titel: String, _ text: String) -> String {
        "<html><body style='background:#000;color:#f5f5f7;font:15px -apple-system;display:flex;align-items:center;justify-content:center;height:100vh;margin:0'>" +
        "<div style='text-align:center'><div style='font-size:22px;font-weight:600;margin-bottom:8px'>\(titel)</div><div style='color:#8e8e93'>\(text)</div></div></body></html>"
    }

    // Links nach außen (Quellen, Drive …) im normalen Browser öffnen
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        if let u = a.request.url, let h = u.host, h != "localhost" && h != "127.0.0.1", a.navigationType == .linkActivated {
            NSWorkspace.shared.open(u); decisionHandler(.cancel); return
        }
        decisionHandler(.allow)
    }

    func webView(_ w: WKWebView, createWebViewWith c: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures f: WKWindowFeatures) -> WKWebView? {
        if let u = a.request.url {
            if u.host == "localhost" || u.host == "127.0.0.1" { w.load(URLRequest(url: u)) } else { NSWorkspace.shared.open(u) }
        }
        return nil
    }

    // alert / confirm / prompt der Seiten (z. B. „Neuer Kontext …“ bei den B-Rolls)
    func webView(_ w: WKWebView, runJavaScriptAlertPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let a = NSAlert(); a.messageText = m; a.addButton(withTitle: "OK"); a.beginSheetModal(for: fenster) { _ in completionHandler() }
    }

    func webView(_ w: WKWebView, runJavaScriptConfirmPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let a = NSAlert(); a.messageText = m; a.addButton(withTitle: "OK"); a.addButton(withTitle: "Abbrechen")
        a.beginSheetModal(for: fenster) { r in completionHandler(r == .alertFirstButtonReturn) }
    }

    func webView(_ w: WKWebView, runJavaScriptTextInputPanelWithPrompt p: String, defaultText d: String?, initiatedByFrame f: WKFrameInfo, completionHandler: @escaping (String?) -> Void) {
        let a = NSAlert(); a.messageText = p; a.addButton(withTitle: "OK"); a.addButton(withTitle: "Abbrechen")
        let feld = NSTextField(frame: NSRect(x: 0, y: 0, width: 320, height: 24)); feld.stringValue = d ?? ""
        a.accessoryView = feld
        a.beginSheetModal(for: fenster) { r in completionHandler(r == .alertFirstButtonReturn ? feld.stringValue : nil) }
        a.window.initialFirstResponder = feld
    }

    func webView(_ w: WKWebView, runOpenPanelWith p: WKOpenPanelParameters, initiatedByFrame f: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let o = NSOpenPanel(); o.allowsMultipleSelection = p.allowsMultipleSelection; o.canChooseDirectories = p.allowsDirectories
        o.beginSheetModal(for: fenster) { r in completionHandler(r == .OK ? o.urls : nil) }
    }

    @objc func neuLaden() { versuche = 0; if web.url?.host == "localhost" { web.reload() } else { laden() } }
    @objc func start() { web.load(URLRequest(url: basis)) }
    @objc func imBrowser() { NSWorkspace.shared.open(web.url?.host == "localhost" ? web.url! : basis) }
    @objc func zurueck() { web.goBack() }
    @objc func vor() { web.goForward() }

    func menue() {
        let leiste = NSMenu()
        func punkt(_ m: NSMenu, _ t: String, _ s: Selector?, _ k: String, _ mod: NSEvent.ModifierFlags = .command) {
            let i = NSMenuItem(title: t, action: s, keyEquivalent: k); i.keyEquivalentModifierMask = mod; m.addItem(i)
        }
        let app = NSMenu(); punkt(app, "Über AC Studio", #selector(NSApplication.orderFrontStandardAboutPanel(_:)), "")
        app.addItem(.separator()); punkt(app, "AC Studio ausblenden", #selector(NSApplication.hide(_:)), "h")
        punkt(app, "AC Studio beenden", #selector(NSApplication.terminate(_:)), "q")
        let bearbeiten = NSMenu(title: "Bearbeiten")
        punkt(bearbeiten, "Widerrufen", Selector(("undo:")), "z"); punkt(bearbeiten, "Wiederholen", Selector(("redo:")), "z", [.command, .shift])
        bearbeiten.addItem(.separator())
        punkt(bearbeiten, "Ausschneiden", #selector(NSText.cut(_:)), "x"); punkt(bearbeiten, "Kopieren", #selector(NSText.copy(_:)), "c")
        punkt(bearbeiten, "Einsetzen", #selector(NSText.paste(_:)), "v"); punkt(bearbeiten, "Alles auswählen", #selector(NSText.selectAll(_:)), "a")
        let ansicht = NSMenu(title: "Ansicht")
        punkt(ansicht, "Neu laden", #selector(neuLaden), "r"); punkt(ansicht, "Übersicht", #selector(start), "1")
        punkt(ansicht, "Zurück", #selector(zurueck), "["); punkt(ansicht, "Vor", #selector(vor), "]")
        ansicht.addItem(.separator()); punkt(ansicht, "Im Browser öffnen", #selector(imBrowser), "b", [.command, .shift])
        punkt(ansicht, "Vollbild", #selector(NSWindow.toggleFullScreen(_:)), "f", [.command, .control])
        let fenstermenue = NSMenu(title: "Fenster")
        punkt(fenstermenue, "Im Dock ablegen", #selector(NSWindow.performMiniaturize(_:)), "m")
        punkt(fenstermenue, "Schließen", #selector(NSWindow.performClose(_:)), "w")
        for (t, m) in [("AC Studio", app), ("Bearbeiten", bearbeiten), ("Ansicht", ansicht), ("Fenster", fenstermenue)] {
            let i = NSMenuItem(title: t, action: nil, keyEquivalent: ""); i.submenu = m; leiste.addItem(i)
        }
        NSApp.mainMenu = leiste
        NSApp.windowsMenu = fenstermenue
    }
}

let app = NSApplication.shared
let delegate = App()
app.delegate = delegate
app.setActivationPolicy(.regular)
app.run()
