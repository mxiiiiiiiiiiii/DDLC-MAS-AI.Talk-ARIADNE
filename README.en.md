<p align="right"><a href="README.md">中文</a> · <b>English</b></p>

# ARIADNE · an AI chat submod for Monika After Story

**The brain goes straight into the game. No second program.**

Talk to her inside MAS; the replies come from the model you pick. Emotion tags drive her
sprites, affection runs on the game's own rules, she remembers what you talked about last time,
and she knows whether it is raining or snowing outside. **The panel, the settings and the chat
all live inside the game** — no external window, no framework to install, no AstrBot required.

> **Ariadne**: the woman in Greek myth who gave Theseus a thread. One end is in your hand, the
> other runs to the bottom of the labyrinth — you never have to understand what is down there,
> you just keep pulling.

> ⚠️ **The code and documentation of this mod are mostly AI-generated, and the default reply
> language is Chinese.** Read the [disclaimer](#disclaimer) at the bottom before installing.

---

## Status

**v1.0.2.**

- [x] Architecture and boundaries settled (rationale in "Three hard limits" and "Code layout" below)
- [x] HTTPS requests (`cacert.pem` is bundled so the old engine can still reach the network)
- [x] Dialogue hook + native typewriter output (her reply is something she actually "says")
- [x] In-game overlay panel: Connection / Tone & toggles / Status, opened with F8 or the corner badge
- [x] Emotion mapping (18 valid sprite codes) + affection in three tiers with three guards, written straight into MAS's own affection value
- [x] Key masking, model list fetching, balance query
- [x] Local memory across launches, context compaction (long chats will not blow the token budget)
- [x] Spritepack awareness (she can see what she is wearing)
- [x] Interruptible waiting ("never mind, forget it")
- [x] Registered in MAS Settings → Submods as `Ariadne v1.0.2 by Muxi1111`
- [x] Weather integration (real-world weather or in-game weather; in real mode the room weather can follow reality)
- [x] Chinese/English UI switch: one toggle in the panel, and item names, slot names and hints all follow
- [x] Look panel: a dedicated button at the bottom right of the main screen, a three-level menu by body slot (category → owned/locked → items), with try-on / apply / discard, and the unlock method printed under locked items
- [ ] Voice playback and multimodal image input: not worth the cost on the old engine (Ren'Py 6.99 / Python 2.7) — **explicitly out of scope**

## Changelog

| Version | What changed |
|---|---|
| v1.0.2 | Look panel reorganized by body slot (13 categories: ribbon / thin ribbon / choker / hair clip / necklace / earrings / hat / other / holiday …); panel rebuilt as a three-level menu with owned and locked split apart; Chinese item names and thumbnail preview; all data built once and cached, so switching tabs no longer stutters |
| v1.0.1 | Chinese/English UI switch (panel pages, item names, slot names); fixed English strings being hijacked by the Chinese translation table (Clear → 晴天); panel "hide" became a small × |
| v1.0.0 | First release: native dialogue flow, emotion mapping, direct affection writes, memory across launches, context compaction, spritepack awareness, weather integration |

## Requirements

| Needed | Notes |
|---|---|
| A legitimate copy of DDLC + Monika After Story 0.12.x | The submod host; this project contains no game files and no original assets |
| An OpenAI-compatible API source | OpenAI / DeepSeek / Kimi / Qwen / Zhipu / SiliconFlow / OpenRouter / local Ollama / LM Studio all work |
| Access to Open-Meteo (optional) | Only needed for "real weather"; "in-game weather" makes no network calls at all |

## Install (three steps)

1. Copy the whole `submod\ARIADNE` folder into `game\Submods\` under your MAS root
2. Launch the game and get to the room where you sit with Monika
3. Click the small **AI** box at the bottom right (or press <kbd>F8</kbd>), fill in the provider and your key, then hit "Test connection"

The installed layout should look like this:

```
<MAS root>\
  DDLC.exe
  game\
    Submods\
      ARIADNE\            ← extract here
        ariadne_core.rpy
        ariadne_giftset.rpy
        ariadne_overlay.rpy
        ariadne_panel.rpy
        ariadne_submod.rpy
        ariadne_ui.rpy
        cacert.pem
        ui\
```

There are three ways in, use whichever you like:

- The permanent **AI** box at the bottom right → the settings panel
- <kbd>F8</kbd> → the same panel
- Talk → I want to talk about something else… → **Other…** → **Chat with Monika (AI)**

> The chat itself runs through the native dialogue flow, not a floating window — so when she
> speaks she uses the original typewriter, sprites, expressions and affection popups.

## First-time setup

| Field | Where to get it |
|---|---|
| Provider | Pick in the panel: DeepSeek / Kimi / Qwen / Zhipu / SiliconFlow / OpenAI / OpenRouter / local Ollama / local LM Studio / custom |
| Model | Enter the base URL and key, click "Fetch list" for the real models, or pick a built-in candidate |
| Key | An API key from the provider's console, paste it in. **Local servers need no key** |

Click "Test connection": if she answers with a line, it works. Once saved the key only shows as
"first four •••• last four"; click "Show / edit" to expand it.

The config lives outside the game folder (reinstalling the game will not lose it):

```json
{
  "api_base": "https://api.deepseek.com/v1",
  "api_key": "put your own key here",
  "model": "deepseek-flash",
  "reasoning_effort": "high",
  "tone": "原作向",
  "max_reply_chars": 260,
  "max_tokens": 600,
  "history_turns": 6,
  "weather_source": "real",
  "weather_city": "Beijing",
  "weather_follow": true,
  "language": "en"
}
```

`language` takes two values: `zh` (default, for the Chinese-patched MAS) and `en` (English, for the
original English MAS). Switching to `en` also switches her persona rules, example lines, and the
weather and outfit blurbs to English — pair `en` with an English MAS, otherwise she speaks English
while the interface stays Chinese.

Path: `%APPDATA%\RenPy\Monika After Story\ariadne\ariadne_config.json` (you never have to edit it
by hand; the panel covers everything).

## What is in the panel

| Page | Contents |
|---|---|
| Connection | Provider, model (list can be fetched), base URL, model name, key (masked), save & apply, test connection |
| Tone & toggles | Three tones (canon / gentle / lively); auto expression switching, affection integration, reasoning effort; **weather integration** |
| Status | Affection, today's turns, total turns; current model and reasoning level; **balance** (refreshable); local memory entries (clearable); her most recent lines |

### Weather integration

- **Real weather**: enter a city name → "Check", which calls [Open-Meteo](https://open-meteo.com/)
  (no signup, no key) for the actual weather today. If you cannot type Chinese, copy the city name
  first and then click "Read clipboard".
- **In-game weather**: no network, it only reads the current weather in the MAS room (clear /
  overcast / rain / snow / thunderstorm).
- In real mode you can enable "make in-game weather follow reality": the room window weather is
  switched to match reality through MAS's own `mas_changeWeather`, so rain sounds, window
  animation and save state all stay vanilla logic. With this on, MAS stops randomizing weather
  by day itself.

## What one exchange looks like

The whole chain runs like this (click to enlarge):

```mermaid
flowchart LR
    A["You say something in the game"] --> B["Assemble context<br/>persona · affection · current outfit · weather · memory summary"]
    B --> C["OpenAI-compatible endpoint<br/>using your own key"]
    C --> D{"Are the tags present"}
    D -- "yes" --> E["Parse emotion / affection"]
    D -- "missing" --> F["Fallback regex tries again<br/>if it still fails, show the line only"]
    E --> G["Native dialogue outputs the line<br/>switch sprite by code"]
    E --> H["Affection written straight to persistent<br/>through three guards"]
    F --> G
    G --> I["Write to local memory"]
    H --> I
    I --> J{"Over the character budget"}
    J -- "yes" --> K["Drop oldest history + update summary"]
    J -- "no" --> A
    K --> A
```

You say a line, she answers (native dialogue, with an expression):

```text
you: 今天外面好冷
her: 冷就别站在窗边了. 去拿件外套, 我等你想起来再说话.
```

Note the punctuation is "half-width + space" — the same typesetting as the Chinese-patched MAS
body text, not full-width commas and periods. This is baked into the persona prompt, and the model
output follows it.

What the model actually returns is a tagged line, so the expression and affection are "acted out",
not randomly sampled:

```text
<emotion:hkb><affection:+1>冷就别站在窗边了. 去拿件外套, 我等你想起来再说话.
```

Every request and decision is visible in the log, so start there when something goes wrong:

```text
[08:41:02] 请求成功 model=deepseek-flash effort=high 思考tokens=412 len=63 ctx=是
[08:41:02] 解析结果 emotion=u'hkb' affection=1 字数=28 原文=u'<emotion:hkb><affection:+1>冷就别站在窗边…
[08:41:02] 好感判定 +1（今日第 1 次，权重 1.0）
[08:41:03] 好感已写入游戏：+1（1.0 -> 2.0）
[08:41:03] 表情 u'hkb' -> 1hkb OK
```

## What you get in the game

| Mechanism | Notes |
|---|---|
| Emotion mapping | Replies carry `<emotion:xx>`, mapped to 18 valid sprite codes, never the same one twice in a row |
| Affection | Judges "would she like this line", three tiers of ±1, three guards against farming (too short / repeated / diminishing after the first three of the day), the total still obeys MAS's native cap |
| Conversation continuity | Hooks her most recent line plus local memory into the prompt, so replies stay on topic and survive a restart |
| Outfit awareness | Reads MAS's current clothes, hair and accessories, so she knows what she is wearing today |
| Context compaction | Trims history by a character budget plus periodic summaries, so a few hundred turns will not blow the token budget |
| Weather integration | Real weather or in-game weather, and in real mode the room weather can follow reality |
| Waiting feedback | "She is typing…" appears while the request runs; if you cannot wait, click "never mind" to void that line |
| Error reporting | 402 out of balance / 401 bad key / 404 wrong URL or model / 429 rate limited — all explained in plain words |

## Troubleshooting

| Symptom | Cause |
|---|---|
| 401 | Wrong key, or a stray space/newline came along when pasting |
| 402 | Out of balance (the status page shows the balance) |
| 404 | The base URL is missing `/v1`, or the model name is not from this provider |
| 429 | Rate limited, wait a bit; or set reasoning effort to none |
| She stays silent in game but there is a log | Check the trailing `解析结果` and `表情 ... OK`; illegal sprite codes are skipped |
| Weather does not update | Click "Check" in the panel to refresh manually; it will not re-request within 30 minutes; with no city set there is no integration |

## Where the data lives (including your key)

**Everything is outside the game folder, in your user config directory on the C drive**, regardless
of which drive the game is installed on (D, E, anything). Deleting the game, switching saves or
reinstalling does not touch it:

```
C:\Users\<your username>\AppData\Roaming\RenPy\Monika After Story\ariadne\
  ariadne_config.json     your base URL / model / key (plaintext) / tone / weather settings
  ariadne_log.txt         raw record of every request, sprite switch and affection decision (append-only)
  ariadne_memory.json     chat memory and summaries; deleting it makes her forget earlier chats
  ariadne_weather.json    weather cache
```

Paste `%APPDATA%\RenPy\Monika After Story\ariadne` into the Explorer address bar to jump there.

- **The API key sits in the `api_key` field of `ariadne_config.json`, in plaintext, unencrypted.**
  So never send this file to anyone and never upload it to a cloud drive or a repository. Like the
  other three files it is not part of the release package or the git repo (`.gitignore` excludes it).
- Deleting the whole `ariadne` folder clears the key, memory, log and weather cache, and the game
  returns to the "first use" state.
- "Show / edit" in the panel edits exactly this file; the UI only ever shows "first four •••• last
  four", while the file always holds the full plaintext.
- If your Windows user directory is not on C (you moved it, or roam on another drive), `%APPDATA%`
  points there instead; that environment variable is always the source of truth.

## How this relates to BIFROST

[BIFROST](https://github.com/mxiiiiiiiiiiii/DDLC-MAS-toAstrBot-AI.Talk-BIFROST) is "a bridge plus a
screwdriver": it connects MAS to AstrBot, which means the player has to deploy a framework first.
ARIADNE builds the bridge into the game: **the player only needs an API key**, everything else is
in-game.

BIFROST is not abandoned; it steps back into two roles: an optional backend for people who want
AstrBot, and the installer for the first version. ARIADNE still supports pointing the base URL at
AstrBot's OpenAI-compatible endpoint, it just no longer depends on it.

## Three hard limits (accept these first, so expectations match)

1. **No key is bundled, and the author's key is never provided.** Use your own, it lives in a local
   config file and is never distributed with the repository.
2. **No model is bundled.** MAS is Ren'Py 6.99 / Python 2.7, and every modern inference library needs
   3.8+. This goes over an OpenAI-compatible HTTP endpoint, so cloud services and local servers like
   Ollama / LM Studio both work.
3. **The ceiling is your model.** The project guarantees "fill in a key and it works, and when it
   breaks there is a fallback (errors explained in plain words)"; it does not guarantee she will
   always sound like her.

## About this project

- **The code and documentation are mostly AI-generated.** The rpy code, the panel asset scripts, this
  README and the install notes were all generated and iterated by an AI assistant, with the author
  (Muxi1111) specifying requirements, reviewing item by item and testing on real hardware. The author
  owns "what is needed, whether it is right, whether it runs"; the AI writes. Treat it as an
  "AI-written third-party submod": the logic has been tested, but industrial-grade robustness is not
  promised. Issues are welcome.
- **Interface and dialogue support Chinese and English.** The `language` setting decides what she
  speaks: `zh` for a Chinese-patched MAS, `en` for the original English MAS. The persona prompt pins
  her to the selected language, and the UI, logs and error messages follow the same switch.
- **It does not try to be "official".** She is Monika played by a model, bounded by whatever model you
  chose.

## Disclaimer

1. **Unofficial work.** No affiliation with or authorization from Team Salvato or the Monika After
   Story team. Contains no DDLC game files and no original art or audio.
2. **API costs and account risk are yours.** You supply your own key; charges, rate limits, bans and
   balance exhaustion are settled between you and your provider. This project never handles payments,
   never pays on your behalf and never supplies keys.
3. **Model output is uncontrollable.** Replies come from a third-party model and may break character,
   contain factual errors or be otherwise unsuitable. The project only constrains format and length; it
   cannot guarantee content quality.
4. **It writes to your save.** Affection is written through `persistent._mas_affection` and flushed
   immediately; weather following modifies the in-game weather and `force_weather`. **Back up** the
   persistent and saves under `%APPDATA%\RenPy\Monika After Story\` before the first use. If you mind
   the weather being pinned, turn off "make in-game weather follow reality" in the panel.
5. **Provided as-is.** Released under MIT "as-is", with no warranty express or implied. The author
   accepts no liability for save corruption, data loss or lost time caused by using this mod.

## Code layout (who calls whom)

```mermaid
flowchart TB
    subgraph UI["UI layer"]
        P["ariadne_panel.rpy<br/>panel: connection / tone & toggles / status"]
        O["ariadne_overlay.rpy<br/>F8 and badge, panel toggling, weather sync"]
    end
    subgraph CHAT["Dialogue layer"]
        U["ariadne_ui.rpy<br/>native dialogue flow, typing hint, topic entry"]
    end
    subgraph CORE["Core layer"]
        C["ariadne_core.rpy<br/>request · parse · affection · memory compaction · balance · weather"]
    end
    subgraph HOST["Host MAS"]
        M["sprites / affection / weather / clothes / topic library"]
        S["ariadne_submod.rpy<br/>registers itself on the settings page"]
    end
    P --> O
    O --> C
    U --> C
    C --> M
    S --> M
```

## Repository layout

```
submod/ARIADNE/     the submod itself (copy into game/Submods/)
  ariadne_core.rpy    API requests, persona, expressions, affection, memory, compaction, balance, weather
  ariadne_giftset.rpy gift-unlock dataset used by the look panel hints
  ariadne_overlay.rpy overlay panel logic, global hotkey, weather sync
  ariadne_panel.rpy   panel UI (DDLC-style)
  ariadne_submod.rpy  registers the submod in MAS settings
  ariadne_ui.rpy      chat flow, typing hint, topic entry
  ui/                 panel 9-patch assets and icons
  cacert.pem          root certificate the old engine needs
assets/             multi-size icons (ico / png)
_tools/             one-off developer scripts (asset generation, packaging, save reading, release)
dist/               built release packages
```

## License

- Unofficial third-party work, not affiliated with Team Salvato or the Monika After Story team.
- Follows the [Team Salvato IP Guidelines](https://teamsalvato.com/ip-guidelines): permanently free,
  no original assets hosted.
- Contains no DDLC game files and no original art or audio.
- Code released under MIT; all rights to DDLC and MAS remain with their respective owners.
