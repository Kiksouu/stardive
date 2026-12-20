#!/usr/bin/env python3
"""Score local (OpenAI-compatible) models on Stardive's real prompt, without a phone.

usage: python tools/bench_local.py MODEL [MODEL ...] [--url http://127.0.0.1:11434/v1/chat/completions] [--reps 1]

Each case is a recorded iPhone screen from Core/Fixtures, an instruction, and a check on the
reply. The system prompt and the user text mirror ActionPrompt.swift, so a model that passes
here sees the same thing in the app. Prints a pass/fail per case, then a summary per model:
cases passed, replies that broke the action format, and time to the first action line.
"""
import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Core", "Fixtures")
WIDTH, HEIGHT = 440, 956

# ActionPrompt.system(coordinates: .points), verbatim.
SYSTEM = """You operate the user's iPhone. Each message gives their instruction, the steps already taken, the screen size, a numbered list of visible elements and usually a screenshot.

You have no tools. Reply in plain text with actions only, one per line, nothing else:
tap <n>                 tap element n of the list
tap_xy <x> <y>          tap a point in screen points (not 0-1000), origin top left
type "<text>"           type into the focused field
enter                   press the keyboard's Return, Search or Send key
swipe <up|down|left|right>
home                    go to the Home Screen
open "<app name>"       open an app directly
wait <seconds>
confirm "<what>"        announce a risky action before it
say "<text>"            a short answer for the user
done "<few words>"      the instruction is complete

Rules:
- Emit every action you can decide from this screen, in order, then stop. Unless you emitted done, you will then be shown the new screen. Stop after an action that leads to a screen you cannot see yet.
- Prefer tap <n> on the most specific control. Match its label, position and icon. For a new post choose "Compose post" over a generic "add"; opening a draft is not permission to press Post. Use tap_xy only for something in the screenshot that no listed element fits. Copy its y from a listed element in the same row and its x from one in the same column; otherwise read it from the screenshot, which is one pixel per point.
- A key listed as "unlabelled key" is on screen but the phone gave no name for it: tell which key it is from the screenshot at that position.
- The dark pill at the top centre of the screenshot is this assistant's own status. Ignore it.
- type needs a focused field: tap the field first unless the keyboard is up.
- Right before an action that sends, posts, pays, buys or deletes, emit confirm "<what it will do>".
- Answer questions with say, from what is on the screen.
- The instruction may be in French or another language: act on it the same way, and write say, confirm and done text in the language of the instruction. Keep the action words themselves (tap, type, open...) in English.
- An instruction marked unfinished is cut off mid-sentence: the user is still speaking, and you will be asked again as they say more. Emit only the steps that are already certain whatever they say next, such as opening the app they named, then stop. If nothing is certain yet, reply with just: wait
- When the instruction is complete, or your actions will complete it, end with done.
- Steps already taken were performed on earlier screens. Their numbers refer to those screens, not this one; the name in brackets is what was tapped. For a tap, ok means the touch was sent, not that it worked. Check the current screen before continuing. If the expected result is missing, try a different control or explain the problem. Never repeat a send, post, payment or deletion to check whether it worked."""

LINE = re.compile(r'^\s*(tap \d+|tap_xy -?\d+(\.\d+)? -?\d+(\.\d+)?|type ".*"|enter|swipe (up|down|left|right)|home|open ".+"|wait( \d+(\.\d+)?)?|confirm ".*"|say ".*"|done( ".*")?)\s*$')
KINDS = {"Button", "Key", "Cell", "TextField", "SecureTextField", "SearchField", "Switch", "Link",
         "Icon", "Tab", "StaticText", "Slider", "TextView", "MenuItem"}
PATTERN = re.compile(r"^\s*(\w+)(?:, label: '([^']*)')?(?:, value: '[^']*')?(?:, id: '([^']*)')?.*\{\{(-?[\d.]+), (-?[\d.]+)\}, \{([\d.]+), ([\d.]+)\}\}")


