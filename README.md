# Local Audio Transcriber

One single Python file to transcribe lectures, meetings, or voice notes **100% offline** using your own local AI models — no cloud uploads, no API keys, no complicated setup.

## How It Works

Run `transcribe.py`, then paste **3 paths** into the terminal:

1. **Listening model** (`faster-whisper` folder or shorthand name like `small` / `large-v3-turbo`)
2. **Cleanup model** (local `.gguf` LLM file — or press `Enter` to skip cleanup)
3. **Your audio file** (`.mp3`, `.wav`, `.m4a`, `.ogg`, `.opus`, `.flac`, `.webm`, `.mp4`, etc.)

It saves the results right next to your audio file:
- `<audio>_raw.txt` — timestamped raw transcript (`[00:12 -> 00:25] ...`)
- `<audio>_clean.md` — cleaned, structured Markdown transcript (when a `.gguf` model is provided)

---

## Quick Start (Beginner Guide)

### 1. Install Python 3.10+
Download from [python.org/downloads](https://www.python.org/downloads/). On Windows, check **"Add python.exe to PATH"** during setup.

### 2. Install Required Package
Open Terminal / PowerShell and run:

```bash
pip install faster-whisper
```

If you also want automatic text cleanup with a local `.gguf` model, install:

```bash
pip install llama-cpp-python
```

*(Alternatively, install [`llama.cpp`](https://github.com/ggml-org/llama.cpp/releases) and make sure `llama-cli` is in your PATH.)*

### 3. Download Your Own Models (Bring Your Own Model)

This tool does **not** bundle any AI models. Download the ones that fit your PC:

#### Listening Model (Speech-to-Text / `faster-whisper`)
- **Fast & light (recommended for laptops / CPU):** [`Systran/faster-whisper-small`](https://huggingface.co/Systran/faster-whisper-small)
- **Best accuracy for long lectures (GPU recommended):** [`mobiuslabsgmbh/faster-whisper-large-v3-turbo`](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo)

You can either download the model folder manually (must contain `model.bin`) and paste its folder path, **or** just type `small` / `large-v3-turbo` and `faster-whisper` downloads it automatically.

#### Cleanup Model (Local LLM `.gguf`)
Search Hugging Face for any **Instruct / Chat `.gguf`** model quantized to `Q4_K_M`:
- **Qwen 3.5 4B / Qwen 2.5 3B Instruct (GGUF):** search on [huggingface.co/models?search=qwen+gguf](https://huggingface.co/models?search=qwen+gguf)
- **Llama 3.2 3B Instruct (GGUF):** search on [huggingface.co/models?search=llama-3.2-3b-instruct+gguf](https://huggingface.co/models?search=llama-3.2-3b-instruct+gguf)

| Your RAM / VRAM | Suggested `.gguf` Size |
|---|---|
| 8 GB RAM / CPU only | 1.5B – 3B (`Q4_K_M`, ~1–2 GB) |
| 4–6 GB VRAM GPU | 3B – 4B (`Q4_K_M`, ~2.5 GB) |
| 8 GB+ VRAM GPU | 7B – 8B (`Q4_K_M`, ~4.5–5 GB) |

### 4. Run It

Put `transcribe.py` anywhere on your computer and run:

```bash
python transcribe.py
```

Tip: on Windows, macOS, and most Linux terminals, you can **drag and drop** folders or audio files directly into the terminal window instead of typing the full path.

---

## License

MIT — see [LICENSE](LICENSE).
