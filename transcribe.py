#!/usr/bin/env python3
"""
Local Audio Transcriber — single-file, offline speech-to-text + transcript cleanup.

Run it anywhere with zero config:
    python transcribe.py

It asks you to paste 3 paths:
  1. Speech-to-text model (faster-whisper folder or model name like "small" / "large-v3-turbo")
  2. Cleanup LLM model (local .gguf file, or press Enter to skip cleanup)
  3. Audio/video file to transcribe

Outputs are saved right next to your audio file:
  <name>_raw.txt    Timestamped raw transcript
  <name>_clean.md   Structured summary & cleaned transcript (when a .gguf model is provided)
"""

from __future__ import annotations

import glob
import os
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path
from typing import Iterable, List, Optional, Tuple


SUPPORTED_AUDIO = {
    ".mp3", ".wav", ".m4a", ".ogg", ".opus", ".flac",
    ".webm", ".mp4", ".mkv", ".mov", ".aac", ".wma",
}

CHUNK_CHAR_LIMIT = 6000


def clean_path(raw: str) -> str:
    """Strip surrounding quotes and whitespace from pasted or dragged file paths."""
    s = raw.strip()
    # PowerShell drag-and-drop sometimes prefixes paths with `& `
    if s.startswith("& "):
        s = s[2:].strip()
    while len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        s = s[1:-1].strip()
    return os.path.expanduser(s)


