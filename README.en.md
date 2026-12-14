# Siamese Transcript (interview-transcript-zh-pdf)

<p align="center">
  <img src="assets/banner.png" width="90%" alt="Siamese Transcript — A pixel-art Siamese cat wearing studio headphones transcribing a podcast at a desk">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <strong>English</strong> · <a href="#installation">Install</a> · <a href="#usage">Usage</a> · <a href="LICENSE">MIT</a>
</p>

> An Agent Skill for **Antigravity / Claude Code / Codex / Cursor** that turns any English or bilingual **podcast, interview, roundtable, fireside chat, or local audio/video recording** into a faithful, full-length, minimalist monochrome **A4 Chinese PDF transcript** — preserving English technical terms and protecting OOV hotwords from ASR errors.

### A4 PDF Output Preview

![PDF Preview](./examples/preview_page1.png)

---

## Why This Skill?

Most YouTube/podcast agent skills stop at *"fetch captions → dump a short Markdown summary."* For deep technical reading, that workflow breaks down in four places:

| Pain Point | Typical Digest Skill | `interview-transcript-zh-pdf` |
| :--- | :--- | :--- |
| **Only a screenshot or topic** | Requires an exact YouTube URL; breaks on IP rate limits | Locates the original official episode from a screenshot, article, or topic; expands full web transcripts to avoid preview truncation |
| **Summaries drop crucial nuance** | Outputs TL;DR bullets only | Full, unabridged Chinese translation for 30 min – 2h+ talks (parallel chunked translation for marathon episodes) |
| **Noisy ASR & missing speakers** | Copies raw auto-captions verbatim | Restores host/panelist speaker turns, fixes domain ASR errors from context, and preserves original English technical terms |
| **Local long recordings & OOV terms** | Requires paid SaaS or fails | Built-in **3-tier routing** + local `mlx-whisper` / `faster-whisper` + **bidirectional hotword protection** |

---

## 3-Tier Input Architecture

```text
Input (Link / Screenshot / Topic / Local Audio & Video)
  │
  ├── Tier 1: Official Web Transcript / Captions (Substack, Podcast site, YouTube)
  │           └── Zero-cost full text extraction (browser fallback for JS toggles)
  │
  ├── Tier 2: Short Local Audio/Video (<= 15 min)
  │           └── Native Multimodal Audio Listening (e.g., Gemini hears raw acoustics)
  │
  └── Tier 3: Long Local Audio/Video (> 15 min ~ 2h+)
              └── scripts/transcribe_local.py (mlx-whisper / faster-whisper + --hotwords)
                    │
                    ▼
   [ Chaptering + Speaker Attribution + Disciplined ASR Post-Correction + ZH Translation ]
                    │
                    ▼
   [ resources/template.html + scripts/render_pdf.sh (Headless Chrome/Chromium) -> A4 PDF ]
```

---

## Bidirectional Hotword Protection (Inspired by KeyASRBench)

