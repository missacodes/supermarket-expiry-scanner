// Plays the phone app from page/index.html and saves it frame by frame. Used by make_gif.py.
//     swift readme/record.swift page/index.html readme/story.json FOLDER
// The page's clock is moved by hand, so every frame is sharp and the speed is the same, however busy the computer is.
import AppKit
import WebKit

let page = URL(fileURLWithPath: CommandLine.arguments[1]), folder = URL(fileURLWithPath: CommandLine.arguments[3])
let story = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[2]))) as! [String: Any]
let wide = story["wide"] as! Int, high = story["high"] as! Int, beat = story["beat"] as! Int          // beat = milliseconds from one moving frame to the next

let byHand = """
(() => {
  let now = 0, id = 0; const waiting = new Map(), timers = new Map(), begun = new WeakMap();
  window.requestAnimationFrame = (f) => { waiting.set(++id, f); return id; };
  window.cancelAnimationFrame = (k) => waiting.delete(k);
  window.setTimeout = (f, ms = 0) => { timers.set(++id, [now + ms, f]); return id; };
  window.clearTimeout = (k) => timers.delete(k);
  window.tick = (ms) => {
    now += ms;
    document.getAnimations().forEach((a) => {
      if (!begun.has(a)) { begun.set(a, now); a.pause(); }
      const t = now - begun.get(a), end = a.effect.getComputedTiming().endTime;
      if (t < end) { a.currentTime = t; return; }
      if (a.playState !== "finished") { a.finish(); a.effect.target.dispatchEvent(new AnimationEvent("animationend", { bubbles: true })); }
    });
    [...timers].filter(([, [at]]) => at <= now).sort((x, y) => x[1][0] - y[1][0]).forEach(([k, [, f]]) => { timers.delete(k); f(); });
    const due = [...waiting.values()]; waiting.clear(); due.forEach((f) => f(now));
  };
  /* The recording is made at any hour, so the app is told it is a quarter past nine in the morning. */
  const Real = Date; window.Date = class extends Real { constructor(...a) { a.length ? super(...a) : super(2021, 10, 1, 9, 15); } };
  /* Leave only the phone on the page, in a dark frame, with its icons and always in light colours. */
  window.phoneOnly = () => {
    const icons = document.querySelector("body > svg"), phone = document.getElementById("phone"); document.documentElement.dataset.theme = "light";
    document.body.replaceChildren(icons, phone); document.documentElement.style.background = "transparent"; document.body.style.cssText = "margin:0;overflow:hidden;background:transparent";
    phone.style.cssText += ";--screen-height:834px;position:absolute;left:10px;top:10px;width:390px;overflow:hidden;border-radius:26px;outline:10px solid #0d1526";
  };
  window.ready = () => Promise.all([...document.images].map((i) => i.decode().catch(() => {})));
  /* A dot where a finger presses, beside the words so they can still be read. */
  window.finger = (what) => {
    document.getElementById("finger")?.remove(); if (!what) return;
    const it = document.querySelector(what); it.scrollIntoView({ block: "nearest" }); const at = it.getBoundingClientRect(), dot = document.createElement("div"); dot.id = "finger";
    dot.style.cssText = `position:fixed;z-index:9;left:${at.left + (at.width < 200 ? at.width - 10 : at.width * 0.86) - 22}px;top:${at.top + at.height * 0.6 - 22}px;width:44px;height:44px;border-radius:50%;background:rgba(13,21,38,.5);border:3px solid #fff;box-sizing:border-box`;
    document.body.append(dot);
  };
})();
"""

class Film: NSObject, WKNavigationDelegate {
    let view: WKWebView, window: NSWindow
    var frames: [[Any]] = []
    override init() {
        let set = WKWebViewConfiguration()
        set.userContentController.addUserScript(WKUserScript(source: byHand, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        view = WKWebView(frame: NSRect(x: 0, y: 0, width: wide, height: high), configuration: set)
        window = NSWindow(contentRect: NSRect(x: -6000, y: 0, width: wide, height: high), styleMask: .borderless, backing: .buffered, defer: false)
        super.init(); window.isOpaque = false; window.backgroundColor = .clear; view.setValue(false, forKey: "drawsBackground"); window.contentView = view; window.orderBack(nil); view.navigationDelegate = self
        view.loadFileURL(page, allowingReadAccessTo: page.deletingLastPathComponent())
    }
    func webView(_ v: WKWebView, didFinish n: WKNavigation!) { Task { @MainActor in do { try await play() } catch { print("STOPPED", error); exit(1) } } }

    @MainActor func run(_ js: String) async throws { _ = try await view.callAsyncJavaScript(js, arguments: [:], in: nil, contentWorld: .page) }

    /// Move the page's clock on, and save what it shows for that long.
    @MainActor func frame(_ ms: Int, stays: Int) async throws {
        try await run("tick(\(ms)); await ready()"); try await Task.sleep(nanoseconds: 20_000_000)
        let set = WKSnapshotConfiguration(); set.afterScreenUpdates = true; set.snapshotWidth = NSNumber(value: wide)
        let bits = NSBitmapImageRep(data: try await view.takeSnapshot(configuration: set).tiffRepresentation!)!, name = String(format: "%04d.png", frames.count)
        try bits.representation(using: .png, properties: [:])!.write(to: folder.appendingPathComponent(name)); frames.append([name, stays])
    }

    @MainActor func play() async throws {
        try await run("phoneOnly(); " + (story["start"] as! String)); try await Task.sleep(nanoseconds: 1_200_000_000)
        for step in story["steps"] as! [[String: Any]] {
            if let what = step["press"] as? String {                                   // the finger comes down, then the app answers
                try await run("finger(\(quoted(what)))"); try await frame(0, stays: 420)
                try await run("finger(); document.querySelector(\(quoted(what))).click()")
            }
            for _ in 0..<((step["play"] as? Int ?? 0) / beat) { try await frame(beat, stays: beat) }
            if let stays = step["stay"] as? Int { try await frame(beat, stays: stays) }
        }
        try JSONSerialization.data(withJSONObject: frames).write(to: folder.appendingPathComponent("frames.json")); print("\(frames.count) frames"); exit(0)
    }
    func quoted(_ s: String) -> String { String(data: try! JSONSerialization.data(withJSONObject: [s]), encoding: .utf8)! + "[0]" }
}

let app = NSApplication.shared; app.setActivationPolicy(.prohibited)
let film = Film(); app.run()
