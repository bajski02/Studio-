# Windows 11 quick start

1. Extract the whole ZIP to a short, writable folder such as `C:\Users\yourname\Studio`. Use a folder outside OneDrive to keep recordings local. A GitHub Desktop clone also works. Keep this project separate from RUNE.
2. With internet available, double-click **Start Studio.cmd**. Keep its window open. If Windows Package Manager asks to install Python 3.12, review its prompt. The first launch installs dependencies and opens the app in your default browser.
3. Start with one clear 15–30 second English recording. In Edge or Chrome, allow microphone access for the local page or select a recording. Generate the video and review the captions and lip timing. Check the result on your phone before a large batch.
4. Wait for any active export to finish, then close the console to stop the studio. Use **Start Studio.cmd** every time you return.

**Setup Studio.cmd** runs the installer and dependency checks without starting the app. Use it to repair an interrupted download. Neither script publishes anything. Keep the original recordings and exports backed up separately.

## What setup changes

- Checks for 64-bit Python 3.12 or 3.11 with the Windows launcher and in common install locations. If neither is detected, it tries the [WinGet installer](https://learn.microsoft.com/windows/package-manager/winget/install) for Python 3.12 in your account.
- Creates a private Python environment in `.venv`. Installs the direct dependencies in [requirements.txt](../requirements.txt) from binary wheels. The [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) package supplies FFmpeg. No system-wide FFmpeg installation is required.
- Downloads the [Rhubarb Lip Sync 1.14.0 Windows release](https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0), verifies the ZIP against the SHA-256 recorded in [startup.py](../startup.py) and extracts only its executable, language resources and license to `tools\rhubarb`.
- Checks Rhubarb, encodes and decodes a temporary H.264/AAC clip, and tests [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) on silent samples. Its English [base.en model](https://huggingface.co/Systran/faster-whisper-base.en) downloads into your user cache. The default model can run offline. Selecting Tiny English or Small Multilingual for the first time needs internet for an additional model download. Dates, prices, proper names and Serbian words deserve a second listen.
- Uses CPU int8 transcription. No CUDA or dedicated GPU is required. Keep the laptop plugged in and awake during long batches. Allow several GB of free space for installation, caches and generated files. Benchmark with one clip before estimating daily throughput.

## If setup stalls

| Symptom | Fix |
| --- | --- |
| Windows cannot find Python or WinGet | Install [Python 3.12 x64](https://www.python.org/downloads/release/python-31210/) with the Python launcher enabled. Run Start Studio again. |
| DLL error loading CTranslate2 or ONNX Runtime | Install or repair the [Microsoft Visual C++ x64 runtime](https://aka.ms/vc14/vc_redist.x64.exe) and run Setup Studio again. [CTranslate2 installation notes](https://opennmt.net/CTranslate2/installation.html) |
| Download or verification failed | Check connectivity to PyPI, GitHub and Hugging Face. Rerun Setup Studio on a trusted connection. Do not skip the checksum. |
| Moved project or replaced Python | Close Studio, move only `.venv` outside the project, then run Start Studio. Keep all recordings and exports. Remove the old environment after verifying the replacement. |
| Browser cannot record | Allow the microphone in Windows Settings under Privacy & security and in the browser's site permissions. Select an existing audio file if access is unavailable. |
| Another copy is already running | Use the existing browser window or close the earlier console before restarting. |

## Updating with GitHub Desktop

Clone [bajski02/Studio-](https://github.com/bajski02/Studio-) into its own folder. The repository is public. Use **Fetch origin**, then **Pull origin** when updates are available. Launch from the clone. Updates to the launcher's Python code or package list cause dependency checks to run again. Before any commit, inspect the changed files and leave recordings, exports, virtual environments, external tools and secrets out of Git.

## Verification scope

Windows x64 wheel resolution passed for both Python versions. The official Windows Rhubarb archive was downloaded, hashed and test-extracted. The media and model preflight ran on Linux using the matching native tools. Neither the Windows command files nor Windows binaries were executed on the target laptop. The first-run checks confirm local readiness when you launch it there.