def format_ts(seconds: float) -> str:
    total = max(0, int(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"


def add_windows_cuda_dlls() -> None:
    """Help faster-whisper locate pip-installed NVIDIA CUDA DLLs on Windows."""
    if os.name != "nt":
        return
    sp = Path(sys.executable).resolve().parent / "Lib" / "site-packages"
    if not sp.is_dir():
        return
    bins = glob.glob(str(sp / "nvidia" / "*" / "bin"))
    for d in bins:
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(d)
            except OSError:
                pass
    if bins:
        os.environ["PATH"] = os.pathsep.join(bins) + os.pathsep + os.environ.get("PATH", "")


def prompt_path(label: str, hint: str = "", required: bool = True, must_exist: bool = True,
                allowed_exts: Optional[set] = None) -> str:
    print()
    print(f"  {label}")
    if hint:
        print(f"  {hint}")
    while True:
        try:
            raw = input("  > ")
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
            sys.exit(1)

        val = clean_path(raw)
        if not val:
            if not required:
                return ""
            print("  ! This field is required. Paste a path and press Enter.")
            continue

        if not must_exist:
            return val

        p = Path(val)
        if not p.exists():
            print(f"  ! Not found: {val}")
            print("    Check the path and paste it again (you can also drag & drop the file here).")
            continue

        if allowed_exts and p.is_file() and p.suffix.lower() not in allowed_exts:
            exts = ", ".join(sorted(allowed_exts))
            print(f"  ! Unsupported extension '{p.suffix}'. Supported: {exts}")
            continue

        return str(p.resolve())


def prompt_stt_model() -> str:
    print()
    print("  [1/3] Listening model (Speech-to-Text / faster-whisper)")
    print("        1) small           — light & fast, auto-download once (laptop / CPU)")
    print("        2) large-v3-turbo  — best accuracy, auto-download once (GPU recommended)")
    print("        3) Or paste your own local model folder path (contains model.bin)")
    while True:
        try:
            raw = input("  > ")
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
            sys.exit(1)

        val = clean_path(raw)
        if not val:
            print("  ! Enter 1, 2, or paste a local model folder path.")
            continue

        if val == "1":
            return "small"
        if val == "2":
            return "large-v3-turbo"
        if val == "3":
            return prompt_path(
                "Paste local faster-whisper model folder path:",
                required=True,
                must_exist=True,
            )

        p = Path(val)
        if p.exists():
            return str(p.resolve())

        # Allow standard Hugging Face / faster-whisper shorthand names
        if re.fullmatch(r"[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)?", val):
            return val

        print(f"  ! Folder not found: {val}")
        print("    Enter 1, 2, or paste a valid model folder path.")


def prompt_llm_model() -> str:
    return prompt_path(
        "[2/3] Cleanup model (local LLM .gguf)",
        hint="Paste path to a .gguf file (example: Qwen3.5-4B-Q4_K_M.gguf). Press Enter to skip cleanup.",
        required=False,
        must_exist=True,
        allowed_exts={".gguf"},
    )


def prompt_audio_file() -> str:
    while True:
        val = prompt_path(
            "[3/3] Audio file",
            hint="Paste or drag & drop your audio/video file (.mp3, .wav, .m4a, .ogg, .webm, .mp4, etc.).",
            required=True,
            must_exist=True,
            allowed_exts=SUPPORTED_AUDIO,
        )
        if Path(val).is_dir():
            print("  ! That is a folder. Please paste a single audio file path.")
            continue
        return val


def ensure_faster_whisper():
    add_windows_cuda_dlls()
    try:
        from faster_whisper import WhisperModel  # type: ignore
        return WhisperModel
    except ImportError:
        print("\n! Missing package: faster-whisper")
        print("  Install it once with:\n")
        print(f"    {sys.executable} -m pip install faster-whisper\n")
        sys.exit(1)


def detect_device() -> Tuple[str, str]:
    try:
        import ctranslate2  # type: ignore
        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "int8_float16"
    except Exception:
        pass
    return "cpu", "int8"


def transcribe_audio(model_ref: str, audio_path: str, language: Optional[str] = None) -> List[Tuple[float, float, str]]:
    WhisperModel = ensure_faster_whisper()
    device, compute_type = detect_device()
    print(f"\n[Listening] Loading STT model ({device}, {compute_type})...")
    try:
        model = WhisperModel(model_ref, device=device, compute_type=compute_type)
    except Exception as exc:
        if device == "cuda":
            print(f"  CUDA failed ({exc}), falling back to CPU (int8)...")
            device, compute_type = "cpu", "int8"
            model = WhisperModel(model_ref, device=device, compute_type=compute_type)
        else:
            raise

    print("[Listening] Transcribing audio...")
    segments, info = model.transcribe(
        audio_path,
        language=language or None,
        beam_size=5,
        vad_filter=True,
    )
    lang = getattr(info, "language", "auto")
    dur = getattr(info, "duration", 0.0)
    print(f"  Detected language: {lang} | Duration: {format_ts(dur)}")

    rows: List[Tuple[float, float, str]] = []
    for seg in segments:
        text = seg.text.strip()
        if not text:
            continue
        rows.append((seg.start, seg.end, text))
        print(f"  [{format_ts(seg.start)} -> {format_ts(seg.end)}] {text}")
    return rows


def chunk_lines(lines: Iterable[str], max_chars: int = CHUNK_CHAR_LIMIT) -> List[str]:
    chunks: List[str] = []
    buf: List[str] = []
    size = 0
    for line in lines:
        ln = len(line) + 1
        if buf and size + ln > max_chars:
            chunks.append("\n".join(buf))
            buf = [line]
            size = ln
        else:
            buf.append(line)
            size += ln
    if buf:
        chunks.append("\n".join(buf))
    return chunks


def run_llm_cleanup(gguf_path: str, raw_text: str) -> str:
    """Clean a raw transcript using llama-cpp-python (preferred) or llama-cli."""
    lines = raw_text.splitlines()
    chunks = chunk_lines(lines)

    system_prompt = (
        "You are a transcript editor. Keep the exact original language of the transcript. "
        "Fix punctuation, spelling, and obvious speech-to-text errors without inventing facts. "
        "Remove filler stutters (like 'eee', 'uh', repeated false starts) while preserving meaning. "
        "Format the output in Markdown with exactly two sections:\n"
        "## Quick Summary\n"
        "- Short bullet points covering the main ideas and key terms\n\n"
        "## Clean Transcript\n"
        "Readable paragraphs with short subheadings whenever the topic shifts."
    )

    try:
        from llama_cpp import Llama  # type: ignore
        return _clean_with_llama_cpp(Llama, gguf_path, chunks, system_prompt)
    except ImportError:
        pass

    llama_cli = _find_llama_cli()
    if llama_cli:
        return _clean_with_llama_cli(llama_cli, gguf_path, chunks, system_prompt)

    print("\n! Could not run cleanup model: neither 'llama-cpp-python' nor 'llama-cli' was found.")
    print("  To enable local .gguf cleanup, install one of:")
    print(f"    1) {sys.executable} -m pip install llama-cpp-python")
    print("    2) llama.cpp (add llama-cli to your PATH)")
    print("  Your raw transcript was still saved cleanly!")
    return ""


def _clean_with_llama_cpp(Llama, gguf_path: str, chunks: List[str], system_prompt: str) -> str:
    print(f"\n[Cleaning] Loading LLM model: {Path(gguf_path).name} ...")
    llm = Llama(
        model_path=gguf_path,
        n_ctx=4096,
        n_gpu_layers=-1,
        verbose=False,
    )
    cleaned_parts: List[str] = []
    for i, chunk in enumerate(chunks, 1):
        print(f"[Cleaning] Part {i}/{len(chunks)}...")
        resp = llm.create_chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Clean and structure this transcript:\n\n{chunk}"},
            ],
            temperature=0.2,
            max_tokens=2048,
        )
        content = resp["choices"][0]["message"]["content"].strip()
        cleaned_parts.append(content)
    return "\n\n".join(cleaned_parts)