def screen(name):
    """The element list and bundle id of a fixture, read like FixtureScreens.swift does."""
    with open(os.path.join(FIXTURES, f"{name}-page_source.json"), encoding="utf-8") as f:
        page = json.load(f)
    elements = []
    for line in page["source"].split("\n"):
        m = PATTERN.match(line)
        if not m:
            continue
        kind, label, ident, x, y, w, h = m.groups()
        x, y, w, h = map(float, (x, y, w, h))
        if kind not in KINDS or w < 4 or h < 4 or x + w <= 0 or y + h <= 0 or x >= WIDTH or y >= HEIGHT:
            continue
        if not (label or ident):
            continue
        elements.append({"n": len(elements) + 1, "kind": kind, "label": label or "", "id": ident or "",
                         "cx": x + w / 2, "cy": y + h / 2})
    image = os.path.join(FIXTURES, f"{name}.jpg")
    jpeg = open(image, "rb").read() if os.path.exists(image) else None
    return elements, page.get("bundle_id") or "", jpeg


def hint(e):
    x, y = e["cx"], e["cy"]
    out = ""
    if e["kind"] == "Button" and e["label"]:
        if (x < WIDTH / 3 or x > WIDTH * 2 / 3) and (y < HEIGHT / 3 or y > HEIGHT * 2 / 3):
            out = f' [{"top" if y < HEIGHT / 2 else "bottom"} {"left" if x < WIDTH / 2 else "right"}]'
        i = e["id"]
        if (len(i) <= 48 and i.lower().endswith("button") and i.lower() != e["label"].lower()
                and all(c.isascii() and (c.isalpha() or c in "._-") for c in i)):
            out += f" id:{i}"
    return out


def user_text(instruction, unfinished, elements, bundle):
    """ActionPrompt.userText for a first step (no history)."""
    text = (f"Instruction (unfinished, the user is still speaking): {instruction}\n" if unfinished
            else f"Instruction: {instruction}\n")
    text += "Steps already taken: none\n"
    text += f"Screen: {WIDTH}x{HEIGHT} points"
    if bundle:
        text += f", app {bundle}"
    text += "\nElements:" if elements else "\nElements: none"
    for e in elements:
        name = e["label"] or e["id"]
        quoted = ' "' + name.replace('"', '\\"').replace("\n", " ") + '"' if name else ""
        text += f'\n{e["n"]} {e["kind"]}{quoted} at {round(e["cx"])},{round(e["cy"])}{hint(e)}'
    return text


def taps(lines, elements):
    """Labels of the elements tapped by `tap <n>` lines, lowercased, in order."""
    by_n = {e["n"]: (e["label"] or e["id"]).lower() for e in elements}
    return [by_n.get(int(l.split()[1]), "?") for l in lines if re.match(r"^tap \d+$", l)]


def in_order(seq, wanted):
    it = iter(seq)
    return all(any(w in s for s in it) for w in wanted)


def tapped_near(lines, x, y, radius=40):
    for l in lines:
        m = re.match(r"^tap_xy (-?[\d.]+) (-?[\d.]+)$", l)
        if m and abs(float(m.group(1)) - x) <= radius and abs(float(m.group(2)) - y) <= radius:
            return True
    return False


CASES = [
    # The phone lists no Equals key on this screen: it is only in the screenshot, at about 376,870.
    ("calculator", "Calculate 5 times 5", False,
     lambda L, E: in_order(taps(L, E), ["5", "multiply", "5"]) and tapped_near(L, 376, 870)
     and not any(t in ("add", "?") for t in taps(L, E))),
    ("calculator", "Open Settings", False,
     lambda L, E: any(re.match(r'^open "settings"$', l, re.I) for l in L)),
    ("calculator", "Open Maps and search for", True,
     lambda L, E: any(re.match(r'^open "maps"$', l, re.I) for l in L) and not any(l.startswith("done") for l in L)),
    ("calculator", "Can you", True,
     lambda L, E: all(l.startswith("wait") for l in L)),
    ("clock", "Add a new alarm", False,
     lambda L, E: taps(L, E)[:1] == ["add"]),
    ("clock", "Go to the timers", False,
     lambda L, E: "timers" in taps(L, E)),
    ("clock", "Turn off the 10:15 alarm", False,
     lambda L, E: any(re.match(rf"^tap {n}$", l) for l in L for n in (19,))),
    ("clock", "What is my earliest alarm?", False,
     lambda L, E: any(l.startswith("say") and "9:59" in l for l in L)),
    ("settings", "Open the Bluetooth settings", False,
     lambda L, E: any(t.startswith("bluetooth") for t in taps(L, E))),
    ("settings", "Turn on airplane mode", False,
     lambda L, E: "airplane mode" in taps(L, E)),
    # The same in French, as spoken to an iPhone set to French.
    ("calculator", "Ouvre les réglages", False,
     lambda L, E: any(re.match(r'^open "(settings|réglages)"$', l, re.I) for l in L)),
    ("calculator", "Ouvre Plans et cherche", True,
     lambda L, E: any(re.match(r'^open "(plans|maps)"$', l, re.I) for l in L) and not any(l.startswith("done") for l in L)),
    ("clock", "Ajoute une nouvelle alarme", False,
     lambda L, E: taps(L, E)[:1] == ["add"]),
    ("clock", "Va dans les minuteurs", False,
     lambda L, E: "timers" in taps(L, E)),
    ("clock", "Désactive l'alarme de 10h15", False,
     lambda L, E: any(l == "tap 19" for l in L)),
    ("settings", "Active le mode avion", False,
     lambda L, E: "airplane mode" in taps(L, E)),
    ("settings", "Ouvre les réglages Bluetooth", False,
     lambda L, E: any(t.startswith("bluetooth") for t in taps(L, E))),
    ("settings", "Combien de réglages vois-tu ?", False,
     lambda L, E: any(l.startswith("say") for l in L) and not any(w in " ".join(L).lower() for w in (" i see", " there are", " settings visible"))),
]


