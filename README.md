# Tachio (Android)

This folder contains the Kivy version of the Tachio editor, ready to be
built into an Android APK using GitHub Actions.

## How to build the APK

1. Create a new repository on GitHub (e.g. `tachio-android`).
2. Push **all the files in this folder** (including the `.github` folder)
   to that repository.
3. On GitHub, go to the **Actions** tab of your repo.
4. Click on **"Build Tachio APK"** in the left sidebar, then click
   **"Run workflow"** (top right) → **"Run workflow"** again to confirm.
5. Wait ~15-20 minutes for the build to finish (first build is slowest).
6. Once it's green, click into the finished run, scroll down to
   **Artifacts**, and download **tachio-apk** — this is a zip containing
   your `.apk` file.

## Installing on your phone

1. Unzip the downloaded artifact to get the `.apk` file.
2. Transfer it to your Android phone (e.g. via USB, email, or a cloud drive).
3. Tap the `.apk` file on your phone. You may need to allow
   **"Install unknown apps"** for the app you used to open it
   (Settings → Apps → Special access → Install unknown apps).
4. Tap **Install**, then open Tachio!

## Files

- `main.py` — the Kivy app (editor + run button + output)
- `lexer.py`, `parser.py`, `ast_nodes.py`, `interpreter.py` — the Tachio language
- `icon.png` — app icon
- `buildozer.spec` — Android build configuration
- `.github/workflows/build-apk.yml` — GitHub Actions workflow that runs Buildozer
