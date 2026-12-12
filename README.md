# CaptionAI

Write captions and hashtags for your photos, on Windows. CaptionAI reads the
photo and gives you texts you can copy in one press.

<p align="center"><img src="screenshot.png" alt="The CaptionAI window" width="820"></p>

## What it does

- Open a photo (JPG, PNG, WebP, HEIC or HEIF) and see it in the window.
- Choose the engine, the language (English, Spanish or Swedish), the tone, the
  number of captions and the number of hashtags.
- Press **Write captions**. Pick one and press **Copy caption**, or
  **Copy caption + hashtags**.
- CaptionAI remembers your choices and the API key, in your own folder.

## Three engines

- **Local AI** runs a small vision model on your PC. No key and no network, and
  no photo leaves the computer. The model is 332 MB and you download it once,
  with the button in the window.
- **Demo** reads the light, the colour and the data of the photo.
- **API** uses any OpenAI-compatible address with your key.

## Run it

It is Python and tkinter. With Python 3:

```
pip install -r requirements.txt
python captionai_app.py
```

To make the `.exe`:

```
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "CaptionAI" --add-data "assets/local_ai;assets/local_ai" ^
  captionai_app.py
```

## Where the files stay

- Settings and the API key: `%APPDATA%\CaptionAI\config.json`.
- History: `%APPDATA%\CaptionAI\history.db`.
- The local model: `%APPDATA%\CaptionAI\local_ai`.

## License

MIT. See [LICENSE](LICENSE). The local engine uses llama.cpp and the LFM model,
with their own licenses in `assets/local_ai`.
