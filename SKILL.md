---
name: interview-transcript-zh-pdf
description: >-
  Locate the original source of a podcast, interview, roundtable (圆桌), or fireside chat
  (from a link, topic, screenshot, or local audio/video file), acquire the full transcript
  (via official web transcript, native multimodal audio listening, or local ASR with
  bidirectional hotword protection), fix ASR errors, restore speaker turns, translate into
  fluent Chinese while preserving English technical terms, and export a publication-grade
  A4 PDF. Use when the user asks to find an original interview/podcast/roundtable
  transcript, transcribe a local recording into a Chinese PDF, translate a long-form talk
  into Chinese, or generate a formatted Chinese transcript PDF.
---

# Interview / Podcast / Roundtable Chinese Transcript PDF

End-to-end agent skill for turning any English or bilingual podcast, interview, roundtable, fireside chat, or local recording into a faithful, clean, publication-grade A4 Chinese PDF transcript.

## Workflow

### 1. Locate & Verify the Original Source (for public content)
- If the user provides a screenshot, secondary article, or topic, use web search to identify the original episode/video/official transcript page (e.g., Substack/podcast site, YouTube, Apple Podcasts, conference site).
- Verify exact direct URLs (resolve redirect links; verify YouTube titles via oEmbed when needed).
- Skip this step if the user directly provides a local audio/video file.

### 2. Acquire the Complete Transcript (3-Tier Routing)
Choose the cleanest path below and **always verify completeness** (start/end timestamps, total character count, no preview truncation):

1. **Tier 1 — Official Web Transcript / Captions (preferred for public talks)**
   - Substack, podcast site, blog: fetch directly or, if JS-rendered / behind a "Read transcript" toggle, use a browser tool/subagent to expand and extract the full text in chunks. Never bypass paywalls or CAPTCHAs.
   - YouTube: extract from official captions or the YouTube transcript panel if API access is rate-limited.
   - Avoid relying on preview-only third-party aggregators (e.g., free preview pages) without confirming the full episode is present.

2. **Tier 2 — Native Multimodal Audio Listening (short local audio/video <= ~15 min)**
   - Read the local audio/video file directly with a multimodal model (e.g., Gemini) so the model hears raw acoustics directly, avoiding upstream ASR text-bottleneck distortion and capturing speaker turns in one pass.
   - Keep any user-provided new/OOV terms explicitly in mind as protected terms.

3. **Tier 3 — Local ASR + Bidirectional Hotword Protection (long local audio/video > 15 min)**
   - Run [transcribe_local.py](./scripts/transcribe_local.py) using the skill's `.venv` (set up once via `./scripts/setup.sh`) or system Python:
     ```bash
     ./.venv/bin/python ./scripts/transcribe_local.py \
       <audio_file> -o <transcript.txt> \
       --hotwords "Term1, Term2, Guest Name" \
       --prompt "Episode title and context"
     ```
   - `--hotwords` / `--hotwords-file` injects OOV terms, brand names, and guest names into Whisper's `initial_prompt` (lightweight contextual biasing) and writes a `=== HOTWORDS / PROTECTED TERMS ===` header into the output so downstream LLM post-correction does **not** over-correct new terms back into older words.

### 3. Structure, ASR Post-Correction & Chinese Translation
Read the entire source transcript before translating so terminology and speaker roles stay consistent. For very long transcripts (e.g., > 60 min / > 60k chars), split into 2–4 contiguous parts and translate in parallel using shared speaker names, chapter list, and CSS classes:

- **Chaptering**: Keep official chapters and timestamps; if absent, organize into 6–20 logical chapters with timestamps.
- **Speaker Attribution**: If the raw transcript lacks speaker labels, infer and label speakers from Show Notes, host/moderator/guest roles, and dialogue flow (for roundtables, assign distinct CSS color classes: `.spk-host`, `.spk-guest-1` .. `.spk-guest-4`).
- **Disciplined ASR Error Correction**:
  - Cross-check phonetic anomalies against Show Notes, titles, and domain context (e.g., `team-foot` -> `dogfood`, `Suitebench` -> `SWE-bench`, `multi-model` -> `multimodal`, `one piece` -> `1P`).
  - **Protect OOV / hotword terms**: Never overwrite user-supplied hotwords or verified new product names (e.g., `OpenClaw`, `iPhone Duo`, `KeyASRBench`) with older/more common words (`OpenCloud`, `iPhone 2`). Verify unfamiliar proper nouns via web search—never guess or fabricate.
- **Translation Guidelines**:
  - **Preserve English terms**: Keep brand names, product/model names, benchmarks, and core technical terms in English (e.g., `Google`, `Gemini`, `DeepMind`, `Antigravity`, `post-training`, `RL`, `harness`, `benchmark`, `Agent`, `TPU`), adding a concise Chinese gloss on first mention where helpful.
  - **Faithful & Idiomatic**: Translate completely without skipping or summarizing sections (unless requested). Remove spoken fillers (`uh`, `like`, `you know`) and render into natural, readable Chinese interview prose.
  - **Clean HTML**: Escape HTML entities properly and never leave raw LaTeX/Markdown syntax (such as `$N$` or `**bold**`) inside HTML.

### 4. Generate the A4 PDF
1. Populate [template.html](./resources/template.html) with the metadata header, Show Notes, 2-column Chapter Index, full chaptered dialogue turns, and attribution footer.
2. Render HTML to PDF using [render_pdf.sh](./scripts/render_pdf.sh):
   ```bash
   bash ./scripts/render_pdf.sh <input.html> <output.pdf>
   ```

### 5. Visual Verification & Delivery
- Lint the assembled HTML (verify chapter count, zero raw `**`, zero raw `$...$`).
- Inspect the generated PDF visually to verify CJK typography, margins, speaker badges, and pagination.
- If the last page contains only an orphan footer or 1–2 trailing lines, tighten vertical spacing slightly in CSS and re-render.
- Deliver the final PDF with a clickable link and a brief summary of coverage and key ASR/terminology corrections made.
