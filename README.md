<p align="right"><a href="#english">English</a> · <a href="#中文">中文</a></p>

<a id="english"></a>

# ARIADNE · an AI chat submod for Monika After Story

<p align="center">
<img alt="release" src="https://img.shields.io/badge/release-v1.0.3-0f6b3f">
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

## Status

**v1.0.3.**

- [x] Architecture and boundaries settled (rationale in "Three hard limits" and "Code layout" below)
- [x] HTTPS requests (`cacert.pem` is bundled so the old engine can still reach the network)
- [x] Dialogue hook + native typewriter output (her reply is something she actually "says")
- [x] In-game overlay panel: Connection / Tone & toggles / Status, opened with F8 or the corner badge
- [x] Emotion mapping (18 valid sprite codes) + affection in three tiers with three guards, written straight into MAS's own affection value
- [x] Key masking, model list fetching, balance query
- [x] Local memory across launches, context compaction (long chats will not blow the token budget)
- [x] Spritepack awareness (she can see what she is wearing)
- [x] Interruptible waiting ("never mind, forget it")
- [x] Registered in MAS Settings → Submods as `Ariadne v1.0.3 by Muxi1111`
- [x] Weather integration (real-world weather or in-game weather; in real mode the room weather can follow reality)
- [x] Chinese/English UI switch: one toggle in the panel, and item names, slot names and hints all follow
- [x] Look panel: a dedicated button at the bottom right of the main screen, a three-level menu by body slot (category → owned/locked → items), with try-on / apply / discard, and the unlock method printed under locked items
- [x] Crisis safety net: clear self-harm talk never reaches the model — it gets fixed lines and helplines instead; plain despair adds a per-turn nudge; both personas carry a safety floor that outranks every other rule
- [x] "What she remembers" panel: the local memory laid out line by line, delete any single entry
- [x] Model fallback chain: 429 / timeout / 5xx / wrong model name retry automatically on a fallback model; key and balance errors do not waste the retry
- [x] Session usage counters (requests, input/output tokens, reasoning tokens, failures)
- [x] Reply language can differ from the panel language
- [x] Export the remembered conversation as a markdown file into the save directory
- [x] Mood carried across turns: two turns leaning the same way count as her actual mood, not just one line's expression
- [x] She can bring up something you told her before, as one of MAS's own random topics (4-hour cooldown)
- [ ] Voice playback and multimodal image input: not worth the cost on the old engine (Ren'Py 6.99 / Python 2.7) — **explicitly out of scope**

## Changelog

| Version | What changed |
|---|---|
| v1.0.3 | Crisis safety net (intercept before the model + per-turn nudge + a persona safety floor that outranks other rules); "what she remembers" panel with per-line delete; model fallback chain; session usage counters; reply language decoupled from panel language; markdown export of the remembered conversation; a cue when you change her outfit; mood carried across turns; a random topic where she brings up something you told her before |
| v1.0.2 | Look panel reorganized by body slot (13 categories: ribbon / thin ribbon / choker / hair clip / necklace / earrings / hat / other / holiday …); panel rebuilt as a three-level menu with owned and locked split apart; Chinese item names and thumbnail preview; all data built once and cached, so switching tabs no longer stutters. Fixes: `Ribbon` was hijacked by the Chinese translation table and rendered as 丝带 (now `Head ribbon`); the AI settings panel no longer draws itself when the Look panel opens |
| v1.0.1 | Chinese/English UI switch (panel pages, item names, slot names); fixed English strings being hijacked by the Chinese translation table (Clear → 晴天); panel "hide" became a small × |
| v1.0.0 | First release: native dialogue flow, emotion mapping, direct affection writes, memory across launches, context compaction, spritepack awareness, weather integration |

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

## 状态

**v1.0.3。**

- [x] 架构与边界确认（取舍见本文「三条边界」与「代码结构」两节）
- [x] HTTPS 请求（随包附 `cacert.pem`，老引擎也发得出去）
- [x] 台词钩子 + 原生打字机输出（回复就是她自己"说"出来的一句话）
- [x] 游戏内叠加面板：连接 / 语气与开关 / 状态三页，F8 或右下角角标呼出
- [x] 表情联动（18 个合法立绘代号）+ 好感度三档三闸，直接写进 MAS 原生好感值
- [x] Key 遮罩、模型列表拉取、余额查询
- [x] 跨启动本地记忆、上下文压缩（长聊不爆 token）
- [x] 精灵包感知（她现在穿的什么，她看得见）
- [x] 等待可中断（「算了，不说了」）
- [x] 在 MAS 设置 → 子模组页登记为 `Ariadne v1.0.3 by Muxi1111`
- [x] 天气联动（现实天气 / 游戏天气二选一，现实模式下房间天气可跟着现实变）
- [x] 中英界面切换：面板里一键切换，物品名、部位名、提示文案全部跟随
- [x] 打扮面板：主界面右下角独立按钮，按部位三级分类（类别 → 已拥有/未获得 → 物品），支持试穿 / 应用 / 还原，未获得的写明获取方式
- [x] 安全网：明确的自伤表达不发给模型，改走固定台词 + 热线；普通绝望会给本轮加一句提示；两套人格里都写了优先级最高的安全底线
- [x] 「她记得什么」面板：本地记忆逐条摊开，可单条删除
- [x] 模型兜底链：429 / 超时 / 5xx / 模型名错自动换备用模型；Key 和余额问题不浪费这次重试
- [x] 本次用量统计（请求次数、输入输出 token、思考 token、失败次数）
- [x] 回复语言可与面板语言分开
- [x] 把记住的对话导出成 markdown，落在存档目录
- [x] 你给她换了造型，她会顺口提一次
- [x] 情绪惯性：连着两轮同方向才算她现在的心情，不只是一句话的脸色
- [x] 她会主动提起你以前讲过的事，走 MAS 自己的随机话题池（4 小时冷却）
- [ ] 语音朗读、多模态看图：老引擎（Ren'Py 6.99 / Python 2.7）上收益不成比例，**明确不做**

## 更新记录

| 版本 | 内容 |
|---|---|
| v1.0.3 | 安全网（拦截不发模型 + 本轮提示 + 人格里优先级最高的安全底线）；「她记得什么」面板，可单条删除；模型兜底链；本次用量统计；回复语言与面板语言分离；对话导出成 markdown；换造型后她会提一次；情绪惯性跨轮延续；主动提起以前聊过的事（MAS 随机话题，4 小时冷却） |
| v1.0.2 | 打扮面板按部位分类（发带/丝带/颈饰/发夹/项链/耳饰/帽子/其他/节日等 13 类）；面板改成三级菜单，已拥有与未获得分栏；物品中文化与缩略图预览；数据一次性构建并缓存，切换标签不再卡顿。修复：英文界面下 `Ribbon` 被汉化表截成「丝带」（改用 `Head ribbon`）；打开打扮面板时 AI 设置面板会一起画出来 |
| v1.0.1 | 中英界面切换（含面板三页、物品名、部位名）；修复英文文案被汉化表误翻（Clear → 晴天）；面板「收起」改成小 × |
| v1.0.0 | 首个正式版：原生对话流、表情联动、好感直写、跨启动记忆、上下文压缩、精灵包感知、天气联动 |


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
  "api_key": "在这里填你自己的 Key",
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

`language` 只有两个值：`zh`（默认，配 MAS 汉化版）和 `en`（English，配原版英文 MAS）。切到 `en` 之后她的规则、示例台词、天气和打扮的注入文案都会换成英文版 —— 注意英文版要和英文 MAS 配套，否则她会说英文而界面是中文。

路径：`%APPDATA%\RenPy\Monika After Story\ariadne\ariadne_config.json`（别手动改也没关系，面板里都能改）。

## 面板里有什么

| 页面 | 内容 |
|---|---|
| 连接 | 服务商、模型（可拉取列表）、接口地址、模型名、Key（遮罩显示）、保存并生效、测试连接 |
| 语气与开关 | 原作向 / 温和 / 活泼三档语气；自动切表情、好感度联动、思考强度；**天气联动** |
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

| 机制 | 说明 |
|---|---|
| 情绪联动 | 回复带 `<emotion:xx>`，映射 18 个合法立绘代号，两句不重复 |
| 好感度 | 判定「这句话她会不会喜欢」，三档 ±1，三道闸防刷分（太短 / 复读 / 每日前三次递减），总量仍走 MAS 原生上限 |
| 台词连贯 | 钩住她刚说过的话 + 本地记忆一起喂给模型，回答接得上话头，重启游戏也记得 |
| 打扮感知 | 读 MAS 当前的服装、发型、配饰，她知道今天自己穿成什么样 |
| 上下文压缩 | 按字数预算裁剪历史 + 定期摘要，聊到几百轮也不会把 token 撑爆 |
| 天气联动 | 现实天气或游戏内天气二选一，现实模式下房间天气也能跟着现实改 |
| 等待反馈 | 请求中屏幕上有「她正在打字……」，等不下去可以点「算了，不说了」作废这条 |
| 错误提示 | 402 余额不足 / 401 Key 不对 / 404 地址或模型名错 / 429 限流，都直接说人话 |

## 排错

| 现象 | 原因 |
|---|---|
| 401 | Key 不对、或复制时带了空格/换行 |
| 402 | 余额不足（面板状态页可以看余额） |
| 404 | 接口地址少了 `/v1`，或模型名不是这家服务商的 |
| 429 | 限流，等一会儿；或者把「思考强度」调到 none |
| 她在游戏里不说话但有日志 | 看日志最后的 `解析结果` 与 `表情 ... OK`，表情代号非法会被跳过 |
| 天气不更新 | 面板「查一下」手动刷一次；30 分钟内不会重复请求；没填城市就不联动 |

## 数据存在哪（包括你的 Key）

**全部在游戏目录之外，在 C 盘的用户配置目录里**，跟游戏装在哪个盘无关（游戏装在 D 盘、E 盘也一样）。删游戏、换存档、重装都不影响这里：

```
C:\Users\<你的用户名>\AppData\Roaming\RenPy\Monika After Story\ariadne\
  ariadne_config.json     你填的地址 / 模型 / Key（明文） / 语气 / 天气设置
  ariadne_log.txt         每次请求、表情切换、好感判定的原始记录（只增不减）
  ariadne_memory.json     聊天记忆与摘要，删掉等于让她忘掉之前聊过的内容
  ariadne_weather.json    天气缓存
```

在资源管理器地址栏里粘 `%APPDATA%\RenPy\Monika After Story\ariadne` 也能直接跳进去。

- **API Key 就在 `ariadne_config.json` 的 `api_key` 字段里，明文存储，没有加密。** 所以别把这个文件发给别人、别传到网盘或仓库；它和其他三个文件一样，都不在发布包和 git 仓库里（`.gitignore` 已排除）。
- 删掉整个 `ariadne` 文件夹 = Key、记忆、日志、天气缓存全部清空，游戏里回到「第一次用」的状态。
- 面板里点「显示 / 修改」改的就是这个文件；界面上只显示「前四位••••后四位」，文件里始终是完整明文。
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
4. **会写你的存档。** 好感度通过 `persistent._mas_affection` 写入并立即落盘；天气跟随会改动游戏内天气与 `force_weather`。**第一次用之前建议备份** `%APPDATA%\RenPy\Monika After Story\` 下的 persistent 与存档；介意天气被固定就在面板里关掉「游戏内天气跟随现实」。
5. **按现状提供。** 本项目以 MIT 协议「as-is」发布，不提供任何明示或暗示的担保，因使用本模组造成的存档损坏、数据丢失、时间损失，作者不承担责任。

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

## 目录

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