In real-world speech recognition, even when overall WER/MER is low, whole-phrase **Keyword Error Rate (KER)** on product names, technical terms, versions, and new OOV entities remains high (see [KeyASRBench, arXiv:2611.10852](https://arxiv.org/abs/2611.10852)). Meanwhile, downstream LLMs can easily **over-correct** newly coined terms back into older, higher-prior words (e.g., rewriting `OpenClaw` into `OpenCloud`).

`scripts/transcribe_local.py` implements **bidirectional hotword protection**:
1. **Upstream biasing**: `--hotwords` / `--hotwords-file` injects OOV terms, brand names, and guest names into Whisper's `initial_prompt`.
2. **Downstream protection**: Writes a `=== HOTWORDS / PROTECTED TERMS ===` header into the transcript so the downstream LLM post-correction pass preserves protected terms instead of overwriting them.

### Real-World Podcast ASR Post-Correction Examples

Even on official transcripts of popular English technical podcasts (e.g., Latent Space, AI Engineer CODE), domain terms frequently suffer from phonetic substitutions. This skill restores them using Show Notes, context, and domain verification:

| Raw ASR Transcript | Corrected Term | Context / Error Type |
| :--- | :--- | :--- |
| `ready to team-foot / input the models` | **`dogfood`** | Internal engineers testing models pre-launch |
| `kill Suitebench` / `Sweet Ben` | **`SWE-bench`** | Software engineering benchmark acronym |
| `It2b and It4b` / `PLD` | **`E2B / E4B` & `PLE`** | Gemma 3n effective parameters & Per-Layer Embeddings |
| `tons of one piece teams` | **`1P` (First-Party)** | Internal first-party product teams (homophone) |
| `Product, not lead code` | **`Product, not LeetCode`** | Engineering hiring discussion |
| `flashlight models` | **`Flash-Lite`** | Lightweight Gemini model tier |
| `Thanks, Lux` | **`Thanks, swyx`** | Podcast host handle |

---

## Installation

### 1. Install the Skill

**Option A: Clone into your agent's global skills directory**

```bash
# Antigravity / Codex
git clone https://github.com/GuanZhengPM/interview-transcript-zh-pdf.git \
  ~/.agents/skills/interview-transcript-zh-pdf

# Claude Code
git clone https://github.com/GuanZhengPM/interview-transcript-zh-pdf.git \
  ~/.claude/skills/interview-transcript-zh-pdf
```

**Option B: Install via `skills.sh`**

```bash
npx skills add GuanZhengPM/interview-transcript-zh-pdf
```

### 2. (Optional) Set Up Local ASR Environment

For public web transcripts, no Python packages are required (only Google Chrome / Chromium is needed for headless PDF rendering).  
To transcribe **local long audio/video recordings offline**, run the setup script once to create an isolated `.venv`:

```bash
cd ~/.agents/skills/interview-transcript-zh-pdf
bash ./scripts/setup.sh
```

- **Apple Silicon macOS (`arm64`)**: Installs `mlx-whisper` + `imageio-ffmpeg` (Metal GPU acceleration, defaults to `whisper-large-v3-turbo`).
- **Linux / Intel macOS**: Installs `faster-whisper`.

---

## Usage

Once installed, trigger naturally in Antigravity, Claude Code, or Codex:

- **From a screenshot or topic**:
  > Find the original interview behind this screenshot and generate a full Chinese transcript PDF, keeping English technical terms like Gemini and Google.
- **From a podcast or YouTube URL**:
  > Use `interview-transcript-zh-pdf` to turn this episode into a Chinese PDF: `<URL>`
- **From a local recording with protected hotwords**:
  > Transcribe `/path/to/roundtable.m4a` into a Chinese PDF and protect these terms: `KeyASRBench, iPhone Duo, OpenClaw, Antigravity`.

### Standalone Script Usage

```bash
# 1. Local ASR transcription with hotword protection
./.venv/bin/python ./scripts/transcribe_local.py \
  /path/to/audio.mp3 -o /tmp/transcript.txt \
  --hotwords-file ./examples/hotwords.example.txt \
  --prompt "AI Engineer roundtable on post-training and evals"

# 2. Render HTML to minimalist A4 PDF
bash ./scripts/render_pdf.sh /tmp/transcript_zh.html /tmp/output.pdf
```

---

## Repository Structure

```text
interview-transcript-zh-pdf/
├── SKILL.md                     # Agent Skill workflow and guidelines
├── README.md                    # Chinese documentation
├── README.en.md                 # English documentation
├── LICENSE                      # MIT License
├── .gitignore
├── assets/
│   └── banner.png               # Pixel-art Siamese cat desk banner
├── resources/
│   └── template.html            # Minimalist monochrome A4 Chinese PDF template
├── scripts/
│   ├── setup.sh                 # One-command local ASR virtualenv setup
│   ├── transcribe_local.py      # Local ASR with bidirectional hotword protection
│   └── render_pdf.sh            # Cross-platform Chrome/Chromium headless PDF renderer
└── examples/
    ├── preview_page1.png        # Full-page A4 monochrome PDF preview
    └── hotwords.example.txt     # Example hotwords file
```

## License

MIT License.
