# 暹罗译本 (interview-transcript-zh-pdf)

<p align="center">
  <img src="assets/banner.png" width="90%" alt="暹罗译本 · 戴着监听耳机在播客麦克风旁整理 A4 文稿的像素风暹罗猫">
</p>

> An Agent Skill for **Antigravity / Claude Code / Codex / Cursor** that turns any English or bilingual **podcast, interview, roundtable (圆桌), fireside chat, or local audio/video recording** into a faithful, full-length, publication-grade **A4 Chinese PDF transcript** — preserving English technical terms and protecting OOV hotwords from ASR errors.

将任意英文或双语**播客、深度访谈、圆桌对话、炉边谈话或本地音视频录音**，端到端整理为**保留原始英文术语、修正 ASR 听错词、带说话人标注与双栏目录的极简黑白出版级 A4 中文 PDF 文字稿**。

### A4 PDF 排版效果预览

![PDF Preview](./examples/preview_page1.png)

---

## Why This Skill? / 和常见摘要 Skill 有什么区别？

社区里大部分 YouTube / 播客 Skill 只做“拉字幕 → 出 Markdown 摘要”，但在深度技术精读场景下经常遇到 4 个痛点：

| 痛点 | 常见摘要 Skill | `interview-transcript-zh-pdf` |
| :--- | :--- | :--- |
| **只有文章截图或话题** | 必须提供精确 YouTube 链接，易遇 IP 限流 | 支持从截图/二次编译文章/话题反查官方出处，自动展开 Substack/官网全文，防预览截断 |
| **只给摘要不给全文** | 只输出 TL;DR 要点，丢失大量细节 | 支持 30 分钟～2 小时+ **全文无删减精译**（超长访谈自动并行分片翻译） |
| **专业词听错 / 无说话人** | 原样照搬粗糙自动字幕 | 还原主持人与多嘉宾对话轮次；结合上下文精校 ASR 错词，同时保留英文术语 |
| **纯本地长录音 + 新词 OOV** | 依赖第三方付费 SaaS 或直接放弃 | 内置 **3 级输入路由** + 本地 `mlx-whisper` / `faster-whisper` + **双向热词保护** |

---

## Architecture / 三级输入路由架构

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

## Bidirectional Hotword Protection / 双向热词保护（KeyASRBench 启发）

