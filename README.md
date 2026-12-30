# 3qu1n0x3 | Youtube Downloader

[Türkçe README](README.tr.md)

A minimal desktop downloader for CachyOS/Arch, Debian/Ubuntu, and Windows. Choose an output type and add a video or playlist to the queue. The app selects the highest suitable source quality automatically; the optional **Dönüştür** control shows the available source formats.

## Features

- MP3, M4A, AAC, WAV, FLAC, OPUS, MP4, MKV, and WEBM output types
- Single-video and playlist queueing, with up to five concurrent downloads
- Adding items only queues them; downloads begin when **İndirmeye başla** is pressed
- Sortable source-format and queue lists
- Retry failed items from the queue panel or context menu
- Remove selected items with the context menu or Delete key; clear the whole queue with **Kuyruğu temizle**
- Queue errors are shown inline without a popup

## Install

### CachyOS / Arch Linux

```bash
./install.sh
./run.sh
```

### Debian / Ubuntu / Linux Mint

```bash
./install-debian.sh
./run.sh
```

### Windows PowerShell

Extract the Windows ZIP, open PowerShell in the extracted folder, and run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\install-windows.ps1
```

Then launch **3qu1n0x3 - Youtube Downloader** from the Start menu or run `.\run-windows.ps1`.

The Windows installer requires Python 3.11+ and winget. It installs yt-dlp, its YouTube JavaScript component, and Deno in an app-local virtual environment. If FFmpeg is not already on PATH, it installs `Gyan.FFmpeg.Essentials` with winget and keeps the FFmpeg binaries with the app.

## Requirements

Linux installation uses Python, Tk, and FFmpeg from the system package manager. Python 3.11+ is required on all platforms. Network access is needed to install dependencies and retrieve media.

Use this app only for content you own or are authorized to download. It does not provide sign-in, DRM, or access-control bypass features.

## License

See [LICENSE](LICENSE).