def _find_llama_cli() -> Optional[str]:
    import shutil
    for name in ("llama-cli", "llama-cli.exe", "main", "main.exe"):
        found = shutil.which(name)
        if found:
            return found
    return None


def _clean_with_llama_cli(llama_cli: str, gguf_path: str, chunks: List[str], system_prompt: str) -> str:
    print(f"\n[Cleaning] Running llama-cli with {Path(gguf_path).name} ...")
    cleaned_parts: List[str] = []
    for i, chunk in enumerate(chunks, 1):
        print(f"[Cleaning] Part {i}/{len(chunks)}...")
        prompt = f"{system_prompt}\n\nTranscript:\n{chunk}\n\nCleaned transcript:\n"
        with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as tf:
            tf.write(prompt)
            prompt_file = tf.name
        try:
            proc = subprocess.run(
                [llama_cli, "-m", gguf_path, "-f", prompt_file, "-n", "2048", "--temp", "0.2", "-no-cnv"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            cleaned_parts.append(proc.stdout.strip())
        finally:
            try:
                os.unlink(prompt_file)
            except OSError:
                pass
    return "\n\n".join(p for p in cleaned_parts if p)


def main() -> None:
    if "--help" in sys.argv or "-h" in sys.argv:
        print(textwrap.dedent(__doc__ or "").strip())
        return

    print("=" * 56)
    print("  Local Audio Transcriber (100% offline)")
    print("=" * 56)
    print("  Tip: On Windows/macOS you can drag & drop files or folders")
    print("       straight into this terminal window.")

    stt_model = prompt_stt_model()
    llm_model = prompt_llm_model()
    audio_path = prompt_audio_file()

    audio = Path(audio_path)
    raw_out = audio.with_name(f"{audio.stem}_raw.txt")
    clean_out = audio.with_name(f"{audio.stem}_clean.md")

    rows = transcribe_audio(stt_model, audio_path)
    if not rows:
        print("\n! No speech detected in the audio file.")
        return

    raw_text = "\n".join(f"[{format_ts(s)} -> {format_ts(e)}] {t}" for s, e, t in rows)
    raw_out.write_text(raw_text + "\n", encoding="utf-8")
    print(f"\n[Saved] Raw transcript: {raw_out}")

    if llm_model:
        cleaned = run_llm_cleanup(llm_model, raw_text)
        if cleaned:
            md = f"# {audio.stem}\n\n{cleaned}\n"
            clean_out.write_text(md, encoding="utf-8")
            print(f"[Saved] Clean transcript: {clean_out}")
    else:
        print("[Skipped] Cleanup step (no .gguf model provided).")

    print("\nDone!")


if __name__ == "__main__":
    main()