在真实语音转写中，即便整体 WER/MER 很低，专有名词、产品名、版本号与新词的整短语错误率（Keyword Error Rate, KER）依然居高不下（参见 [KeyASRBench, arXiv:2611.10852](https://arxiv.org/abs/2611.10852)）。且大模型在后处理时，容易用旧先验把新词“反向改错”（例如把 `OpenClaw` 改回 `OpenCloud`）。

本 Skill 在本地 ASR 脚本 `scripts/transcribe_local.py` 中实现了**双向热词保护**：
1. **上游注入**：通过 `--hotwords` / `--hotwords-file` 将新词、人名、术语注入 Whisper 的 `initial_prompt`，引导声学解码；
2. **下游锁死**：在转写输出头部自动写入 `=== HOTWORDS / PROTECTED TERMS ===`，约束下游 LLM 精校时保护这些词不被过度纠错。

### 真实播客中的典型 ASR 纠错实录（Real-World Examples）

在整理真实英文技术播客（如 Latent Space、AI Engineer CODE 现场访谈）的官方自动转写稿时，即便整体可读性不错，关键术语和专有名词依然高频出错。本 Skill 结合上下文、Show Notes 与领域知识自动完成修正：

| 原始 ASR 误识别文本 | 精校还原结果 | 所属语境 / 错因 |
| :--- | :--- | :--- |
| `ready to team-foot / input the models` | **`dogfood`** | 内部工程师发布前试用模型（高频口语谐音） |
| `kill Suitebench` / `Sweet Ben` | **`SWE-bench`** | 软件工程基准测试（缩写连读误识别） |
| `It2b and It4b` / `PLD` | **`E2B / E4B` & `PLE`** | Gemma 3n 端侧模型参数与 Per-Layer Embeddings |
| `tons of one piece teams` | **`1P` (First-Party)** | Google 内部第一方业务团队（同音词误判） |
| `Product, not lead code` | **`Product, not LeetCode`** | 工程面试对比算法题与真实产品能力 |
| `flashlight models` | **`Flash-Lite`** | Gemini 轻量模型命名 |
| `Thanks, Lux` | **`Thanks, swyx`** | 主持人网名/人名听错 |

---

## Installation / 安装方式

### 1. 安装 Skill

**方式 A：直接 Clone 到对应 Agent 的全局 Skills 目录**

```bash
# Antigravity / Codex
git clone https://github.com/GuanZhengPM/interview-transcript-zh-pdf.git \
  ~/.agents/skills/interview-transcript-zh-pdf

# Claude Code
git clone https://github.com/GuanZhengPM/interview-transcript-zh-pdf.git \
  ~/.claude/skills/interview-transcript-zh-pdf
```

**方式 B：使用 `skills.sh`**

```bash
npx skills add GuanZhengPM/interview-transcript-zh-pdf
```

### 2. （可选）一键安装本地 ASR 运行环境

如果仅整理公开网络访谈，无需安装任何 Python 依赖（只需本机已安装 Google Chrome / Chromium 即可导出 PDF）。  
如需离线转写**本地长录音/视频**，运行一次安装脚本即可自动建独立 `.venv`：

```bash
cd ~/.agents/skills/interview-transcript-zh-pdf
bash ./scripts/setup.sh
```

- **Apple Silicon Mac (`arm64`)**：自动安装 `mlx-whisper` + `imageio-ffmpeg`（Metal GPU 加速，默认 `whisper-large-v3-turbo`）。
- **Linux / Intel Mac**：自动安装 `faster-whisper`。

---

## Usage / 使用示例

安装后，在 Antigravity / Claude Code / Codex 中直接用自然语言触发即可：

- **从文章截图或话题溯源并出 PDF**：
  > 帮我找一下这张截图对应的原始访谈，整理一份完整中文版文字稿 PDF，Gemini、Google 等英文术语保留原词。
- **从播客 / YouTube 链接整理全文**：
  > 用 `interview-transcript-zh-pdf` 把这期 Latent Space 播客整理成中文 PDF：<URL>
- **本地长录音 + 新词热词保护**：
  > 帮我把 `/path/to/roundtable.m4a` 转成中文文字稿 PDF，注意保留这些新词和人名：`KeyASRBench, iPhone Duo, OpenClaw, Antigravity`。

### 单独调用内置脚本

```bash
# 1. 本地 ASR 转写（带热词保护）
./.venv/bin/python ./scripts/transcribe_local.py \
  /path/to/audio.mp3 -o /tmp/transcript.txt \
  --hotwords-file ./examples/hotwords.example.txt \
  --prompt "AI Engineer roundtable on post-training and evals"

# 2. HTML 渲染为 A4 中文 PDF
bash ./scripts/render_pdf.sh /tmp/transcript_zh.html /tmp/output.pdf
```

---

## Repository Structure / 目录结构

```text
interview-transcript-zh-pdf/
├── SKILL.md                     # Agent Skill 核心工作流与约束规则
├── README.md                    # 项目说明文档
├── LICENSE                      # MIT License
├── .gitignore
├── assets/
│   └── banner.png               # 像素风暹罗猫书桌主视觉 Banner
├── resources/
│   └── template.html            # A4 极简黑白中文出版级排版模板
├── scripts/
│   ├── setup.sh                 # 一键创建 .venv 并安装本地 ASR 依赖
│   ├── transcribe_local.py      # 本地 ASR 转写脚本（支持热词双向保护）
│   └── render_pdf.sh            # 跨平台 Chrome/Chromium Headless PDF 渲染脚本
└── examples/
    ├── preview_page1.png        # 排版首页预览图
    └── hotwords.example.txt     # 热词清单示例
```

## License

MIT License.
