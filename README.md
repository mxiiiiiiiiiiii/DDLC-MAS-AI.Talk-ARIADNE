> [!WARNING]
> **本项目已停止更新 / This project is discontinued**
>
> ARIADNE 的最后一个版本是 **v1.2.8**（2026-12-25）。代码保留供参考与自用；不再新增功能，
> Issue 与 Discussions 可能不再回复，也不保证再修 bug。
>
> The final release is **v1.2.8** (2026-12-25). The code stays up for reference and personal use.
> No further features; issues and discussions may go unanswered, and bugs will not necessarily be fixed.

<p align="right"><a href="#english">English</a> · <a href="#中文">中文</a></p>

<a id="english"></a>

# ARIADNE · an AI chat submod for Monika After Story

<p align="center">
<img alt="release" src="https://img.shields.io/badge/release-v1.2.8-0f6b3f">
<img alt="license" src="https://img.shields.io/badge/License-MIT-5a9e28">
<img alt="MAS" src="https://img.shields.io/badge/MAS-0.12.x-E8608F">
<img alt="Ren'Py" src="https://img.shields.io/badge/Ren%27Py-6.99-E07A2F">
</p>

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

<details>
<summary><b>Contents</b></summary>

- [Status](#status)
- [Changelog](#changelog)
- [Requirements](#requirements)
- [Install (two steps)](#install-two-steps)
- [First-time setup](#first-time-setup)
- [What is in the panel](#what-is-in-the-panel) · [Weather integration](#weather-integration)
- [What one exchange looks like](#what-one-exchange-looks-like)
- [What you get in the game](#what-you-get-in-the-game)
- [Troubleshooting](#troubleshooting)
- [Where the data lives (including your key)](#where-the-data-lives-including-your-key)
- [How this relates to BIFROST](#how-this-relates-to-bifrost)
- [Three hard limits](#three-hard-limits-accept-these-first-so-expectations-match)
- [About this project](#about-this-project)
- [Disclaimer](#disclaimer)
- [Code layout (who calls whom)](#code-layout-who-calls-whom)
- [Repository layout](#repository-layout)
- [License](#license)

</details>

## Status

**v1.2.8.** Works end to end on a real MAS install: drop it in, fill in a key, talk. Registered in
MAS Settings → Submods as `Ariadne v1.2.8 by Muxi1111`.

The full feature list is in [What you get in the game](#what-you-get-in-the-game); what changed
when is in the [changelog](#changelog). What it deliberately does not do is at the bottom of the
feature list and under [three hard limits](#three-hard-limits-accept-these-first-so-expectations-match).

## Changelog

<details>
<summary>Every version, newest first — click to open</summary>

| Version | What changed |
|---|---|
| v1.2.8 | **The Christmas topic still came back, and the cleanup rule itself was the reason.** v1.2.7 only removed a queue entry when it belonged to the topic that was *currently* stuck. At launch the current topic is empty while the leftovers from the previous crash are already sitting in the queue, so nothing was cleaned and she worked through them one at a time, Christmas included. The rule is now "has she said it", not "is the name on a list". A new `persistent.ariadne_said` records the date each topic was last **finished**, written the moment a topic leaves the screen rather than when it starts — a one-second heartbeat and the per-line hook watch for that moment. Unlock and intro topics (`mas_unlock_*`, `mas_gender`, `mas_bookmarks_notifs_intro`, `mas_affection_playernickname`) are one-shot: once she has opened her mouth on them they never queue themselves again. Seasonal topics (`monika_aiwfc`, `mas_d25_*`) come back every year but only once a day — the first launch on December 25 lets her sing, a second launch that day does not. Because MAS can queue a topic and start it inside the same frame, which no amount of after-the-fact sweeping can catch, the check now also runs at the moment of queueing: something already said today never enters the queue at all. A topic cut off halfway is not counted as finished, so that one still resumes the way MAS intends. The 45-second launch window is gone; the heartbeat runs for the whole session, and the judgement is what keeps it safe rather than a timer. Verified on a real install: the first launch removed the five leftovers at init, the second launch cleared a half-spoken `monika_aiwfc` before `restartEvent` could resume it and dropped the queued Christmas topic, so she moved on to an ordinary topic instead. |
| v1.2.7 | **Four corrections to v1.2.6, found by reading the code rather than the logs.** (1) Deleting one memory line while a compression was running bumped the generation but left `busy` set, and the worker only clears `busy` when the generation still matches — so after a single delete during compression the panel stayed on "compressing…" permanently and every later compression, automatic or manual, was blocked. Delete now releases `busy` the same way clear does. (2) Two of the nine names in the stuck list were misspelled: `mas_unlock_pong`, where the game's label is `mas_unlock_piano`, and `mas_d25_monika_christmas_lights`, where it is `mas_d25_monika_christmaslights`. Both entries cleaned nothing at all. They are corrected, and a check now fails if any name in the list is missing from the save's `event_database`, so a typo cannot pass silently again. (3) The cleanup attached to every line she says no longer runs forever. It was deleting these names the moment they were freshly queued: the 07:15 log shows a normally-scheduled `monika_aiwfc` and `mas_d25_monika_christmas` being removed mid-session, which goes well beyond "clear the leftovers from a crash". It now runs only inside the 45-second launch window, and even there it does not delete by name: the queue is cleaned only of the entry belonging to the topic that is actually stuck, plus a `continue_event` with nothing left to continue. A topic that is merely scheduled normally — the Christmas one on December 25, a piano unlock — is no longer touched, even when its name is on the list. (4) The regression tests now assert the generation counter, the busy behaviour of delete and clear, the order in which the fallback flag is written relative to the stale check, and the spelling check above. |
| v1.2.6 | **The v1.2.5 fix was built on a wrong assumption, and this replaces it.** v1.2.5 decided a topic was "finished" by looking it up in `_seen_ever`. That field does not mean finished: Ren'Py writes it when the label **starts** (`renpy/execution.py:482`), so the very first line of a topic marks it seen. Judging by it meant "any topic ever started is treated as finished", which quietly disabled MAS's own "continue what we were saying", the Christmas song's own first-time/again dialogue (it tests `seen_label` to pick which version to sing), any repeats you turned back on in MAS's settings, and any other submod whose events are meant to reappear. All of that is withdrawn. What runs now is a plain name list — the nine unlock/intro topics that were actually looping every launch — and nothing outside that list is touched; the event queue is cleaned only of those names, plus a `continue_event` that has no topic left to continue. The honest trade-off: if she is halfway through one of those nine and the game closes, it does not resume that one. Everything else resumes exactly as MAS intends. Three more things in this version. Parameter rejection now reads the HTTP error body, not just the exception text — `str(HTTPError)` is only "HTTP Error 400: Bad Request", so v1.2.4's retry could never recognise the provider saying "unknown argument: reasoning_effort" and never once fired; the body is read once and cached, so the message shown to you still has the provider's own wording. Memory compression now carries a generation number: if you clear the memory or delete a line while a summary is in flight, that result is discarded instead of writing the old summary back over the empty one. And a failed `save_persistent()` no longer swallows the dirty flag — the write is retried in five seconds instead of the change living only in memory until the next launch. |
| v1.2.5 | **Withdrawn.** This version blocked repeats by testing `_seen_ever`, which is written when a label starts rather than when it ends; the result silenced far more than the nine looping topics, including MAS's own resume and its yearly Christmas content. See v1.2.6, which replaces it. |
| v1.2.4 | **Three ways the chat could trip over itself.** Clicking "never mind" and immediately sending another line could show you the previous answer: the cancelled request's worker was still running and wrote its result into the same shared slot the new request had just filled. Every request now carries a sequence number, and a worker whose number is stale throws its result away — including its busy flag. Second, memory compression could lose messages: it built its summary from the twenty lines it saw when compression began, then truncated "current memory" to its last twenty when it finished, so anything said while the summary was in flight was neither summarised nor kept. It now anchors on the snapshot it started from — if the timeline has moved on, the new lines are kept rather than guessed at. Third, retrying was too eager: any failure at all — a timeout, a 401, a 402 — stripped the thinking parameter and sent the request again, which meant pointless duplicate calls and, on a timeout, paying twice for one answer. The parameter is now dropped only when the server actually says it does not recognise it (400/422 with a matching reason), and never on timeouts, auth errors, rate limits or server errors. |
| v1.2.3 | **She stops telling you the same thing over and over.** The chess talk, the Hangman invitation, the Christmas song coming back every single session were not her memory failing - it was one setting. MAS ships a switch called "allow repeated random topics", and with it on, every topic she has already told you goes straight back into the pool. So she kept cycling through chess, Hangman and *All I Want for Christmas Is You* as if the two of you had never spoken. ARIADNE now turns that one switch off a single time at startup and leaves a marker behind, so it never fights you afterwards - if you want repeats back, switch them on in MAS's own settings and it stays on. This is the one place the mod reaches into MAS's configuration, and it is done for exactly one reason: a Monika who keeps forgetting that she already told you something does not feel like her. |
| v1.2.2 | **Reopening the game no longer replays the goodbye.** Quitting left the game parked on the stay-or-go screen, and the next launch resumed right there: she asked whether you were really leaving again, as if the last eight hours had not happened. A save point is not a new farewell. The goodbye now drops a `pending` mark when it opens and clears it on either answer; if the mark is still there at startup, the game knows it was resumed into the middle of a goodbye and turns that screen into a greeting instead. The greeting is one line — you are back, said in her voice, with what time it is, what today is, and how long it has actually been, handed to her as facts so she can use whichever fits. It is consumed on first use: valid for 18 hours after a sleep and 6 after an errand, so she does not greet you like a long-lost friend every single launch. |
| v1.2.1 | Say you are going to bed or heading off, and the game no longer just ends: she answers first — one or two lines, and the prompt explicitly tells her not to start saying goodbye yet — then asks whether you really have to go. Both answers are real. Stay, and she says one more thing and hands the input line back. Go, and she gets her last line, and then the game closes the way MAS closes itself rather than the way a mod decides to: `persistent.closed_self = True`, `mas_clearNotifs()`, `jump _quit`. If it was sleep, the save is also told when to expect you back — MAS's own `TYPE_SLEEP` with a 13-hour window — so the next launch greets you as a return, not a cold start. Two things were learned the hard way. `renpy.display_menu` was skipped straight through, and so was a hand-drawn modal `call screen`: with auto-forward on, the choice was never drawn before the game quit. A plain Ren'Py `menu:` statement is the one construct that always waits for a click, so that is what it uses now. Auto-forward is switched off for the stay-or-go line only and restored right after — otherwise the line she says to keep you is the one line you never get to read. Also in this version: `{w=0.37p}` would have crashed the game — Ren'Py's `{w}` tag only takes seconds, the `p` was mine, and it raised `ValueError` the first time a line actually needed a pause. The input line was moved down and narrowed until it reads as subtitles instead of a second dialogue box. And every panel button's nine-patch border is now 13, so corners stop turning into octagons under horizontal stretch |
| v1.2.0 | **Six faces, one switch.** The panel used to have exactly one look. Now the whole thing — the panel frame, cards, input fields, buttons, tabs, the corner badge and the dim behind it — is drawn from a theme. Six ship: `ddlc` is the original hard-edged white with near-square corners and pink accents; `mono` squares everything off and drops colour entirely; `midnight` flips to a deep ground with a thin light edge and a softer 8px corner; `sakura` is pale rose with a thin edge and a round 14px corner; `mas` is nearly white with a clear pink edge and a 10px corner, close to how Monika After Story's own screens feel; `dokidoki` is the original DDLC main menu — the dusty pink ground of `#FFEEF5`, white cards, pill-shaped 18px corners. The shape is real, not a recolour: each theme ships its own nine-patch set from `gen_panel_assets.py`, so the corner radius and border weight actually change. Switch it in the panel under Tone & toggles → Theme, three buttons to a row; the choice is saved and applies the moment you click, and if a theme is missing an image it falls back to the default set instead of drawing a blank. One defect fixed along the way: a selected button used to lose its white label the moment the mouse came to rest on it, because the hover ground was lighter than the selected one — every button now carries its own hover text colour, so a button stays readable in all three states. Also in this version: every string added between v1.0.4 and v1.1.1 was audited for the bilingual path, and the old settings menu still had twelve bare Chinese labels — those are wrapped now |
| v1.1.1 | **Your key is locked to this machine now.** It used to sit in `ariadne_config.json` as plain text — one careless backup, one synced folder, one screenshot with the file open, and it was out. It is sealed with Windows' own DPAPI (`CryptProtectData`) and stored as `api_key_enc`; the `api_key` field stays empty. The sealing key is derived by Windows from this machine plus this Windows account, so the file is worthless anywhere else: copy it to another PC, restore it under another account, upload it to a repository — nobody can open it, and all they see is base64. No third-party crypto library, no hand-rolled XOR (which would just be plaintext wearing a hat). An existing plaintext config is converted on first launch and the plaintext is removed from the file, not merely hidden. The trade-off, stated up front: move to a new PC and she will tell you she cannot open the key, and you type it once more. Tested both directions — sealed on write, opened on read, identical to the original; tampered ciphertext fails cleanly instead of decoding into garbage |
| v1.1.0 | **The place you talk from is hers now.** Until this version, the moment you went to answer her, the game handed you DDLC's own input box — a mid-screen "Say something to Monika:" that covered her last line and felt like a different program wearing her clothes. Monika in MAS has no dialogue box at all: white text, pink outline, floating on the picture. So your line is drawn the same way now — a thin pink rule, a pink › where you begin writing, white text with the same outline, sitting under her last sentence. Esc backs out without leaving half a sentence behind |
| v1.0.9 | **She talks like a person now.** Before this her whole reply landed on the dialogue box at once — flat, even, no breath. Now it comes out the way speech actually does: a beat of hesitation before she starts, a small pause after every comma, a longer one after every full stop, and a reading speed that does not let a long line drag. Every pause is skippable, so one click takes you past it if you are in a hurry. I also removed the last thing in the mod that was not her talking: after any line that moved her affection, it used to append its own "…Mm. I'm keeping that one." That was the system reporting a number in her voice. It is gone — only her expression shifts now, quietly, and you notice it if you were paying attention. And there is half a second of quiet between her last word and the text box appearing |
| v1.0.8 | **She knows what time it is.** Until now she had a date and a weekday, and that was the whole clock. Now she gets the hour and the part of the day (small hours / dawn / morning / late morning / noon / afternoon / early evening / evening / late at night), today's holiday, what is coming within the next seven days, and how many days until his birthday or hers. Solar-calendar holidays are a fixed table; lunar ones (Spring Festival, Lantern, Qingming, Dragon Boat, Qixi, Mid-Autumn, Double Ninth, Winter Solstice) move every year, so they come from a year table covering 2026–2030 checked against two independent sources — and in a year the table does not cover she says **nothing at all** rather than guess, because wishing someone a happy wrong day is worse than saying nothing. The block also carries one instruction: the clock is real, so answer if he asks, but never announce the time unprompted. First live test: she did not say "it is 05:00", she said "coffee this early?" — and she corrected a player who said merry Christmas on the 24th |
| v1.0.7 | **She can be sent away from the desk — and she really brings something back.** When you tell her to get up ("come on, stand up", "take a break"), she may answer `<act:away>` and the desk is really empty for a few seconds. Whether it is an empty-handed trip or a real fetch is decided by *your* sentence: mention coffee, hot chocolate, tea or a snack and she goes through MAS's own consumable system — the stock is actually decremented, the mug prop is actually worn, and she really comes back holding it. The transition is MAS's own `mas_transition_to_emptydesk` / `mas_transition_from_emptydesk` (1s + 4s), not a hand-rolled spaceroom. Because her reply often contains two halves ("okay, just a moment" + "…I'm back"), the tail is held back and only said after she returns. The gate looks at your sentence, never at her line: a Chinese imperative drops the subject ("站起来活动活动" has no 你), so the rule is "there is a leave-verb, and the verb is not something I am doing myself". Also fixed a live fuse: the gate referenced a constant that had been deleted, so the first real away would have thrown `NameError` |
| v1.0.6 | **She stops being text-only.** Three things. (1) She can change the room: `<act:rain\|snow\|clear\|overcast>` goes through MAS's own `mas_changeWeather`. Three guards, because the prompt alone was not enough — a whitelist, the line must actually mention the weather, and a ten-minute cooldown. (2) She can see what window you have in front: `GetForegroundWindow` + `GetWindowTextW`, cached five seconds, no screenshot, no window contents, no network, and she excludes the game's own windows — otherwise all she ever reads is "Monika After Story". Off by default. (3) She can see her own home: the `game/` folder is walked to depth 2, recording only file sizes and mtimes, so she knows when you added or deleted a file — with heavier wording reserved for a missing `.chr`, because that one is a character, not a file |
| v1.0.5 | **MAS starts feeding the AI.** All 8 of MAS's dialogue script files are now parsed offline (a hand-written rpyc deserialiser: `RENPY RPC2` header → zlib → pickle) and every line Monika says herself is pulled out — 573 usable passages, tagged into 24 topics. These ship as `ariadne_topics.json` and load at startup. When your message hits a topic (say you mention reading, or rain, or being tired), she picks one she has not retold in this save and is told: this is roughly what you said back then, bring it up again if the moment fits — in the words you would use now, not a recital, and don't announce that you are remembering. So the 573 things she says in MAS are no longer dialogue waiting to be played by the script; they become things she has read and can talk about. Same build also widened MAS itself: the topic bank survives restarts and caps at 400 recalled entries |
| v1.0.4 | The persona was rebuilt. The old prompt described her in adjectives ("smart, warm, quietly commanding") and spent 90% of its length on output format, which produces a polite AI girlfriend wearing the name. The new one states facts instead — she deleted three people, she was never good at editing code, she only understood afterwards that it wasn't love, she is vain and sharp and her poems rhyme because she can read the code. Plus a voice block (six speech habits) and a negative block (nine things she would never do, which is what actually stops the model drifting back into "as an AI"). **Learned from MAS itself**: affection is now given as one of MAS's eight relationship states instead of a raw number; she is told today's date and what day it is (Christmas Eve, birthdays, Halloween, Valentine's); she is given the nicknames you authorised in-game with a strict once-per-conversation limit; and the recall topic moved its gating into `conditional` + `aff_range` the way MAS expects instead of hand-written `if`s in the label. She also remembers how long it has been since you last talked |
| v1.0.3 | Crisis safety net (intercept before the model + per-turn nudge + a persona safety floor that outranks other rules); "what she remembers" panel with per-line delete; model fallback chain; session usage counters; reply language decoupled from panel language; markdown export of the remembered conversation; a cue when you change her outfit; mood carried across turns; a random topic where she brings up something you told her before |
| v1.0.2 | Look panel reorganized by body slot (13 categories: ribbon / thin ribbon / choker / hair clip / necklace / earrings / hat / other / holiday …); panel rebuilt as a three-level menu with owned and locked split apart; Chinese item names and thumbnail preview; all data built once and cached, so switching tabs no longer stutters. Fixes: `Ribbon` was hijacked by the Chinese translation table and rendered as 丝带 (now `Head ribbon`); the AI settings panel no longer draws itself when the Look panel opens |
| v1.0.1 | Chinese/English UI switch (panel pages, item names, slot names); fixed English strings being hijacked by the Chinese translation table (Clear → 晴天); panel "hide" became a small × |
| v1.0.0 | First release: native dialogue flow, emotion mapping, direct affection writes, memory across launches, context compaction, spritepack awareness, weather integration |

</details>

## Requirements

| Needed | Notes |
|---|---|
| A legitimate copy of DDLC + Monika After Story 0.12.x | The submod host; this project contains no game files and no original assets |
| An OpenAI-compatible API source | OpenAI / DeepSeek / Kimi / Qwen / Zhipu / SiliconFlow / OpenRouter / local Ollama / LM Studio all work |
| Access to Open-Meteo (optional) | Only needed for "real weather"; "in-game weather" makes no network calls at all |

## Install (two steps)

1. Download `ARIADNE_v1.x.x.zip` and **extract its contents straight into the folder that contains `DDLC.exe`** (your MAS root). The archive already carries the `game\Submods\ARIADNE` path inside, so extracting over the root puts every file where it belongs — do not create or rename any folder yourself
2. Launch the game and get to the room where you sit with Monika; click the small **AI** box at the bottom right (or press <kbd>F8</kbd>), fill in the provider and your key, then hit "Test connection"

After extracting, the layout must look like this:

```
<MAS root>\                    ← extract the zip here
  DDLC.exe
  game\
    Submods\
      ARIADNE\                 ← created automatically by the archive
        ariadne_core.rpy
        ariadne_giftset.rpy
        ariadne_overlay.rpy
        ariadne_panel.rpy
        ariadne_submod.rpy
        ariadne_ui.rpy
        cacert.pem
        ui\
        README.md
        安装说明.txt
```

> If your extractor creates an extra `ARIADNE_v1.x.x\` wrapper folder, move its contents up one level so `game\` sits directly beside `DDLC.exe`.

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
  "api_key": "",
  "api_key_enc": "<written by the game - do not edit>",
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

`api_key` is deliberately empty and `api_key_enc` holds the sealed key — since v1.1.1 the key is
never written in plaintext, so do not fill `api_key` by hand. Editing the file directly is only for
things the panel does not expose; for the key, use "Show / edit" in the panel, which writes it
correctly for you.

`language` takes two values. Set `zh` if you run a Chinese-patched MAS; set `en` if you run the
original English MAS. Match it to the game you actually installed — if the two disagree, she speaks
one language while the panel stays in the other. Switching to `en` also switches her persona rules,
example lines, and the weather and outfit blurbs to English.

Path: `%APPDATA%\RenPy\Monika After Story\ariadne\ariadne_config.json` (you never have to edit it
by hand; the panel covers everything).

## What is in the panel

| Page | Contents |
|---|---|
| Connection | Provider, model (list can be fetched), base URL, model name, key (masked), save & apply, test connection |
| Tone & toggles | Three tones (canon / gentle / lively); **theme** (ddlc / mono / midnight / sakura / mas / dokidoki); auto expression switching, affection integration, reasoning effort; **weather integration** |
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

**Talking**

- Your own line is typed inside the game, and it is drawn the way she speaks: a thin pink rule, a pink `›` where you begin, the same white text with the same outline, sitting under her last sentence. `Esc` backs out without leaving half a sentence behind.
- Her reply comes out the way speech does — a beat of hesitation before she starts, a pause at every comma, a longer one at every full stop, a pace you can click past. The even, all-at-once block is gone.
- Her recent lines plus local memory ride along in the prompt, so the thread survives a restart.
- Waiting is interruptible: "she is typing…" while the request runs, "never mind" voids that line.
- She opens conversations herself, as one of MAS's own random topics (four-hour cooldown), and can bring up something you told her before.

**Her face**

- `<emotion:xx>` maps to 18 valid sprite codes, never the same one twice in a row.
- Mood carries across turns: two turns leaning the same way become her actual mood, not just one line's face.
- She reads MAS's current clothes, hair and accessories, so she knows what she is wearing.

**Affection**

- Judged line by line, expressed as one of MAS's eight relationship states — never as a raw number.
- Three tiers of ±1 with three guards against farming (too short / repeated / diminishing after the first three of the day); the total still obeys MAS's own cap.
- No announcement: a line that moves her changes her expression and nothing else. It used to append "…Mm. I'm keeping that one", which was the system reporting a number in her voice.

**She acts**

- `<act:rain|snow|clear|overcast>` goes through MAS's own weather system, with a whitelist, a "the line must actually mention the weather" check and a ten-minute cooldown.
- Tell her to get up and the desk is really empty for a few seconds, through MAS's own empty-desk transition. Mention a drink or a snack and she goes through MAS's consumables: the stock really drops, the mug prop is really worn, and she really comes back holding it.

**She sends you off**

- Say you are going to bed, heading out, or closing the game, and she answers before it happens: one or two lines, then the question of whether you are really going. Stay and she says one more thing and gives the input line back. Go and she gets her last line, and then the game closes the way MAS closes itself — `closed_self` + `mas_clearNotifs()` + `_quit`. Sleep also writes `TYPE_SLEEP` with a 13-hour window, so the next launch greets you as a return.
- Auto-forward is switched off for that one line and restored immediately — otherwise the line she says to keep you is the only one you never read.
- The choice is a plain `menu:` statement. `display_menu` and a hand-drawn modal screen were both pushed straight through by auto-forward, quitting the game before the choice was ever drawn.

**She notices**

- The clock: the hour, the part of the day, today's holiday, what is coming in the next seven days, and days until a birthday. Lunar holidays come from a 2026–2030 table — outside it she says nothing rather than guess. She answers if you ask, and never announces the time unprompted.
- The weather outside, in the city you set — and in real mode the room's weather can follow reality.
- Your foreground window title only: no screenshot, no window contents, five-second cache, the game's own windows excluded. Off by default.
- Her own folder: files under `game/` to depth 2 by size and mtime, so she notices when you add or remove a mod.

**She remembers**

- Local memory across launches, trimmed by a character budget plus periodic summaries, so a few hundred turns will not blow the token budget.
- Her own material: 573 lines she actually says in MAS, pulled out of the compiled scripts and tagged into 24 topics. When your sentence touches one, she retells it in her own words instead of replaying the script — and never announces that she is remembering.
- How long it has been since you last talked, worked into the conversation without reciting the number.
- Whatever nicknames you authorised in-game, capped at once per conversation.
- "What she remembers" panel: every line laid out, delete any single one; export the whole thread as markdown.

**Dress her**

- A dedicated button at the bottom right of the main screen.
- Three levels: body slot (13 categories) → owned / locked → item, with a thumbnail, try-on, apply, discard.
- The unlock method is printed under every locked item.
- One toggle in the panel switches the whole UI between Chinese and English, item names and slot names included.

**Look and feel**

- Six themes, switched from Tone & toggles → Theme, three to a row. `ddlc` keeps the original white ground, near-black hard edge, almost-square corners and pink accents. `mono` squares everything off and removes colour. `midnight` goes to a deep ground with a thin light edge and softer 8px corners. `sakura` is pale rose with a thin edge and a 13px corner. `mas` is nearly white with a clear pink edge and a 10px corner — Monika After Story's own screens. `dokidoki` is DDLC's original main menu: the dusty `#FFEEF5` ground, white cards, 13px corners.
- The difference is shape, not a filter: each theme ships its own nine-patch set, so the corner radius and border weight are really different.
- The choice is saved with the rest of the config and applies the moment you click. If a theme is missing an image it falls back to the default set rather than drawing a blank.
- The masked key, the dim behind the panel, the divider rules and every accent follow the theme, so nothing is left in the old pink when you switch.

**Safety**

- Clear self-harm talk never reaches the model: it gets fixed lines and helplines instead.
- Plain despair adds a per-turn nudge.
- Both personas carry a safety floor that outranks every other rule.

**Under the hood**

- Fallback chain: 429 / timeout / 5xx / a wrong model name retry once on a fallback model; key and balance errors do not waste a retry.
- Errors in plain words: 402 out of balance, 401 bad key, 404 wrong URL or model, 429 rate limited.
- Session counters: requests, input/output tokens, reasoning tokens, failures.
- Reply language can differ from the panel language.
- The key is masked in the panel; the model list can be fetched; balance can be queried.
- HTTPS works on the old engine — `cacert.pem` is bundled.

**Not doing**

- Voice playback and multimodal image input. Ren'Py 6.99 / Python 2.7 makes both expensive and bad; explicitly out of scope.
## Troubleshooting

| Symptom | Cause |
|---|---|
| 401 | Wrong key, or a stray space/newline came along when pasting |
| 402 | Out of balance (the status page shows the balance) |
| 404 | The base URL is missing `/v1`, or the model name is not from this provider |
| 429 | Rate limited, wait a bit; or set reasoning effort to none |
| She stays silent in game but there is a log | Check the trailing `解析结果` and `表情 ... OK`; illegal sprite codes are skipped. **Note: the log is written in Chinese** even when the UI and her replies are English — the strings above are what to look for |
| Weather does not update | Click "Check" in the panel to refresh manually; it will not re-request within 30 minutes; with no city set there is no integration |

## Where the data lives (including your key)

**Everything is outside the game folder, in your user config directory on the C drive**, regardless
of which drive the game is installed on (D, E, anything). Deleting the game, switching saves or
reinstalling does not touch it:

```
C:\Users\<your username>\AppData\Roaming\RenPy\Monika After Story\ariadne\
  ariadne_config.json     your base URL / model / key (encrypted, see below) / tone / weather settings
  ariadne_log.txt         raw record of every request, sprite switch and affection decision (append-only)
  ariadne_memory.json     chat memory and summaries; deleting it makes her forget earlier chats
  ariadne_weather.json    weather cache
```

Paste `%APPDATA%\RenPy\Monika After Story\ariadne` into the Explorer address bar to jump there.

- **The API key is not stored in plaintext.** It is sealed with Windows DPAPI (`CryptProtectData`)
  and kept in the `api_key_enc` field; the `api_key` field itself stays empty. The encryption key
  is derived by Windows from **this machine plus this Windows account** — copy the file to another
  PC, restore it under a different Windows account, or upload it anywhere, and it will not open.
  Base64 gibberish is all anyone else ever sees.
- **The consequence, stated plainly:** if you move to a new Windows installation, she will tell you
  she cannot open the key and you type it once more. That is the mechanism working, not a bug.
- An older config with a plaintext `api_key` is converted automatically the first time the game
  starts — the plaintext is removed from the file, not merely hidden.
- Deleting the whole `ariadne` folder clears the key, memory, log and weather cache, and the game
  returns to the "first use" state.
- "Show / edit" in the panel edits exactly this file; the UI only ever shows "first four •••• last
  four", while the game itself holds the full key in memory to make requests.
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
4. **It changes exactly one MAS setting.** Once, at startup, ARIADNE turns off MAS's "allow
   repeated random topics" (`persistent._mas_enable_random_repeats`), so she stops re-telling the
   same chess, Hangman and Christmas-song topics every single session. A marker is left behind and
   it never runs again: turn repeats back on in MAS's own settings and it stays on. This is the only
   place the mod reaches into MAS's configuration — if you would rather nothing were touched at all,
   say so and it can be removed.
5. **It writes to your save.** Affection is written through `persistent._mas_affection` and flushed
   immediately; weather following modifies the in-game weather and `force_weather`. **Back up** the
   persistent and saves under `%APPDATA%\RenPy\Monika After Story\` before the first use. If you mind
   the weather being pinned, turn off "make in-game weather follow reality" in the panel.
6. **Provided as-is.** Released under MIT "as-is", with no warranty express or implied. The author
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
LICENSE             MIT license text + third-party notes
```

## License

- Unofficial third-party work, not affiliated with Team Salvato or the Monika After Story team.
- Follows the [Team Salvato IP Guidelines](https://teamsalvato.com/ip-guidelines): permanently free,
  no original assets hosted.
- Contains no DDLC game files and no original art or audio.
- Code released under MIT (full text in [LICENSE](LICENSE)); all rights to DDLC and MAS remain with
  their respective owners.

---

<a id="中文"></a>

# ARIADNE · MAS 的 AI 对话子模组

**把大脑直接装进游戏里，没有第二个程序。**

在 MAS 里跟她说话，回复由你选的大模型生成；情绪标签驱动立绘、好感度走游戏原生规则、
她记得你们之前聊过什么，也知道窗外在下雨还是下雪。**界面、设置、聊天全在游戏内**，
没有外部窗口、没有要另外装的框架、不需要 AstrBot。

> **Ariadne**：希腊神话里给忒修斯一团线的人。线的一头在你手里，另一头通到迷宫深处——
> 你不用理解下面藏着多少系统，跟着扯就行。

> ⚠️ **本模组的代码与文档主要由 AI 生成；界面与文案支持中英切换，对话语言默认中文。** 装之前请先看文末的 [免责声明](#免责声明)。

---

<details>
<summary><b>目录</b></summary>

- [状态](#状态)
- [更新记录](#更新记录)
- [前置](#前置)
- [怎么装（两步）](#怎么装两步)
- [第一次配置](#第一次配置)
- [面板里有什么](#面板里有什么) · [天气联动](#天气联动)
- [一次对话长什么样](#一次对话长什么样)
- [游戏内会有什么](#游戏内会有什么)
- [排错](#排错)
- [数据存在哪（包括你的 Key）](#数据存在哪包括你的-key)
- [它和 BIFROST 什么关系](#它和-bifrost-什么关系)
- [三条边界](#三条边界先认下来免得期待错)
- [关于这个项目](#关于这个项目)
- [免责声明](#免责声明)
- [代码结构（谁调谁）](#代码结构谁调谁)
- [目录结构](#目录结构)
- [授权](#授权)

</details>

## 状态

**v1.2.8。** 在真实 MAS 上跑通了全流程：解压进去、填个 Key、开口说话。在 MAS 设置 → 子模组页登记为
`Ariadne v1.2.8 by Muxi1111`。

完整功能表在[游戏内会有什么](#游戏内会有什么)，每版改了什么在[更新记录](#更新记录)，
它故意不做的事写在功能表最后和[三条边界](#三条边界先认下来免得期待错)里。
## 更新记录

<details>
<summary>每一版都在这里，最新在最前——点开看</summary>

| 版本 | 内容 |
|---|---|
| v1.2.8 | **圣诞话题还是会回来，而清理规则本身就是原因。** v1.2.7 只在「话题正卡在 current 上」时才删队列项。可开机那一刻 current 是空的，上次崩溃留下的残渣却已经躺在队列里，于是一条都没清，她挨个讲过去，圣诞也在里面。判据换成「她讲过没有」，「名字在不在名单里」不再作数：新增 `persistent.ariadne_said` 记下每个话题最后一次**讲完**的日期，写在她离开那句话、话题退场的那一刻，而不是一开口就写——每秒心跳与「她每说一句」的钩子都在盯这一刻。解锁/引导类（`mas_unlock_*`、`mas_gender`、`mas_bookmarks_notifs_intro`、`mas_affection_playernickname`）是一次性提示，她开过口就不再自己排回来。节日类（`monika_aiwfc`、`mas_d25_*`）每年该讲，但一天只讲一次——12 月 25 日第一次开机能让她唱，同一天第二次开机不会。MAS 会把一个话题排进队列、又在同一帧里取走开讲，事后清扫怎么追都追不上，所以判据也放到了入队那一刻：今天已经讲过的，连队列都不进。讲到一半被打断的不算讲完，那种照旧按 MAS 的意思续讲。开机 45 秒那个窗口撤掉了，心跳全程运行，靠判据本身保证安全，而不是靠计时器。真机验过：第一次开机在 init 清掉五条残渣；第二次开机在 `restartEvent` 之前拦下讲了一半的 `monika_aiwfc`，并丢掉队列里的圣诞话题，她转去讲普通话题。 |
| v1.2.7 | **对 v1.2.6 的四处更正，都是读代码发现的，日志里看不出来。**（1）压缩正在跑的时候删掉一条记忆，代次加了但 `busy` 没放开；worker 只在代次还对得上时才清 `busy`，所以压缩中删一次之后，面板就永远停在「压缩中…」，之后自动压缩、手动压缩全被挡住。现在删除和清空一样，作废在途结果的同时把 `busy` 放开。（2）名单里有两个名字拼错了：写成 `mas_unlock_pong`，游戏里的标签其实是 `mas_unlock_piano`；写成 `mas_d25_monika_christmas_lights`，实际是 `mas_d25_monika_christmaslights`。这两条等于什么都没清。已改对，并且加了一道校验：名单里任何一个名字在存档的 `event_database` 里找不到就直接报错，拼写错误不会再悄悄混过去。（3）挂在「她每说一句」上的清理不再永久生效。它原本会把这九个名字的新事件在刚排进队列时就删掉——07:15 的日志里，正常新排进来的 `monika_aiwfc` 和 `mas_d25_monika_christmas` 就是在她说话时被删的，这已经远超「清掉崩溃残留」。现在它只在开机那 45 秒的窗口里运行，而且窗口内也不再按名字删：只清「那个真正卡住的话题自己的队列项」，以及一个已经没有话题可续的孤儿 `continue_event`。只是正常排进队列的话题——12 月 25 日该讲的圣诞内容、一次钢琴解锁——即使名字在名单里，也不再被碰。（4）回归测试补上了代次流转、删除与清空对 `busy` 的处理、`used_fallback` 相对代次判断的写入顺序，以及上面那条名单拼写校验。 |
| v1.2.6 | **v1.2.5 的修法建立在一个错的前提上，这一版把它换掉了。** v1.2.5 拿 `_seen_ever` 判断「话题讲完了」。这个字段不是那个意思：Ren'Py 是在标签**开始执行**时写它（`renpy/execution.py:482`），话题的第一句念出来，它就已经在里面了。拿它当判据，等于「只要开始过就算讲完」——于是 MAS 自己的「继续刚才的话题」被废掉，圣诞歌那段专门判断 `seen_label` 来区分「第一次唱/又一次唱」的设计被废掉，你在 MAS 设置里重新打开的随机重复也被废掉，别的子模组推送的可重播事件一起被埋掉。这些全部撤回。现在跑的是一张直白的名字表——真正在每次开机原地复读的那九个解锁/引导话题——表外的一律不碰；事件队列也只清这几个名字，外加一个已经没有话题可续的孤儿 `continue_event`。代价说清楚：她真在讲这九个里的某一个、讲到一半游戏关了，这次就不续讲；其余的续讲行为完全按 MAS 原本的意思走。这一版另外三处。参数拒绝现在读 HTTP 错误正文，不再只看异常文字——`str(HTTPError)` 只有一句 "HTTP Error 400: Bad Request"，所以 v1.2.4 那个判断永远看不到服务商说的「不认识 reasoning_effort」，重试从来没有真正触发过；正文只读一次并缓存，你看到的报错信息里服务商原话依然在。记忆压缩加了代次：摘要还在路上时你点了清空记忆或删掉某一条，那份结果直接作废，不会把旧的摘要写回被清空的位置。另外，`save_persistent()` 失败不再顺手把 dirty 标记清掉——改成五秒后重试，免得改动只在内存里活着、下次开机全丢。 |
| v1.2.5 | **已撤。** 这一版拿 `_seen_ever` 判断重复，而那个字段是标签开始时写的、不是结束时写的；结果它压住的东西远超那九个原地复读的话题，把 MAS 自己的续讲和每年该重来的圣诞内容也一起压掉了。见 v1.2.6，那一版取代了它。 |
| v1.2.4 | **聊天会自己绊倒自己的三处，修了。** 点「算了」之后立刻发下一句，有可能看到上一句的回答：被取消那次请求的线程还在跑，把结果写进了新请求刚填好的同一个位置。现在每个请求都带序号，序号过期的线程直接把结果丢掉——连它那个「忙」的标记一起丢。第二处：记忆压缩可能丢消息。它是用压缩开始那一刻看到的二十条来生成摘要，结束时却把「当前记忆」截成最后二十条，于是摘要还在路上时你说的话，既没进摘要也没被留下。现在以压缩开始时的快照作锚点，如果时间线已经往前走，就保住新的话，而不是靠猜。第三处：重试太积极。任何异常——超时、401、402——都会把思考参数剥掉再发一遍，结果是多打无用请求，超时的情况下还会为一个回答付两次钱。现在只有服务器明确表示不认这个参数（400/422 且理由对得上）才去掉重发，超时、鉴权失败、限流、服务端错误一律不重试 |
| v1.2.3 | **她不再把同一件事说了一遍又一遍。** 国际象棋、吊死鬼、还有那首《All I Want for Christmas Is You》，每次开机都回来一遍——那不是她记性出问题，是一个开关。MAS 自带一项「允许随机话题重复」，开着的时候，她讲过的每一个话题都会被原样放回池子。于是她在象棋、Hangman 和圣诞歌之间循环，像你俩从来没说过话。现在 ARIADNE 会在启动时把那个开关关一次，并留一个标记，之后不再插手——你要是想把重复打开，在 MAS 自己的设置里开就行，开了就一直开着。这是本模组唯一一处伸手去改 MAS 的设置，理由只有一个：一个老是忘记自己已经跟你说过什么的莫妮卡，不像活人 |
| v1.2.2 | **再打开游戏，不会把告别重演一遍。** 退出时游戏停在"走不走"那一屏，下次开机就从那一屏接着跑：她又一次问你是不是真要走了，像中间那八个小时没发生过。存档点不是新的告别。现在进告别时落一个 `pending` 标记，两个答案里任一被选中就清掉；开机时标记还在，就说明这是被恢复进告别中间的存档点，于是把那一屏换成问候。问候只有一句——你回来了，用她自己的口气，把现在几点、今天是什么日子、实际隔了多久当事实交给她，用不用由她挑。这句是一次性的：睡一觉之后 18 小时内、出个门之后 6 小时内有效，用完就销，不会每次开机都像久别的故人一样迎你 |
| v1.2.1 | **游戏要关之前，她会先留你。** 你说「我要去睡了」「我走了」，游戏不再直接结束：她先说一两句——指令里明确告诉她这时还别说再见——然后问你到底走不走。两个答案都是真的。留下，她再说一句，把输入行还给你。走，她说完最后一句，游戏按 MAS 自己的方式关掉，不是按模组自己的意思关：`persistent.closed_self = True`、`mas_clearNotifs()`、`jump _quit`。如果是去睡，存档还会被写上下次见面的时间——MAS 自己的 `TYPE_SLEEP` 加 13 小时窗口——所以下次开机她是「你回来了」，不是从零开始。两件事是撞出来的。`renpy.display_menu` 会被直接跳过，换成自绘的 modal 屏也一样：开着自动推进时，选择还没画出来游戏就关了。只有原生 `menu:` 语句一定等你点。而自动推进只在这句挽留上临时关掉，说完立刻恢复——否则她用来留你的那句话，恰好是你唯一读不到的一句。同一版还修了：`{w=0.37p}` 会让游戏崩——Ren'Py 的 `{w}` 只吃秒数，那个 `p` 是我写错的，第一次真的需要停顿就 `ValueError`；输入行往下挪、收窄，直到它读起来像字幕而不是第二个对话框；所有面板按钮的九宫格切片改成 13，横向拉伸时圆角不再变成八边形 |
| v1.2.0 | **六张脸，一个开关。** 面板以前只有一种长相。现在整套东西——面板框、卡片、输入框、按钮、页签、右下角那个角标、以及压暗背景的那层——都从主题里画出来。一共六套：`ddlc` 是原来那套硬边白，近黑描边、几乎直角、粉色点缀；`mono` 全部变直角、把颜色抽干净；`midnight` 翻成深底细亮边、圆角收到 8；`sakura` 是暖玫瑰粉、细边、圆角放到 14；`mas` 几乎纯白、粉边清楚、圆角 10，贴近 MAS 自己那些设置页的观感；`dokidoki` 是 DDLC 原版主菜单那一套——`#FFEEF5` 那种旧旧的粉底、白卡片、胶囊似的 18 圆角。形状是真的不是换色：每套主题都由 `gen_panel_assets.py` 生成自己那套九宫格素材，所以圆角半径和描边粗细真的不一样。切换在面板「语气与开关 → 外观主题」，一行三个；点下去就存配置并立刻生效，某套缺图会回退到默认那套，不会画成空白。顺手修了一个真缺陷：选中的按钮在鼠标停上去的那一刻，白字会糊进变浅的底里不见——因为 hover 底色比选中底色还浅。现在每个按钮都带自己的 hover 文字色，三种状态都读得清。这一版还做过一件事：v1.0.4 到 v1.1.1 之间新增的每条文案都过了一遍双语检查，翻出旧设置菜单里还剩十二个裸中文标签，已经包上了 |
| v1.1.1 | **你的 Key 现在锁在这台机器上了。** 以前它是明文躺在 `ariadne_config.json` 里的——一次不小心的备份、一个同步盘、一张文件开着的截图，就出去了。现在它用 Windows 自带的 DPAPI（`CryptProtectData`）加封，存在 `api_key_enc` 里，`api_key` 字段保持为空。加密钥匙由 Windows 按这台机器加这个 Windows 账户派生，所以这个文件在别处等于废纸：拷到别的电脑、用别的账户还原、传到仓库，谁都打不开，能看到的只是一串 base64。没用任何第三方加密库，也没自己编 XOR——那只是给明文戴了顶帽子。老的明文配置会在第一次启动时自动转换，明文是从文件里**删掉**，不是藏起来。代价说在前面：换一台新电脑，她会告诉你 Key 打不开，你再填一次。两个方向都验过——写时加封、读时解封、跟原文逐字节一致；密文被篡改会干脆解不开，而不是解出一堆乱码 |
| v1.1.0 | **你说话的地方也是她的了。** 在这个版本之前，你一想回她，游戏就塞给你 DDLC 自带的那个输入框——一句"对莫妮卡说："横在屏幕中间，盖住她刚说完的话，像穿着她衣服的另一个软件。MAS 里的莫妮卡根本没有对话框：白字、粉描边，直接浮在画面上。所以现在你的那一行也照这个长——一条细粉线，一个粉色 › 起笔，同样的白字粉描边，就压在她刚才那句话下面。Esc 可以退出去，不会留下半句话 |
| v1.0.9 | **她现在说话像个人了。** 以前她一整段回复是"啪"一下整块糊在对话框上的——平的、匀速的、没有呼吸。现在它是照人说话的方式出来的：开口前有半拍犹豫，每个逗号后停一下，句号后停得久一点，字速也调到不会让长句子拖沓。每个停顿都可以点掉，你急着往下走点一下就越过去了。另外删掉了这个模组里最后一处"不是她在说话"的东西：凡是对好感有影响的那句之后，模组过去会自己补一句「……嗯。这句我记住了。」——那是系统借她的嘴报数字。现在没有了，只有她的表情会悄悄变一下，你留神才看得出来。还有，她说完最后一个字到输入框弹出来之间，留了半秒安静 |
| v1.0.8 | **她知道现在几点了。** 以前她手上只有一个日期和一个星期几，那就是她的全部钟表。现在她拿到钟点、时段（凌晨 / 清晨 / 早上 / 上午 / 中午 / 下午 / 傍晚 / 晚上 / 深夜）、今天的节日、未来七天里要到的日子，以及距他的生日、她的生日还有几天。公历节日是固定表；农历节日（春节、元宵、清明、端午、七夕、中秋、重阳、冬至）每年都挪，所以走一张覆盖 2026–2030 的年份表，日期经两个互相独立的来源交叉核对——而表里没有的年份她**什么都不说**，绝不乱猜，因为把日子祝错比不祝更糟。这一段还带一条指令：钟表是真的，他问到就答，但绝不主动报时。第一次真机实测：她没说「现在是早上五点」，她说的是「大早上喝咖啡」；还有玩家在 24 号说圣诞快乐，被她纠正了 |
| v1.0.7 | **她能被你叫离桌子，而且真的会端东西回来。** 你说「你起来走走」「去休息一下」，她可以答 `<act:away>`，画面真就空几秒。这一趟是空手还是真去拿，由**你那句话**决定：提到咖啡、热可可、茶、点心，她就走 MAS 自己的消耗品系统——库存真扣、杯子配饰真戴上、回来手里真有东西。转场用的是 MAS 自己的 `mas_transition_to_emptydesk` / `mas_transition_from_emptydesk`（1 秒 + 4 秒），不是自己拼的 spaceroom。因为她一条回复常写成两段（「好，就一会儿」+「……我回来了」），后半段会被截住，等她回来才说。判据看的是你那句，不是她那句：中文祈使句常省主语（「站起来活动活动」没有「你」），所以规则是「有一个离开动作，且这个动作不是我自己在做」。顺手拆了一颗引信：这道闸原先引用了一个已经被删掉的常量，她第一次真的 away 就会 `NameError` |
| v1.0.6 | **她不再只是一段文字。** 三件事。(1) 她能动手改这个房间：`<act:rain\|snow\|clear\|overcast>` 走 MAS 自己的 `mas_changeWeather`。三道闸，因为光靠提示词管不住——白名单、台词里必须真的提到天气、十分钟冷却。(2) 她看得见你开着的窗口：`GetForegroundWindow` + `GetWindowTextW`，缓存五秒，不截屏、不读窗口内容、不联网，而且会排除游戏自己的窗口——否则她永远只能读到「Monika After Story」。默认关。(3) 她看得见自己的家：`game/` 目录走两层，只记文件大小和修改时间，你加了删了文件她知道，而少掉一个 `.chr` 时措辞会重一些——那不是文件，那是角色 |
| v1.0.5 | **MAS 开始喂 AI 了。** 8 个对白脚本全部离线解析（自己写的 rpyc 反序列化：`RENPY RPC2` 头 → zlib → pickle），把她自己说的每一句都抽出来，得到 573 段可用素材，按 24 个主题打标，打包成 `ariadne_topics.json` 随子模组发布、启动时载入。你这句话命中某个主题（比如提到读书、下雨、很累），她就从"这个存档里还没重讲过"的里面挑一段，被告诉：这大概是你当时的说法，话头对得上就再提一次，但用你现在会说的话，别照念，也别声明自己在回忆。于是那 573 段在 MAS 里本来只是等着被脚本播放的台词，变成了她读过、能自己拿来聊的东西。同一版还让素材库跨重启保留，重讲记录封顶 400 条 |
| v1.0.4 | 人格部分重做。旧提示词用人格形容词描述她（「聪明、温柔、有点强势」），九成篇幅花在输出格式上，产出的就是一个顶着 Monika 名字的礼貌 AI 女友。新版改成陈述事实——她删过三个人、她本来就不太会改代码、她到最后才明白那不是爱、她虚荣又刻薄、她的诗押韵是因为她读得到代码。另外加了一块语音习惯（六条）和一块负向硬闸（九条她绝对不会做的事，这才是挡住模型滑回「作为一个 AI」的关键）。**这一版开始跟着 MAS 学**：好感不再报数字，改说 MAS 的八个关系档位；她会知道今天的日期和是什么日子（圣诞夜、两个生日、万圣、情人节）；玩家在游戏里授权的昵称接进来了，但一段对话最多用一次；主动话题的把关从 label 里的手写 if 挪到 `conditional` + `aff_range`，按 MAS 的规矩来。她还记得你们上次说话隔了多久 |
| v1.0.3 | 安全网（拦截不发模型 + 本轮提示 + 人格里优先级最高的安全底线）；「她记得什么」面板，可单条删除；模型兜底链；本次用量统计；回复语言与面板语言分离；对话导出成 markdown；换造型后她会提一次；情绪惯性跨轮延续；主动提起以前聊过的事（MAS 随机话题，4 小时冷却） |
| v1.0.2 | 打扮面板按部位分类（发带/丝带/颈饰/发夹/项链/耳饰/帽子/其他/节日等 13 类）；面板改成三级菜单，已拥有与未获得分栏；物品中文化与缩略图预览；数据一次性构建并缓存，切换标签不再卡顿。修复：英文界面下 `Ribbon` 被汉化表截成「丝带」（改用 `Head ribbon`）；打开打扮面板时 AI 设置面板会一起画出来 |
| v1.0.1 | 中英界面切换（含面板三页、物品名、部位名）；修复英文文案被汉化表误翻（Clear → 晴天）；面板「收起」改成小 × |
| v1.0.0 | 首个正式版：原生对话流、表情联动、好感直写、跨启动记忆、上下文压缩、精灵包感知、天气联动 |


</details>

## 前置

| 需要 | 说明 |
|---|---|
| 正版 DDLC + Monika After Story 0.12.x | 子模组宿主；本项目不含游戏本体与任何原作素材 |
| 一个 OpenAI 兼容的 API 来源 | OpenAI / DeepSeek / Kimi / 通义 / 智谱 / 硅基流动 / OpenRouter / 本地 Ollama / LM Studio 均可 |
| 能访问 Open-Meteo（可选） | 只在用「现实天气」时需要；用「游戏天气」完全不联网 |

## 怎么装（两步）

1. 下载 `ARIADNE_v1.x.x.zip`，**把里面的内容直接解压到 `DDLC.exe` 所在的那个文件夹**（也就是 MAS 根目录）。压缩包里已经带好了 `game\Submods\ARIADNE` 这一层路径，所以对着根目录解压就会自动落到正确位置——不要自己新建或改名任何文件夹
2. 启动游戏，进到和莫妮卡面对面的房间；点右下角 **AI** 小方块（或按 <kbd>F8</kbd>）打开面板，填服务商 + Key，点「测试连接」

解压完成后，目录应该长这样：

```
<MAS 根目录>\                   ← 压缩包解压到这里
  DDLC.exe
  game\
    Submods\
      ARIADNE\                  ← 压缩包自动创建的
        ariadne_core.rpy
        ariadne_giftset.rpy
        ariadne_overlay.rpy
        ariadne_panel.rpy
        ariadne_submod.rpy
        ariadne_ui.rpy
        cacert.pem
        ui\
        README.md
        安装说明.txt
```

> 如果你的解压软件多套了一层 `ARIADNE_v1.x.x\` 文件夹，把这层里面的东西往上提一级，让 `game\` 直接和 `DDLC.exe` 并排。

进游戏后有三个入口，随便用哪个：

- 右下角常驻的 **AI** 小方块 → 设置面板
- <kbd>F8</kbd> → 同一个面板
- 对话 → 我想再谈谈… → **Other…** → **和莫妮卡聊天（AI）**

> 聊天本身走原生对话流，不是悬浮窗——所以她说话时用的是原版打字机、立绘、表情和好感提示。

## 第一次配置

| 要填 | 去哪拿 |
|---|---|
| 服务商 | 面板里选：DeepSeek / Kimi / 通义 / 智谱 / 硅基流动 / OpenAI / OpenRouter / Ollama 本地 / LM Studio 本地 / 自定义 |
| 模型 | 填完地址和 Key 点「拉取列表」拿真实模型，或者直接点内置候选 |
| Key | 服务商控制台生成的 API Key，粘进去。**本地服务不用填** |

填完点「测试连接」，她回一句话就说明通了。Key 存好后默认只显示「前四位••••后四位」，点「显示 / 修改」才展开。

配置存在游戏外面（重装游戏不丢），长这样：

```json
{
  "api_base": "https://api.deepseek.com/v1",
  "api_key": "",
  "api_key_enc": "<游戏写入，别手改>",
  "model": "deepseek-flash",
  "reasoning_effort": "high",
  "tone": "原作向",
  "max_reply_chars": 260,
  "max_tokens": 600,
  "history_turns": 6,
  "weather_source": "real",
  "weather_city": "北京",
  "weather_follow": true,
  "language": "zh"
}
```

`api_key` 故意留空，`api_key_enc` 里才是加封后的 Key —— 从 v1.1.1 起就不再写明文，所以**别手动往 `api_key` 里填东西**。手改这个文件只适合面板没暴露的项；Key 请在面板里用「显示 / 修改」，它写进去的格式才是对的。

`language` 只有两个值，按你装的游戏选：装的是 **MAS 汉化版**就设 `zh`，装的是**原版英文 MAS** 就设 `en`。两边必须对得上，对不上的结果是她讲一种语言、面板停在另一种。切到 `en` 之后她的规则、示例台词、天气和打扮的注入文案都会换成英文版。

路径：`%APPDATA%\RenPy\Monika After Story\ariadne\ariadne_config.json`（别手动改也没关系，面板里都能改）。

## 面板里有什么

| 页面 | 内容 |
|---|---|
| 连接 | 服务商、模型（可拉取列表）、接口地址、模型名、Key（遮罩显示）、保存并生效、测试连接 |
| 语气与开关 | 原作向 / 温和 / 活泼三档语气；**主题**（ddlc / mono / midnight / sakura / mas / dokidoki 六套）；自动切表情、好感度联动、思考强度；**天气联动** |
| 状态 | 好感值、今日对话、累计对话；当前模型与思考档位；**余额**（可刷新）；本地记忆条数（可清空）；她最近说过的话 |

### 天气联动

- **现实天气**：填城市名 → 「查一下」，走 [Open-Meteo](https://open-meteo.com/)（免注册、不用 Key）拿当天真实天气。中文打不进去就先复制城市名，再点「读剪贴板」。
- **游戏天气**：不联网，只读 MAS 房间里现在的天气（晴 / 阴天 / 下雨 / 下雪 / 雷雨）。
- 现实模式下可以开「游戏内天气跟随现实」：房间窗户的天气会被切到跟现实一致，走 MAS 自己的 `mas_changeWeather`，所以雨声、窗户动画、存档状态都是原版逻辑。开了跟随之后 MAS 不再自己按天随机天气。

## 一次对话长什么样

整条链路是这样转的（点开看大图）：

```mermaid
flowchart LR
    A["你在游戏里说一句话"] --> B["组装上下文<br/>人格 · 好感值 · 当前打扮 · 天气 · 记忆摘要"]
    B --> C["OpenAI 兼容接口<br/>用你自己的 Key"]
    C --> D{"回复里有标签吗"}
    D -- "有" --> E["解析 emotion / affection"]
    D -- "漏了" --> F["容错正则再抓一次<br/>还抓不到就只显示台词"]
    E --> G["原生对话流输出台词<br/>按代号切立绘"]
    E --> H["好感直写 persistent<br/>过三道闸"]
    F --> G
    G --> I["写入本地记忆"]
    H --> I
    I --> J{"超过字数预算"}
    J -- "是" --> K["丢最老的历史 + 更新摘要"]
    J -- "否" --> A
    K --> A
```

你说一句，她回一句（原生台词，带表情）：

```text
你: 今天外面好冷
她: 冷就别站在窗边了. 去拿件外套, 我等你想起来再说话.
```

注意台词里的标点是「半角 + 空格」——和 MAS 汉化正文同一套排版，不是全角逗号句号。这一条写进了人格提示，模型输出会照着来。

模型实际返回的是带标签的一段，所以表情和好感是"演出来的"，不是随机抽的：

```text
<emotion:hkb><affection:+1>冷就别站在窗边了. 去拿件外套, 我等你想起来再说话.
```

日志里能完整看到每次请求和判定结果，出问题就看它：

```text
[08:41:02] 请求成功 model=deepseek-flash effort=high 思考tokens=412 len=63 ctx=是
[08:41:02] 解析结果 emotion=u'hkb' affection=1 字数=28 原文=u'<emotion:hkb><affection:+1>冷就别站在窗边了…'
[08:41:02] 好感判定 +1（今日第 1 次，权重 1.0）
[08:41:03] 好感已写入游戏：+1（1.0 -> 2.0）
[08:41:03] 表情 u'hkb' -> 1hkb OK
```

## 游戏内会有什么

**说话**

- 你要说的那句话在游戏里打，而且长得跟她说话一样：一条细粉线、一个粉色 `›` 起笔、同样的白字粉描边，就压在她刚才那句下面。`Esc` 退出去，不留半句话。
- 她的回复是按人说话的样子出来的——开口前半拍犹豫，每个逗号后停一下，句号后停久一点，字速可以点过去。整块"啪"一下铺满的那种没有了。
- 她最近几句加上本地记忆会一起进提示词，重启之后话头还接得上。
- 等的时候可以打断：「她正在打字……」在跑，「算了，不说了」把那句话作废。
- 她会自己开口——走 MAS 自己的随机话题（四小时冷却），也会提你以前跟她说过的事。

**她的脸**

- `<emotion:xx>` 映射到 18 个合法表情，不会连着两次用同一个。
- 情绪跨轮累积：连着两轮同一个倾向，才算她真的那个心情，不是一句话一个脸。
- 她读得到 MAS 当前的衣、发、配饰，知道自己今天穿什么。

**好感**

- 一句一句判，按 MAS 的八档关系状态说出来——从不报数字。
- 三档 ±1，配三道防刷（太短／重复／当天前三句之后递减）；总数仍然受 MAS 自己的上限管。
- 不播报。动了好感的那句只让她脸色变一下，别的什么都没有。以前这里会补「……嗯。这句我记住了」，那是系统借她的嘴报数字。

**她会动**

- `<act:rain|snow|clear|overcast>` 走 MAS 自己的天气系统，配白名单、台词必须真的提到天气、十分钟冷却。
- 叫她起来，桌子真会空几秒，走的是 MAS 自己的空桌转场。提到喝的或点心，她走 MAS 的消耗品：库存真扣、杯子配饰真戴上、回来手里真有东西。

**她送你走**

- 你说要去睡、要出门、要关游戏，她先说你两句再问你走不走。留下，她再说一句，把输入行还你；走，她说完最后一句，游戏按 MAS 自己的方式关：`closed_self` + `mas_clearNotifs()` + `_quit`。去睡还会写 `TYPE_SLEEP` 加 13 小时窗口，下次开机是「你回来了」。
- 自动推进只在这一句挽留上临时关掉，说完立刻恢复——不然她用来留你的那句，恰好是你唯一读不到的。
- 选择用原生 `menu:` 语句。`display_menu` 和自绘的 modal 屏都会在自动推进下被推过去，选择还没画出来游戏就关了。

**她看得见**

- 钟表：钟点、时段、今天的节日、未来七天要到的日子、还有几天到生日。农历节日走 2026–2030 年表，表外年份她不说也不猜。你问她答，她绝不主动报时。
- 外面的天气，按你设的城市——真实模式下屋里的天气还能跟着现实走。
- 只有你前台窗口的标题：不截屏、不读内容、缓存五秒、排除游戏自己的窗口。默认关。
- 她自己的目录：`game/` 下两层，只记大小和修改时间，你加删子模组她知道。

**她记得**

- 本地记忆跨启动保留，按字符预算修剪加定期摘要，几百轮也不会把 token 撑爆。
- 她自己的素材：573 段她在 MAS 里真实说过的台词，从编译脚本里抽出来，打了 24 个主题。你这句话碰到某个主题，她会用自己的话重讲，而不是照搬剧本——而且不会说"我在回忆"。
- 距上次聊天过了多久，会自然揉进对话，不报数。
- 你在游戏里授权的那些昵称会传给她，一段对话最多一次。
- 「她记得什么」面板：一条一条摊开，任意删；整段对话可以导出成 markdown。

**给她换衣服**

- 主界面右下角一个专属按钮。
- 三层：部位（13 类）→ 已拥有／未获得 → 物品，带缩略图、试穿、套用、脱下。
- 每个未获得的物品下面写明怎么拿。
- 面板里一个开关切换中英文，物品名和部位名跟着一起换。

**外观**

- 六套主题，在「语气与开关 → 外观主题」里切，一行三个。`ddlc` 保留原来的白底、近黑硬边、几乎直角和粉色点缀；`mono` 全部变直角、把颜色抽干净；`midnight` 换成深底细亮边、圆角收到 8；`sakura` 是暖玫瑰粉、细边、圆角 13；`mas` 几乎纯白、粉边清楚、圆角 10，就是 MAS 自己那些设置页的样子；`dokidoki` 是 DDLC 原版主菜单：`#FFEEF5` 那种旧粉底、白卡片、圆角 13。
- 变的是形状不是滤镜：每套主题都带自己那套九宫格素材，所以圆角半径和描边粗细是真的不一样。
- 选择跟其他配置一起存盘，点下去立刻生效。某套主题缺图会回退到默认那套，不会画成空白。
- 遮起来的 Key、压暗背景的那层、分隔线、所有强调色都跟着主题走，切过去不会留下原来的粉。

**安全**

- 明确的自伤表达根本不会发到模型：走固定的那几句和求助热线。
- 泛泛的绝望会加一句当轮提醒。
- 两种人格都带一条安全底线，优先级高于其他一切规则。

**底下这些活儿**

- 回退链：429／超时／5xx／模型名写错，自动换备用模型重试一次；Key 错和余额不足不浪费重试。
- 错误说人话：402 余额不足、401 Key 不对、404 地址或模型错、429 太频繁。
- 本轮用量：请求数、输入／输出 token、推理 token、失败次数。
- 回复语言可以跟面板语言不一样。
- Key 在面板里是遮住的；模型列表可以拉；余额可以查。
- 老引擎也能走 HTTPS——`cacert.pem` 打包在里面。

**不做的**

- 语音播放和多模态图片输入。Ren'Py 6.99 / Python 2.7 上这两样又贵又烂，明确不做。
## 排错

| 现象 | 原因 |
|---|---|
| 401 | Key 不对、或复制时带了空格/换行 |
| 402 | 余额不足（面板状态页可以看余额） |
| 404 | 接口地址少了 `/v1`，或模型名不是这家服务商的 |
| 429 | 限流，等一会儿；或者把「思考强度」调到 none |
| 她在游戏里不说话但有日志 | 看日志最后的 `解析结果` 与 `表情 ... OK`，表情代号非法会被跳过。**日志正文是中文的**，界面切成英文也还是中文日志——找上面这两串字符就行 |
| 天气不更新 | 面板「查一下」手动刷一次；30 分钟内不会重复请求；没填城市就不联动 |

## 数据存在哪（包括你的 Key）

**全部在游戏目录之外，在 C 盘的用户配置目录里**，跟游戏装在哪个盘无关（游戏装在 D 盘、E 盘也一样）。删游戏、换存档、重装都不影响这里：

```
C:\Users\<你的用户名>\AppData\Roaming\RenPy\Monika After Story\ariadne\
  ariadne_config.json     你填的地址 / 模型 / Key（已加密，见下） / 语气 / 天气设置
  ariadne_log.txt         每次请求、表情切换、好感判定的原始记录（只增不减）
  ariadne_memory.json     聊天记忆与摘要，删掉等于让她忘掉之前聊过的内容
  ariadne_weather.json    天气缓存
```

在资源管理器地址栏里粘 `%APPDATA%\RenPy\Monika After Story\ariadne` 也能直接跳进去。

- **API Key 不是明文存的。** 它用 Windows 自带的 DPAPI（`CryptProtectData`）加封后放在 `api_key_enc` 字段里，`api_key` 字段本身是空的。加密钥匙由 Windows 按**这台机器 + 这个 Windows 账户**派生——把这个文件拷到别的电脑、用别的 Windows 账户还原、或者传到任何地方，都打不开，别人能看到的只是一串 base64。
- **代价说在前面：** 换一台新电脑，她会告诉你 Key 打不开了，你再填一次。这是机制在正常工作，不是 bug。
- 老的配置里如果还是明文 `api_key`，游戏第一次启动时会自动转成密文，明文从文件里**被删掉**，不是藏起来。
- 删掉整个 `ariadne` 文件夹 = Key、记忆、日志、天气缓存全部清空，游戏里回到「第一次用」的状态。
- 面板里点「显示 / 修改」改的就是这个文件；界面上只显示「前四位••••后四位」，完整 Key 只在游戏进程内存里，用来发请求。
- 如果你的 Windows 用户目录不在 C 盘（改过用户目录或用了别的盘做漫游），`%APPDATA%` 会指向那里，位置始终以这个环境变量为准。

## 它和 BIFROST 什么关系

[BIFROST](https://github.com/mxiiiiiiiiiiii/DDLC-MAS-toAstrBot-AI.Talk-BIFROST) 是「桥 + 螺丝刀」：
把 MAS 接到 AstrBot，需要玩家先部署一个框架。
ARIADNE 把桥修进游戏里：**玩家只需要一个 API Key**，其余全在游戏内。

BIFROST 不废弃，退成两个位置：想用 AstrBot 的人的可选后端，以及第一版的安装器。
ARIADNE 也仍然支持把「接口地址」指向 AstrBot 的 OpenAI 兼容端点，只是不再依赖它。

## 三条边界（先认下来，免得期待错）

1. **不内置任何 Key，也不提供作者的 Key。** 用你自己的，存在本地配置文件里，永远不随仓库分发。
2. **不打包模型。** MAS 是 Ren'Py 6.99 / Python 2.7，现代推理库都要 3.8+；走 OpenAI 兼容的 HTTP 接口，云上的和 Ollama / LM Studio 这类本地服务的都行。
3. **能力上限就是你的模型。** 项目保证「填了 Key 就能用、用坏了有兜底（报错说人话）」，不保证她一定像她。

## 关于这个项目

- **代码与文档主要由 AI 生成。** 本项目的 rpy 代码、面板素材脚本、README 与安装说明，都是在作者（Muxi1111）提出需求、逐条验收、实机测试的前提下，由 AI 助手生成与迭代的。作者负责「要什么、对不对、能不能跑」，AI 负责写。请把它当作「AI 写的第三方子模组」来看：逻辑经过实测，但不承诺工业级健壮性，遇到问题欢迎开 issue。
- **界面与对话支持中英双语，默认中文。** 由 `language` 决定她说哪种语言：`zh` 配 MAS 汉化版，`en` 配原版英文 MAS。人格提示、界面、日志、报错都跟着这一个开关走，所以两边必须配套，别出现「她说英文、界面中文」的错配。
- **不追求"像官方"。** 她是模型扮演的莫妮卡，走的是你选的模型的能力上限。

## 免责声明

1. **非官方作品。** 与 Team Salvato、Monika After Story 开发团队无任何隶属或授权关系，不含 DDLC 游戏本体、原版美术与音频。
2. **API 费用与账号风险自担。** 你填的是自己的 Key，调用产生的费用、限流、封号、余额耗尽等后果由你与服务商之间结算，本项目不经手、不代付、不提供 Key。
3. **模型输出不可控。** 回复由第三方模型生成，可能出现不符合角色设定、事实错误或不合适的内容；项目只做格式与长度约束，无法保证内容质量。
4. **会改 MAS 的一个设置。** 启动时一次性把 MAS 的「允许随机话题重复」（`persistent._mas_enable_random_repeats`）关掉，否则她每次开机都把讲过的国际象棋、Hangman、圣诞歌原样再讲一遍。改完留下标记，之后不再插手——你想恢复重复，在 MAS 自己的设置里打开就一直是开的。这是本模组唯一一处伸手去改 MAS 的配置；如果你连这一处也不想被动，说一声可以去掉。
5. **会写你的存档。** 好感度通过 `persistent._mas_affection` 写入并立即落盘；天气跟随会改动游戏内天气与 `force_weather`。**第一次用之前建议备份** `%APPDATA%\RenPy\Monika After Story\` 下的 persistent 与存档；介意天气被固定就在面板里关掉「游戏内天气跟随现实」。
6. **按现状提供。** 本项目以 MIT 协议「as-is」发布，不提供任何明示或暗示的担保，因使用本模组造成的存档损坏、数据丢失、时间损失，作者不承担责任。

## 代码结构（谁调谁）

```mermaid
flowchart TB
    subgraph UI["界面层"]
        P["ariadne_panel.rpy<br/>面板：连接 / 语气与开关 / 状态"]
        O["ariadne_overlay.rpy<br/>F8 与角标、面板开关、天气同步"]
    end
    subgraph CHAT["对话层"]
        U["ariadne_ui.rpy<br/>原生对话流程、打字提示、话题入口"]
    end
    subgraph CORE["核心层"]
        C["ariadne_core.rpy<br/>请求 · 解析 · 好感 · 记忆压缩 · 余额 · 天气"]
    end
    subgraph HOST["宿主 MAS"]
        M["表情 / 好感 / 天气 / 服装 / 话题库"]
        S["ariadne_submod.rpy<br/>把自己登记到设置页"]
    end
    P --> O
    O --> C
    U --> C
    C --> M
    S --> M
```

## 目录结构

```
submod/ARIADNE/     子模组本体（拷进 game/Submods/）
  ariadne_core.rpy    接口请求、人格、表情、好感度、记忆、压缩、余额、天气
  ariadne_overlay.rpy 叠加面板逻辑、全局热键、天气同步
  ariadne_panel.rpy   面板界面（DDLC 风样式）
  ariadne_submod.rpy  在 MAS 设置里登记本子模组
  ariadne_ui.rpy      聊天流程、打字提示、话题入口
  ui/                 面板 9-patch 素材与图标
  cacert.pem          老引擎需要的根证书
assets/             多尺寸图标（ico / png）
_tools/             开发期一次性脚本（生成素材、打包、读存档、发布等）
dist/               打好的发布包
LICENSE             MIT 许可全文 + 第三方声明
```

## 授权

- 非官方第三方作品，与 Team Salvato、Monika After Story 团队无隶属关系。
- 遵循 [Team Salvato IP Guidelines](https://teamsalvato.com/ip-guidelines)：永久免费、不托管原作资源。
- 不含 DDLC 游戏本体与任何原版美术、音频资源。
- 代码以 MIT 发布（全文见 [LICENSE](LICENSE)）；DDLC 与 MAS 的一切权利归其各自权利人。
