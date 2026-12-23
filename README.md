# Local Audio Transcriber

![local-audio-transcriber preview](assets/preview.png)


One portable Python tool to transcribe lectures, meetings, or voice notes **100% offline** using local AI models — no cloud uploads, no API keys, no complicated setup.

```text
Audio file -> Listening model (faster-whisper) -> Cleanup model (.gguf, optional)
                                                     ├── <name>_raw.txt
                                                     └── <name>_clean.md (Summary + Clean Transcript)
```

Outputs are saved **right next to your audio file**.

---

## Understanding the 2 Models (Important for Beginners)

People often get stuck downloading local models because the two models work differently:

1. **Listening model (`faster-whisper`) = a whole folder of files** (`model.bin`, `config.json`, `tokenizer.json`, etc.).
   - **You do NOT need to download this manually.** Just choose option **`1`** (`small`) or **`2`** (`large-v3-turbo`) when the script runs — it downloads the full folder once automatically.
2. **Cleanup model (`.gguf` LLM) = just ONE single file.**
   - Pick **one** `.gguf` file from the table below, save it anywhere (e.g., `Downloads\` or `D:\Models\`), and **drag & drop** that single file into the terminal when asked.
   - Or just press **`Enter`** to skip cleanup if you only need `<name>_raw.txt`.

---

## Pick 1 Setup for Your PC

| Your PC | Option in `[1/3]` | Recommended Single `.gguf` File for `[2/3]` |
|---|---|---|
| **Standard laptop** (8 GB RAM, CPU only) | `1` (`small`) | **Qwen 2.5 3B Instruct** `Q4_K_M` (~1.9 GB) — [`Qwen/Qwen2.5-3B-Instruct-GGUF`](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/tree/main) |
| **Mid-range PC** (4–6 GB VRAM GPU) | `2` (`large-v3-turbo`) | **Qwen 3 4B** `Q4_K_M` (~2.5 GB) — [`Qwen/Qwen3-4B-GGUF`](https://huggingface.co/Qwen/Qwen3-4B-GGUF/tree/main) |
| **Strong GPU** (8 GB+ VRAM) | `2` (`large-v3-turbo`) | **Qwen 2.5 7B Instruct** `Q4_K_M` (~4.7 GB) — [`Qwen/Qwen2.5-7B-Instruct-GGUF`](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/tree/main) |

On each Hugging Face page, click **Files and versions**, find the file ending in **`Q4_K_M.gguf`**, and click the download icon. Put it in any folder you like.

---

## Quick Start

### Windows (Easiest — Double-Click)
1. Install Python 3.10+ from [python.org/downloads](https://www.python.org/downloads/) (check **"Add python.exe to PATH"**).
2. Double-click **`start.bat`**.
   - On first run it installs `faster-whisper` automatically.
   - Then follow the 3 prompts (`1` or `2` -> drag `.gguf` or Enter -> drag your audio file).

### Any OS (Terminal)
```bash
pip install faster-whisper
python transcribe.py
```

### Enable Local `.gguf` Cleanup (Optional)
If you want `<name>_clean.md` (Quick Summary + Clean Transcript), install one of:

```bash
pip install llama-cpp-python
```

*(Alternatively, install [`llama.cpp`](https://github.com/ggml-org/llama.cpp/releases) and make sure `llama-cli` is in your PATH.)*

---

## Supported Audio / Video Formats
`.mp3`, `.wav`, `.m4a`, `.ogg`, `.opus`, `.flac`, `.webm`, `.mp4`, `.mkv`, `.mov`, `.aac`, `.wma`

Tip: you can **drag and drop** files or folders straight into the terminal instead of typing paths.

---

## Output Files (Next to Your Audio)
- `<audio>_raw.txt` — timestamped raw transcript (`[00:12 -> 00:25] ...`)
- `<audio>_clean.md` — structured Markdown with **Quick Summary** + **Clean Transcript** (when a `.gguf` model is provided)

---

## License

MIT — see [LICENSE](LICENSE).
