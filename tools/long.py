"""George Edos long-form tutorials (owner 2026-12-02: 5 Amazon Ergo tutorial long-forms, 1 tonight, 1 the next day...).
Writes ~30 scenes (6 chapters) in the same kit/schema as the Shorts, only from tools/ergo_facts.json, fact-checks every chapter,
voices it (tts.py, free voice fallback), registers the composition.
  python tools/long.py prepare <ep> <plan#>      -> episodes/<ep>/script.json + narration + Root.tsx
  python tools/long.py publish <ep> <iso-slot>   -> out/<ep>.mp4 to the George Edos brand, private + publishAt"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import daily  # noqa: E402  (chat, factcheck, register, voice, call, put_file, description, FREE, ROOT, SCHEMA)

F = json.load(open(os.path.join(daily.TOOLS, "ergo_facts.json"), encoding="utf-8"))
PLANS = [
 {"title": "Amazon Ergo Explained: What It Is and How to Use It", "facts": F["base"] + F["bedrock"][:4] + F["benchmarks"][:1],
  "chapters": ["What Amazon just released and why open-weight matters", "The specs that matter (size, context, text-only)", "Where you can use it today",
               "What it costs on Bedrock", "Your first call: the model ID people get wrong", "Who should try it and how to start"]},
 {"title": "Call Amazon Ergo on Bedrock With Python (Step by Step)", "facts": F["base"][:6] + F["bedrock"] + [F["base"][9]],
  "chapters": ["What you need before you start", "Pick the right model ID (cross-Region profiles)", "The Converse call in Python",
               "Read the answer: skip the reasoning block", "Common errors and fixes", "Next steps: other APIs and AgentCore"]},
 {"title": "Use Amazon Ergo for Coding: Claude Code, Codex and Kiro", "facts": F["base"] + F["benchmarks"][:5],
  "chapters": ["Why a coding-focused open model matters", "Which tools it works with", "How good is it at code (Amazon's numbers)",
               "Work with it the right way: test-and-verify loops", "Text-only: what it can't see", "When to pick it over a closed model"]},
 {"title": "Can You Run Amazon Ergo Locally? Weights, Hardware and vLLM", "facts": F["base"] + [F["benchmarks"][6]],
  "chapters": ["What open weights actually give you", "How big the download really is", "Serving it: vLLM and SGLang",
               "Why most people should start on Bedrock", "Privacy: keeping your data in your own account", "A realistic plan to try it"]},
 {"title": "Amazon Ergo vs Claude vs Kimi: Which Should You Use?", "facts": F["base"][6:] + F["benchmarks"] + [F["base"][9]],
  "chapters": ["The three options in one minute", "Coding benchmarks, read honestly", "Speed and cost per task", "Where closed models still win",
               "Data and privacy", "My pick for each kind of user"]},
]

LONG_STYLE = daily.STYLE.replace("You write 40-second faceless YouTube Shorts tutorials", "You write ONE CHAPTER of a 9-minute faceless YouTube tutorial") \
    .replace("Structure: 4-5 scenes. Scene a = hook (the problem, in one punchy line + one supporting line). Middle scenes = the steps, shown on screen. Last scene = the payoff (what you get).",
             "Structure: 5 scenes for this chapter. Each scene has 2-4 spoken sentences. Teach concretely; show code, commands and comparisons on screen.") \
    .replace("Total spoken words across all beats: 75-110 (aim for 90).", "Total spoken words in this chapter: 200-260.")
CHAPTER_SCHEMA = daily.SCHEMA.replace('{"title": str, "scenes": [scene, ...]}', '{"scenes": [scene, ...]}').replace('"a".."f"', '"s1".."s5"')


def write_chapter(plan, i, prev):
    item = {"tool": "ergo", "topic": plan["title"] + " - " + plan["chapters"][i], "angle": "how-to", "facts": plan["facts"]}
    msgs = [{"role": "system", "content": LONG_STYLE + "\n" + CHAPTER_SCHEMA},
            {"role": "user", "content": f"Video: {plan['title']}\nThis chapter ({i + 1}/{len(plan['chapters'])}): {plan['chapters'][i]}\n"
             f"Previous chapters covered: {prev or 'nothing yet (this is the opening - start with a hook)'}\n"
             "Facts (the only facts you may use):\n- " + "\n- ".join(plan["facts"]) + "\n\nReturn the JSON object only."}]
    for attempt in range(4):
        raw, model = daily.chat(msgs)
        try:
            d = json.loads(raw)
            sc = d.get("scenes") or []
            err = [] if 3 <= len(sc) <= 7 and all(isinstance(x.get("beats"), list) and x.get("card", {}).get("type") in
                                                    ("title", "terminal", "list", "flow", "compare") for x in sc) else ["5 scenes, each with beats + a valid card"]
            if not err and "george" in json.dumps(d).lower():
                err = ["never use the word George"]
            if not err:
                err = daily.factcheck({"title": plan["title"], "scenes": sc}, item)
        except (ValueError, AttributeError, TypeError) as e:
            d, err = None, [f"invalid JSON: {e}"]
        if not err:
            return sc, model
        print("chapter", i + 1, "retry", attempt + 1, err[:4], flush=True)
        msgs += [{"role": "assistant", "content": raw}, {"role": "user", "content": "Fix these problems and return the full JSON again:\n- " + "\n- ".join(err)}]
    raise RuntimeError(f"chapter {i + 1} failed validation: {err}")


def prepare(ep, k):
    plan = PLANS[k]
    scenes, prev = [], []
    for i, ch in enumerate(plan["chapters"]):
        sc, model = write_chapter(plan, i, "; ".join(prev))
        for j, s in enumerate(sc):
            s["id"] = f"c{i + 1}{'abcdefg'[j]}"
            s["chapter"] = ch
            s.pop("hold", None)
        scenes += sc
        prev.append(ch)
        print(ep, "chapter", i + 1, "ok by", model, flush=True)
    scenes.append({"id": "end", "beats": ["If this helped, the free skill pack is linked in the description. New AI tutorials every day."],
                   "card": {"type": "cta", "line1": "Daily AI tutorials", "line2": daily.FREE.replace("https://", ""), "tag": "FREE SKILL PACK IN THE DESCRIPTION", "items": []},
                   "hold": 1.0})
    script = {"id": ep, "format": "tutorial-long", "kind": "long", "tool": "ergo", "title": plan["title"],
              "music": "music/investigation_air.mp3", "musicVol": 0.06,      # owner: background music a level BELOW background
              "url": daily.FREE, "scenes": scenes, "topic": plan["title"], "angle": "long"}
    d = os.path.join(daily.ROOT, "episodes", ep)
    os.makedirs(d, exist_ok=True)
    json.dump(script, open(os.path.join(d, "script.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(os.path.join(d, "Video.tsx"), "w").write(
        'import script from "./script.json";\nimport timing from "./timing.json";\nimport { makeTutorial, TScript } from "../../src/kit/tutorial";\n'
        'import { Timing } from "../../src/kit/timeline";\n\nexport const { Comp: Video, built } = makeTutorial(script as unknown as TScript, timing as Timing);\n')
    words = sum(len(b.split()) for s in scenes for b in s["beats"])
    print(ep, "written:", len(scenes), "scenes,", words, "words", flush=True)
    daily.voice(ep, narrator=False)
    daily.register()


def publish(ep, slot):
    import datetime as dt
    soon = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=15)
    if dt.datetime.fromisoformat(slot.replace("Z", "+00:00")) < soon:      # render ran late -> next quarter hour, never a past publishAt
        slot = soon.strftime("%Y-%m-%dT%H:%M:00Z")
    s = json.load(open(os.path.join(daily.ROOT, "episodes", ep, "script.json"), encoding="utf-8"))
    title, desc = s["title"], daily.description(s)
    video = os.path.join(daily.ROOT, "out", f"{ep}.mp4")
    token = daily.call("POST", "/api/auth/login", body={"email": os.environ["SCHED_EMAIL"], "password": os.environ["SCHED_PASSWORD"]})["token"]
    brands = daily.call("GET", "/api/brands", token)
    brands = brands.get("brands", brands) if isinstance(brands, dict) else brands
    brand = next(b for b in brands if b["name"].strip().lower() == "george edos")
    url = daily.put_file(token, video, "video/mp4")
    post = daily.call("POST", "/api/posts", token, {"brandId": brand["id"], "platform": "youtube", "title": title, "description": desc, "hashtags": [],
                                                     "status": "DRAFT", "mediaUrl": url, "mediaType": "video"})
    post = post.get("post", post)
    print(daily.call("POST", f"/api/posts/{post['id']}/publish-now", token, {"privacy": "private", "publishAt": slot}))
    print("queued long", ep, post["id"], slot, title)


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare(sys.argv[2], int(sys.argv[3]))
    else:
        publish(sys.argv[2], sys.argv[3])
