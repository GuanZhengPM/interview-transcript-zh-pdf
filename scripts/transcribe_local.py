#!/usr/bin/env python3
"""
Local ASR transcription helper for the `interview-transcript-zh-pdf` skill.

Features:
- Auto-selects the best local ASR backend:
  1. mlx-whisper (Apple Silicon GPU, fastest on M-series Macs)
  2. faster-whisper (CTranslate2, great cross-platform CPU/GPU fallback)
  3. openai-whisper (standard fallback)
- Supports `--hotwords` / `--hotwords-file` to inject OOV terms, brand names,
  guest names, and new technical terms (e.g. "iPhone Duo, OpenClaw, KeyASRBench")
  into Whisper's `initial_prompt` for contextual biasing AND preserves them in
  the output header so downstream LLM post-correction avoids over-correcting them.
- Outputs a clean `[MM:SS]` / `[H:MM:SS]` timestamped transcript ready for
  downstream LLM translation and PDF rendering.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Any


def format_ts(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def load_hotwords(hotwords_arg: str | None, hotwords_file: str | None) -> list[str]:
    terms: list[str] = []
    if hotwords_arg:
        for item in hotwords_arg.replace("，", ",").split(","):
            t = item.strip()
            if t:
                terms.append(t)
    if hotwords_file:
        p = Path(hotwords_file)
        if not p.is_file():
            raise FileNotFoundError(f"Hotwords file not found: {hotwords_file}")
        for line in p.read_text(encoding="utf-8").splitlines():
            t = line.strip()
            if t and not t.startswith("#"):
                terms.append(t)
    # Deduplicate preserving order
    seen: set[str] = set()
    deduped: list[str] = []
    for t in terms:
        key = t.lower()
        if key not in seen:
            seen.add(key)
            deduped.append(t)
    return deduped


def build_initial_prompt(hotwords: list[str], extra_prompt: str | None) -> str | None:
    parts: list[str] = []
    if extra_prompt:
        parts.append(extra_prompt.strip())
    if hotwords:
        parts.append(
            "Key terms, names, and technical vocabulary mentioned in this recording: "
            + ", ".join(hotwords)
            + "."
        )
    return " ".join(parts) if parts else None


def detect_engine(requested: str) -> str:
    if requested != "auto":
        return requested
    candidates = ["mlx-whisper", "faster-whisper", "whisper"]
    if platform.machine().lower() not in ("arm64", "aarch64"):
        candidates = ["faster-whisper", "whisper", "mlx-whisper"]

    module_map = {
        "mlx-whisper": "mlx_whisper",
        "faster-whisper": "faster_whisper",
        "whisper": "whisper",
    }
    for name in candidates:
        try:
            __import__(module_map[name])
            return name
        except ImportError:
            continue
    return "none"


def ensure_ffmpeg_in_path() -> str | None:
    venv_bin = str(Path(sys.executable).parent)
    if venv_bin not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = venv_bin + os.pathsep + os.environ.get("PATH", "")
    found = shutil.which("ffmpeg")
    if found:
        return found
    # Fallback to imageio-ffmpeg bundled binary if installed
    try:
        import imageio_ffmpeg  # type: ignore

        ff = imageio_ffmpeg.get_ffmpeg_exe()
        if ff and os.path.exists(ff):
            ff_dir = str(Path(ff).parent)
            os.environ["PATH"] = ff_dir + os.pathsep + os.environ.get("PATH", "")
            return ff
    except ImportError:
        pass
    return None


def transcribe_mlx(
    audio_path: str,
    model: str,
    language: str | None,
    initial_prompt: str | None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    import mlx_whisper  # type: ignore

    kwargs: dict[str, Any] = {
        "path_or_hf_repo": model,
        "condition_on_previous_text": True,
    }
    if language:
        kwargs["language"] = language
    if initial_prompt:
        kwargs["initial_prompt"] = initial_prompt

    result = mlx_whisper.transcribe(audio_path, **kwargs)
    segments = [
        {
            "start": float(seg.get("start", 0.0)),
            "end": float(seg.get("end", 0.0)),
            "text": str(seg.get("text", "")).strip(),
        }
        for seg in result.get("segments", [])
        if str(seg.get("text", "")).strip()
    ]
    meta = {
        "engine": "mlx-whisper",
        "model": model,
        "detected_language": result.get("language") or language or "unknown",
    }
    return segments, meta


def transcribe_faster(
    audio_path: str,
    model: str,
    language: str | None,
    initial_prompt: str | None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    from faster_whisper import WhisperModel  # type: ignore

    wm = WhisperModel(model, device="auto", compute_type="int8")
    seg_iter, info = wm.transcribe(
        audio_path,
        language=language,
        initial_prompt=initial_prompt,
        vad_filter=True,
    )
    segments = [
        {
            "start": float(seg.start),
            "end": float(seg.end),
            "text": seg.text.strip(),
        }
        for seg in seg_iter
        if seg.text.strip()
    ]
    meta = {
        "engine": "faster-whisper",
        "model": model,
        "detected_language": getattr(info, "language", None) or language or "unknown",
        "duration": float(getattr(info, "duration", 0.0) or 0.0),
    }
    return segments, meta


def transcribe_openai_whisper(
    audio_path: str,
    model: str,
    language: str | None,
    initial_prompt: str | None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    import whisper  # type: ignore

    wm = whisper.load_model(model)
    kwargs: dict[str, Any] = {}
    if language:
        kwargs["language"] = language
    if initial_prompt:
        kwargs["initial_prompt"] = initial_prompt

    result = wm.transcribe(audio_path, **kwargs)
    segments = [
        {
            "start": float(seg.get("start", 0.0)),
            "end": float(seg.get("end", 0.0)),
            "text": str(seg.get("text", "")).strip(),
        }
        for seg in result.get("segments", [])
        if str(seg.get("text", "")).strip()
    ]
    meta = {
        "engine": "whisper",
        "model": model,
        "detected_language": result.get("language") or language or "unknown",
    }
    return segments, meta


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Local ASR transcription with hotword biasing for interview-transcript-zh-pdf."
    )
    parser.add_argument("audio", help="Path to local audio/video file (.mp3, .wav, .m4a, .mp4, etc.)")
    parser.add_argument("-o", "--output", required=True, help="Output transcript .txt path")
    parser.add_argument(
        "--json-out",
        help="Optional path to also save raw JSON segments & metadata",
    )
    parser.add_argument(
        "--engine",
        choices=["auto", "mlx-whisper", "faster-whisper", "whisper"],
        default="auto",
        help="Local ASR engine (default: auto)",
    )
    parser.add_argument(
        "--model",
        help="Model name/repo (default: mlx-community/whisper-large-v3-turbo for mlx-whisper, large-v3-turbo otherwise)",
    )
    parser.add_argument(
        "--language",
        default=None,
        help="Optional ISO language code (e.g., en, zh). Omit for auto-detect.",
    )
    parser.add_argument(
        "--hotwords",
        default=None,
        help='Comma-separated hotwords/new terms to protect (e.g. "iPhone Duo, OpenClaw, KeyASRBench")',
    )
    parser.add_argument(
        "--hotwords-file",
        default=None,
        help="Path to newline-separated hotwords file",
    )
    parser.add_argument(
        "--prompt",
        default=None,
        help="Optional extra context prompt (e.g., episode title and guest names)",
    )
    args = parser.parse_args()

    audio_path = Path(args.audio).expanduser().resolve()
    if not audio_path.is_file():
        print(f"Error: Audio file not found: {audio_path}", file=sys.stderr)
        return 1

    engine = detect_engine(args.engine)
    if engine == "none":
        print(
            "Error: No local ASR engine found.\n"
            "Install one of the following (Apple Silicon Mac recommends mlx-whisper):\n"
            "  python3.12 -m pip install mlx-whisper imageio-ffmpeg\n"
            "  # or:\n"
            "  python3.12 -m pip install faster-whisper",
            file=sys.stderr,
        )
        return 2

    ff = ensure_ffmpeg_in_path()
    if engine in ("mlx-whisper", "whisper") and not ff:
        print(
            "Warning: `ffmpeg` not found on PATH (and `imageio-ffmpeg` not installed). "
            "Non-WAV formats may fail unless ffmpeg is installed (e.g. `brew install ffmpeg` or `pip install imageio-ffmpeg`).",
            file=sys.stderr,
        )

    hotwords = load_hotwords(args.hotwords, args.hotwords_file)
    initial_prompt = build_initial_prompt(hotwords, args.prompt)

    default_model = (
        "mlx-community/whisper-large-v3-turbo"
        if engine == "mlx-whisper"
        else "large-v3-turbo"
    )
    model = args.model or default_model

    print(f"[transcribe_local] Engine={engine} Model={model} Audio={audio_path.name}", file=sys.stderr)
    if hotwords:
        print(f"[transcribe_local] Hotwords ({len(hotwords)}): {', '.join(hotwords)}", file=sys.stderr)

    if engine == "mlx-whisper":
        segments, meta = transcribe_mlx(str(audio_path), model, args.language, initial_prompt)
    elif engine == "faster-whisper":
        segments, meta = transcribe_faster(str(audio_path), model, args.language, initial_prompt)
    else:
        segments, meta = transcribe_openai_whisper(str(audio_path), model, args.language, initial_prompt)

    duration_sec = meta.get("duration") or (segments[-1]["end"] if segments else 0.0)
    meta["audio_file"] = str(audio_path)
    meta["duration_formatted"] = format_ts(duration_sec)
    meta["segment_count"] = len(segments)
    meta["hotwords"] = hotwords

    out_path = Path(args.output).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        f"Source Audio: {audio_path.name}",
        f"ASR Engine: {meta['engine']} ({meta['model']})",
        f"Language: {meta['detected_language']} | Duration: {meta['duration_formatted']} | Segments: {len(segments)}",
    ]
    if hotwords:
        lines.append("=== HOTWORDS / PROTECTED TERMS ===")
        lines.append(", ".join(hotwords))
    lines.append("")
    lines.append("=== TRANSCRIPT ===")
    for seg in segments:
        lines.append(f"[{format_ts(seg['start'])}] {seg['text']}")

    out_text = "\n".join(lines) + "\n"
    out_path.write_text(out_text, encoding="utf-8")
    print(f"[transcribe_local] Wrote {out_path} ({len(out_text)} chars, {len(segments)} segments)", file=sys.stderr)

    if args.json_out:
        jpath = Path(args.json_out).expanduser()
        jpath.parent.mkdir(parents=True, exist_ok=True)
        jpath.write_text(
            json.dumps({"metadata": meta, "segments": segments}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"[transcribe_local] Wrote JSON {jpath}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