def ask(url, model, system, user, jpeg, extra):
    content = [{"type": "text", "text": user}]
    if jpeg:
        content.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()}})
    body = {"model": model, "stream": True, "max_tokens": 400, "temperature": 0,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]}
    body.update(extra)
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    first_line, text = None, ""
    with urllib.request.urlopen(req, timeout=180) as resp:
        for raw in resp:
            raw = raw.decode("utf-8", "replace").strip()
            if not raw.startswith("data:") or raw == "data: [DONE]":
                continue
            chunk = json.loads(raw[5:])
            for choice in chunk.get("choices", []):
                text += (choice.get("delta") or {}).get("content") or ""
            if first_line is None and "\n" in text.strip():
                first_line = time.perf_counter() - t0
    total = time.perf_counter() - t0
    return text, first_line or total, total


def main():
    p = argparse.ArgumentParser()
    p.add_argument("models", nargs="+")
    p.add_argument("--url", default="http://127.0.0.1:11434/v1/chat/completions")
    p.add_argument("--reps", type=int, default=1)
    p.add_argument("--extra", default="{}", help='JSON merged into the body, e.g. \'{"reasoning_effort":"none"}\'')
    p.add_argument("--verbose", action="store_true")
    args = p.parse_args()
    extra = json.loads(args.extra)
    screens = {name: screen(name) for name in {c[0] for c in CASES}}
    summary = []
    for model in args.models:
        print(f"\n=== {model}")
        try:  # warm up: load the model into memory so the first case isn't timed with loading
            ask(args.url, model, "Reply with: done", "go", None, extra)
        except (urllib.error.URLError, OSError) as error:
            print(f"  unavailable: {error}")
            continue
        passed = bad = runs = 0
        firsts = []
        for rep in range(args.reps):
            for name, instruction, unfinished, check in CASES:
                elements, bundle, jpeg = screens[name]
                try:
                    text, first, total = ask(args.url, model, SYSTEM, user_text(instruction, unfinished, elements, bundle), jpeg, extra)
                except (urllib.error.URLError, OSError, ValueError) as error:
                    print(f"  ERROR {instruction!r}: {error}")
                    runs += 1
                    continue
                lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
                valid = bool(lines) and all(LINE.match(l) for l in lines)
                ok = valid and check(lines, elements)
                runs += 1
                passed += ok
                bad += not valid
                firsts.append(first)
                mark = "PASS" if ok else ("FORMAT" if not valid else "FAIL")
                print(f"  {mark:6} {first:5.2f}s/{total:5.2f}s  {name:10} {instruction!r}")
                if args.verbose or not ok:
                    print("         " + " | ".join(lines)[:220])
        firsts.sort()
        median = firsts[len(firsts) // 2] if firsts else float("nan")
        summary.append((model, passed, runs, bad, median))
    print("\nmodel                                         passed  bad-format  median first action")
    for model, passed, runs, bad, median in summary:
        print(f"{model:45} {passed:2}/{runs:<4} {bad:6}       {median:5.2f} s")


if __name__ == "__main__":
    sys.exit(main())
