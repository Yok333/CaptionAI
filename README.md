# CaptionAI

Write captions and hashtags for your photos, on Windows. CaptionAI reads the
photo and gives you texts you can copy in one press.

<p align="center"><img src="screenshot.png" alt="The CaptionAI window" width="820"></p>

## Download and install

1. Open the [latest release](https://github.com/Yok333/CaptionAI/releases/latest).
2. Download **`CaptionAI-Setup.exe`**.
3. Run it and press **Install**. The app goes in your own folder, with no
   administrator: `C:\Users\YourName\AppData\Local\Programs\CaptionAI`.
4. Open **CaptionAI** from the Start menu or from the Desktop.

**`CaptionAI.exe`**, in the same release, runs the app without installing it.

### Windows says "Windows protected your PC"

The program has no digital signature, so Windows SmartScreen shows a warning
the first time. Press **More info**, then **Run anyway**.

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

## Run it from the code

It is Python and tkinter. With Python 3:

```
pip install -r requirements.txt
python captionai_app.py
```

## Build it yourself

To make the two programs, in this folder:

```
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "CaptionAI" --icon icono.ico ^
  --add-data "icono.ico;." --add-data "logo.png;." ^
  --add-data "assets/local_ai;assets/local_ai" ^
  captionai_app.py

copy dist\CaptionAI.exe CaptionAI.exe

python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "CaptionAI Setup" --icon icono.ico ^
  --add-data "CaptionAI.exe;." --add-data "icono.ico;." ^
  --add-data "logo.png;." --add-data "README.md;." ^
  instalador.py
```

The second program installs the first one, with a shortcut in the Start menu and
in the Desktop. It also removes the app from the Windows list of programs.

## Where the files stay

- Settings and the API key: `%APPDATA%\CaptionAI\config.json`.
- History: `%APPDATA%\CaptionAI\history.db`.
- The local model: `%APPDATA%\CaptionAI\local_ai`.

The Release is built by GitHub when you push a tag like `v1.0`, with the flow in
`.github/workflows/build.yml`.

## License

MIT. See [LICENSE](LICENSE). The local engine uses llama.cpp and the LFM model,
with their own licenses in `assets/local_ai`.
