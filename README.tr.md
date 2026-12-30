# 3qu1n0x3 | Youtube Downloader

[English README](README.md)

CachyOS/Arch, Debian/Ubuntu ve Windows için minimal masaüstü indiricisi. Bir tür seçip video veya oynatma listesini kuyruğa ekleyin. Uygulama uygun en yüksek kaynak kalitesini otomatik seçer; isteğe bağlı **Dönüştür** kontrolü mevcut kaynak formatlarını gösterir.

## Özellikler

- MP3, M4A, AAC, WAV, FLAC, OPUS, MP4, MKV ve WEBM çıktı türleri
- Tek video ve oynatma listesi kuyruğu; aynı anda en fazla beş indirme
- Öğeler yalnızca kuyruğa eklenir; indirmeler **İndirmeye başla** düğmesiyle başlar
- Sıralanabilir kaynak format ve kuyruk listeleri
- Kuyruk panelinden veya sağ tık menüsünden hata veren işleri yeniden deneme
- Sağ tık menüsü ya da Delete tuşuyla seçili işleri kaldırma; **Kuyruğu temizle** ile tüm kuyruğu boşaltma
- Hata ayrıntıları açılır pencere olmadan listede gösterilir

## Kurulum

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

Windows ZIP paketini çıkarın, çıkarılan klasörde PowerShell açın ve çalıştırın:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\install-windows.ps1
```

Ardından Başlat menüsünden **3qu1n0x3 - Youtube Downloader** uygulamasını açın veya `.\run-windows.ps1` çalıştırın.

Windows kurulumu Python 3.11+ ve winget gerektirir. yt-dlp, YouTube JavaScript bileşeni ve Deno uygulamaya özel sanal ortama yüklenir. FFmpeg sistem PATH’inde yoksa winget ile `Gyan.FFmpeg.Essentials` kurulur ve FFmpeg uygulama klasörüne kopyalanır.

## Gereksinimler

Linux kurulumu Python, Tk ve FFmpeg’i sistem paket yöneticisinden kurar. Tüm platformlarda Python 3.11+ gerekir. Bağımlılıkları kurmak ve medyaya erişmek için internet bağlantısı gerekir.

Uygulamayı yalnızca sahibi olduğunuz veya indirme izniniz bulunan içeriklerde kullanın. Oturum açma, DRM veya erişim kontrolü aşma özellikleri içermez.

## Lisans

[LICENSE](LICENSE) dosyasına bakın.
