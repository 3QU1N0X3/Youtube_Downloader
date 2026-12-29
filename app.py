#!/usr/bin/env python3
"""CachyOS için format seçmeli, sıralanabilir ve kuyruk destekli indirici."""
from __future__ import annotations

import queue
import re
import os
import shutil
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

runtime_bin_name = "Scripts" if os.name == "nt" else "bin"
bundled_runtime_dir = Path(__file__).resolve().parent / ".venv" / runtime_bin_name
if bundled_runtime_dir.is_dir():
    os.environ["PATH"] = f"{bundled_runtime_dir}{os.pathsep}{os.environ.get('PATH', '')}"

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

MAX_CONCURRENT_DOWNLOADS = 5
RETRY_HINT = ".. Hata varsa farklı türde indirmeyi deneyin!."
AUDIO_OUTPUTS = ("MP3 (ses)", "M4A (ses)", "AAC (ses)", "WAV (ses)", "FLAC (ses)", "OPUS (ses)")
VIDEO_OUTPUTS = ("MP4 (video)", "MKV (video)", "WEBM (video)")
OUTPUTS = ("Kaynak biçimini koru", *AUDIO_OUTPUTS, *VIDEO_OUTPUTS)


def size_text(value: int | float | None) -> str:
    if not value:
        return "—"
    amount = float(value)
    for unit in ("B", "KB", "MB", "GB"):
        if amount < 1000 or unit == "GB":
            return f"{amount:.1f} {unit}"
        amount /= 1000
    return "—"


class DownloaderApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("..: 3qu1n0x3 | Youtube Downloader :..")
        root.geometry("1050x600")
        root.minsize(760, 440)
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENT_DOWNLOADS)
        self.busy = False
        self.queue_visible = False
        self.formats: dict[str, dict] = {}
        self.current_sources: list[dict[str, str]] = []
        self.current_url = ""
        self.jobs: list[dict] = []
        self.folder = tk.StringVar(value=str(Path.home()))
        self.url = tk.StringVar()
        self.output_type = tk.StringVar(value="")
        self.status = tk.StringVar(value="Bağlantı girip çıktı biçimi seçin")
        self.sort_column: str | None = None
        self.sort_reverse = False
        self.queue_sort_column: str | None = None
        self.queue_sort_reverse = False
        self.error_window: tk.Toplevel | None = None
        self.error_window_item: str | None = None
        self.error_hide_after: str | None = None
        self._build()
        self.url.trace_add("write", self._url_changed)
        self._poll()

    def _build(self) -> None:
        shell = ttk.Frame(self.root)
        shell.pack(fill="both", expand=True)
        header = ttk.Frame(shell, padding=(12, 10, 12, 6))
        header.pack(fill="x")
        self.queue_toggle = ttk.Button(header, text="☰ Kuyruk (0)", command=self._toggle_queue)
        self.queue_toggle.pack(side="left")
        ttk.Label(header, text=f"Aynı anda en fazla {MAX_CONCURRENT_DOWNLOADS} indirme").pack(side="left", padx=12)

        body = ttk.Frame(shell)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self.queue_panel = ttk.LabelFrame(body, text="İndirme kuyruğu", padding=8)
        self.queue_panel.grid(row=0, column=0, sticky="nsw", padx=(10, 6), pady=(0, 10))
        self.queue_panel.grid_remove()
        self.queue_panel.rowconfigure(0, weight=1)
        self.queue_panel.columnconfigure(0, weight=1)
        queue_wrap = ttk.Frame(self.queue_panel)
        queue_wrap.grid(row=0, column=0, sticky="nsew")
        queue_wrap.rowconfigure(0, weight=1)
        queue_wrap.columnconfigure(0, weight=1)
        self.queue_table = ttk.Treeview(queue_wrap, columns=("title", "state", "progress"), show="headings", height=18, selectmode="extended")
        for col, title, width in (("title", "İçerik", 190), ("state", "Durum", 105), ("progress", "%", 42)):
            if col in ("title", "state"):
                self.queue_table.heading(col, text=title, command=lambda key=col: self._sort_queue(key))
            else:
                self.queue_table.heading(col, text=title)
            self.queue_table.column(col, width=width, anchor="w", stretch=(col == "title"))
        qscroll = ttk.Scrollbar(queue_wrap, orient="vertical", command=self.queue_table.yview)
        self.queue_table.configure(yscrollcommand=qscroll.set)
        self.queue_table.grid(row=0, column=0, sticky="nsew")
        qscroll.grid(row=0, column=1, sticky="ns")
        self.queue_table.bind("<Motion>", self._queue_hover)
        self.queue_table.bind("<Leave>", self._schedule_error_hide)
        self.queue_table.bind("<Double-1>", self._queue_double_click)
        self.queue_table.bind("<Button-3>", self._show_queue_menu)
        self.queue_menu = tk.Menu(self.root, tearoff=False)
        self.queue_menu.add_command(label="Yeniden dene", command=self._retry_selected)
        retry_menu = tk.Menu(self.queue_menu, tearoff=False)
        for output_type in OUTPUTS:
            retry_menu.add_command(label=output_type, command=lambda fmt=output_type: self._retry_selected(fmt))
        self.queue_menu.add_cascade(label="Farklı format ile yeniden dene", menu=retry_menu)
        self.queue_menu.add_separator()
        self.queue_menu.add_command(label="Tamamlananları kaldır", command=self._remove_completed)

        main = ttk.Frame(body, padding=(8, 0, 12, 10))
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(6, weight=1)

        ttk.Label(main, text="YouTube bağlantısı").grid(row=0, column=0, sticky="w", pady=(0, 5))
        url_row = ttk.Frame(main)
        url_row.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        url_row.columnconfigure(0, weight=1)
        self.url_entry = ttk.Entry(url_row, textvariable=self.url)
        self.url_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.url_entry.bind("<Control-a>", self._select_all_url)
        self.url_entry.bind("<Control-A>", self._select_all_url)
        self.list_button = ttk.Button(url_row, text="Dönüştür", command=self._list_formats)
        self.list_button.grid(row=0, column=1)

        folder_row = ttk.Frame(main)
        folder_row.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        folder_row.columnconfigure(1, weight=1)
        ttk.Label(folder_row, text="Kayıt klasörü").grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(folder_row, textvariable=self.folder).grid(row=0, column=1, sticky="ew", padx=(0, 8))
        ttk.Button(folder_row, text="Seç…", command=self._choose_folder).grid(row=0, column=2)

        output_row = ttk.Frame(main)
        output_row.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(output_row, text="Tür").pack(side="left", padx=(0, 8))
        self.output_combo = ttk.Combobox(output_row, textvariable=self.output_type, values=("— çıktı biçimi seçin —", *OUTPUTS), state="readonly", width=25)
        self.output_combo.current(0)
        self.output_combo.pack(side="left")
        self.output_combo.bind("<<ComboboxSelected>>", self._filter_formats)
        ttk.Label(output_row, text="Kaynak uzantısı tabloda gösterilir; çıktı seçimine göre dönüştürülür.").pack(side="left", padx=(10, 0))

        ttk.Label(main, text="Uygun kaynak formatlar · sütun başlığına tıklayarak sırala").grid(row=4, column=0, sticky="w", pady=(0, 5))
        table_wrap = ttk.Frame(main)
        table_wrap.grid(row=6, column=0, sticky="nsew")
        table_wrap.columnconfigure(0, weight=1)
        table_wrap.rowconfigure(0, weight=1)
        columns = ("id", "ext", "quality", "streams", "size")
        self.table = ttk.Treeview(table_wrap, columns=columns, show="headings", selectmode="browse")
        headings = (("id", "Kod"), ("ext", "Kaynak uzantısı"), ("quality", "Kalite"), ("streams", "Akışlar"), ("size", "Boyut"))
        widths = {"id": 70, "ext": 100, "quality": 160, "streams": 160, "size": 100}
        for key, title in headings:
            self.table.heading(key, text=title, command=lambda col=key: self._sort_formats(col))
            self.table.column(key, width=widths[key], stretch=(key == "streams"), anchor="w")
        scrollbar = ttk.Scrollbar(table_wrap, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.table.bind("<<TreeviewSelect>>", self._selection_changed)

        controls = ttk.Frame(main)
        controls.grid(row=7, column=0, sticky="ew", pady=(10, 0))
        controls.columnconfigure(1, weight=1)
        self.add_button = ttk.Button(controls, text="Kuyruğa ekle", command=self._add_to_queue, state="disabled")
        self.add_button.grid(row=0, column=0, sticky="w")
        ttk.Label(main, textvariable=self.status, wraplength=850).grid(row=8, column=0, sticky="w", pady=(7, 0))
        self.url_entry.focus_set()

    def _select_all_url(self, _event=None):
        self.url_entry.select_range(0, "end")
        self.url_entry.icursor("end")
        return "break"

    def _url_changed(self, *_args) -> None:
        value = self.url.get().strip()
        if value != self.current_url:
            self.current_sources = []
            self.formats.clear()
            for item in self.table.get_children():
                self.table.delete(item)
        self._update_add_button()

    def _toggle_queue(self) -> None:
        self.queue_visible = not self.queue_visible
        if self.queue_visible:
            self.queue_panel.grid()
        else:
            self.queue_panel.grid_remove()
        self._update_queue_button()

    def _update_queue_button(self) -> None:
        running = sum(job["state"] == "İndiriliyor" for job in self.jobs)
        waiting = sum(job["state"] == "Bekliyor" for job in self.jobs)
        self.queue_toggle.configure(text=f"☰ Kuyruk ({running} aktif, {waiting} bekliyor)")

    def _choose_folder(self) -> None:
        path = filedialog.askdirectory(initialdir=self.folder.get())
        if path:
            self.folder.set(path)

    def _set_busy(self, busy: bool) -> None:
        self.busy = busy
        self.list_button.configure(state="disabled" if busy else "normal")
        self._update_add_button()

    def _update_add_button(self) -> None:
        url_ready = self.url.get().strip().startswith(("https://", "http://"))
        output_ready = self.output_type.get() in OUTPUTS
        enabled = url_ready and output_ready
        self.add_button.configure(state="normal" if enabled else "disabled")

    def _list_formats(self) -> None:
        url = self.url.get().strip()
        if not url.startswith(("https://", "http://")):
            messagebox.showerror("Bağlantı gerekli", "Geçerli bir http:// veya https:// video/oynatma listesi bağlantısı girin.")
            return
        if yt_dlp is None:
            messagebox.showerror("Kurulum eksik", "yt-dlp bulunamadı. install.sh dosyasını çalıştırın.")
            return
        self._set_busy(True)
        self.current_sources = []
        self.formats.clear()
        self.sort_column = None
        self.sort_reverse = False
        for item in self.table.get_children():
            self.table.delete(item)
        self.status.set("Video/oynatma listesi kaynak formatları alınıyor…")
        threading.Thread(target=self._fetch_formats, args=(url,), daemon=True).start()

    @staticmethod
    def _entry_url(entry: dict, fallback_url: str) -> str:
        video_id = entry.get("id")
        extractor = str(entry.get("extractor_key") or entry.get("ie_key") or "").lower()
        if video_id and "youtube" in extractor:
            return f"https://www.youtube.com/watch?v={video_id}"
        for key in ("webpage_url", "original_url", "url"):
            value = entry.get(key)
            if isinstance(value, str) and value.startswith(("https://", "http://")):
                return value
        if video_id and (not extractor or "youtube" in extractor):
            return f"https://www.youtube.com/watch?v={video_id}"
        value = entry.get("url")
        if isinstance(value, str) and value:
            return value
        return fallback_url

    @staticmethod
    def _format_rows(info: dict) -> list[tuple[str, str, str, str, str]]:
        rows = []
        for item in info.get("formats") or []:
            format_id = str(item.get("format_id", ""))
            if not format_id:
                continue
            video = item.get("vcodec") not in (None, "none")
            audio = item.get("acodec") not in (None, "none")
            streams = "Video + ses" if video and audio else "Yalnızca video" if video else "Yalnızca ses" if audio else "Akış bilgisi yok"
            height = item.get("height")
            quality = f"{height}p" if height else (item.get("format_note") or item.get("resolution") or "—")
            if item.get("fps"):
                quality += f" · {item['fps']:g} fps"
            rows.append((format_id, item.get("ext") or "?", quality, streams, size_text(item.get("filesize") or item.get("filesize_approx"))))
        return rows

    def _fetch_formats(self, url: str) -> None:
        try:
            options = {
                "quiet": True,
                "no_warnings": True,
                "skip_download": True,
                "noplaylist": False,
                "extract_flat": "in_playlist",
                "ignoreerrors": True,
                "socket_timeout": 15,
                "retries": 1,
                "extractor_retries": 1,
            }
            with yt_dlp.YoutubeDL(options) as downloader:
                info = downloader.extract_info(url, download=False)
                if not info:
                    raise RuntimeError("Bağlantıdan video bilgisi alınamadı.")
                entries = info.get("entries")
                is_playlist = entries is not None
                if is_playlist:
                    playlist_entries = [entry for entry in entries if entry]
                    if not playlist_entries:
                        raise RuntimeError("Oynatma listesinde erişilebilir video bulunamadı.")
                    sources = [{"url": self._entry_url(entry, url), "title": str(entry.get("title") or entry.get("id") or "Video")} for entry in playlist_entries]
                    first_url = sources[0]["url"]
                    detail_options = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True, "socket_timeout": 15, "retries": 1, "extractor_retries": 1}
                    with yt_dlp.YoutubeDL(detail_options) as detail_downloader:
                        format_info = detail_downloader.extract_info(first_url, download=False)
                    label = f"Oynatma listesi · {len(sources)} video"
                else:
                    sources = [{"url": url, "title": str(info.get("title") or "Video")}]
                    format_info = info if info.get("formats") else None
                    if format_info is None:
                        detail_options = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True, "socket_timeout": 15, "retries": 1, "extractor_retries": 1}
                        with yt_dlp.YoutubeDL(detail_options) as detail_downloader:
                            format_info = detail_downloader.extract_info(url, download=False)
                    label = "Tek video"
                rows = self._format_rows(format_info or {})
                if not rows:
                    raise RuntimeError("Bu bağlantı için indirilebilir format bulunamadı.")
                self.events.put(("formats", {"url": url, "rows": rows, "sources": sources, "label": label}))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def _sort_formats(self, column: str) -> None:
        if self.sort_column == column:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = column
            self.sort_reverse = False
        self._filter_formats()

    @staticmethod
    def _sort_key(column: str, row: tuple) -> tuple:
        value = row[("id", "ext", "quality", "streams", "size").index(column)]
        if column == "quality":
            match = re.search(r"(\d+)", str(value))
            return (int(match.group(1)) if match else -1, str(value).lower())
        if column == "size":
            match = re.match(r"([\d.]+)\s*(B|KB|MB|GB)", str(value))
            units = {"B": 1, "KB": 1000, "MB": 1000**2, "GB": 1000**3}
            return float(match.group(1)) * units[match.group(2)] if match else -1
        if column == "id" and str(value).isdigit():
            return (0, int(value))
        return (1, str(value).lower())

    def _filter_formats(self, _event=None) -> None:
        selected_id = self.table.selection()[0] if self.table.selection() else None
        output_type = self.output_type.get()
        visible = []
        for format_id, info in self.formats.items():
            row = info["values"]
            streams = row[3]
            if output_type.endswith("(ses)") and streams == "Yalnızca video":
                continue
            if output_type.endswith("(video)") and streams == "Yalnızca ses":
                continue
            visible.append((format_id, row))
        if self.sort_column:
            visible.sort(key=lambda pair: self._sort_key(self.sort_column, pair[1]), reverse=self.sort_reverse)
        for item in self.table.get_children():
            self.table.delete(item)
        for format_id, row in visible:
            self.table.insert("", "end", iid=format_id, values=row)
        if selected_id and any(format_id == selected_id for format_id, _ in visible):
            self.table.selection_set(selected_id)
        self._update_add_button()
        if self.formats:
            self.status.set(f"{output_type}: {len(visible)} uygun kaynak formatı. {len(self.current_sources)} video hazır.")

    def _selection_changed(self, _event=None) -> None:
        self._update_add_button()

    def _add_to_queue(self) -> None:
        url = self.url.get().strip()
        output_type = self.output_type.get()
        if not url.startswith(("https://", "http://")) or output_type not in OUTPUTS:
            return
        folder = Path(self.folder.get()).expanduser()
        if not folder.is_dir():
            messagebox.showerror("Klasör bulunamadı", "Kayıt klasörünü seçin veya oluşturun.")
            return
        self.queue_visible = True
        self.queue_panel.grid()
        self._update_queue_button()
        selected = self.table.selection() if self.current_url == url else ()
        format_id = selected[0] if selected else ""
        row = self.formats.get(format_id, {}).get("values", [])
        streams = row[3] if len(row) > 3 else ""
        if output_type.endswith("(video)") and streams == "Yalnızca ses":
            messagebox.showerror("Video akışı yok", "Seçtiğiniz kaynak yalnızca ses içeriyor. Video içeren bir kaynak seçin.")
            return
        if self.current_url == url and self.current_sources:
            self._append_jobs(self.current_sources, folder, format_id, streams, output_type)
            self.url.set("")
        else:
            self.status.set("Bağlantı video/oynatma listesi olarak çözümleniyor…")
            threading.Thread(target=self._resolve_for_queue, args=(url, str(folder), format_id, streams, output_type), daemon=True).start()
            self.url.set("")

    def _append_jobs(self, sources: list[dict[str, str]], folder: Path, format_id: str, streams: str, output_type: str) -> None:
        for source in sources:
            self.jobs.append({
                "id": uuid.uuid4().hex,
                "url": source["url"],
                "title": source["title"],
                "format_id": format_id,
                "streams": streams,
                "output_type": output_type,
                "folder": str(folder),
                "state": "Bekliyor",
                "progress": 0,
                "speed": "",
                "error": "",
            })
        self._refresh_queue()
        self.queue_visible = True
        self.queue_panel.grid()
        self._update_queue_button()
        self.status.set(f"{len(sources)} video kuyruğa eklendi. Eşzamanlı indirme sınırı {MAX_CONCURRENT_DOWNLOADS}.")
        self._schedule_jobs()

    def _resolve_for_queue(self, url: str, folder: str, format_id: str, streams: str, output_type: str) -> None:
        try:
            options = {
                "quiet": True,
                "no_warnings": True,
                "skip_download": True,
                "noplaylist": False,
                "extract_flat": "in_playlist",
                "ignoreerrors": True,
                "socket_timeout": 15,
                "retries": 1,
                "extractor_retries": 1,
            }
            with yt_dlp.YoutubeDL(options) as downloader:
                info = downloader.extract_info(url, download=False)
            if not info:
                raise RuntimeError("Bağlantıdan video bilgisi alınamadı.")
            entries = info.get("entries")
            if entries is not None:
                sources = [
                    {"url": self._entry_url(entry, url), "title": str(entry.get("title") or entry.get("id") or "Video")}
                    for entry in entries if entry
                ]
                if not sources:
                    raise RuntimeError("Oynatma listesinde erişilebilir video bulunamadı.")
            else:
                sources = [{"url": url, "title": str(info.get("title") or "Video")}]
            self.events.put(("enqueue_resolved", (sources, folder, format_id, streams, output_type)))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def _refresh_queue(self) -> None:
        selected = self.queue_table.selection()
        focused = self.queue_table.focus()
        for item in self.queue_table.get_children():
            self.queue_table.delete(item)
        jobs = list(self.jobs)
        if self.queue_sort_column == "title":
            jobs.sort(key=lambda job: str(job["title"]).casefold(), reverse=self.queue_sort_reverse)
        elif self.queue_sort_column == "state":
            jobs.sort(key=lambda job: ("Hata" if job["error"] else job["state"]).casefold(), reverse=self.queue_sort_reverse)
        for job in jobs:
            title = job["title"] or job["url"]
            state = job["state"]
            if job["error"]:
                state = "Hata: " + job["error"][:45]
            elif job["state"] == "İndiriliyor" and job["speed"]:
                state = f"İndiriliyor · {job['speed']}"
            self.queue_table.insert("", "end", iid=job["id"], values=(title, state, int(job["progress"])))
        keep = [item_id for item_id in selected if self.queue_table.exists(item_id)]
        if keep:
            self.queue_table.selection_set(keep)
        if focused and self.queue_table.exists(focused):
            self.queue_table.focus(focused)

    def _queue_hover(self, event) -> None:
        self._cancel_error_hide()
        item_id = self.queue_table.identify_row(event.y)
        job = next((item for item in self.jobs if item["id"] == item_id), None)
        if job and job["error"]:
            self._show_error_details(item_id, job["error"], event.x_root, event.y_root)
        elif self.error_window is not None:
            self._hide_error_details()

    def _schedule_error_hide(self, _event=None) -> None:
        self._cancel_error_hide()
        if self.error_window is not None:
            self.error_hide_after = self.root.after(180, self._hide_error_if_outside)

    def _hide_error_if_outside(self) -> None:
        self.error_hide_after = None
        if self.error_window is None or not self.error_window.winfo_exists():
            return
        widget = self.root.winfo_containing(self.root.winfo_pointerx(), self.root.winfo_pointery())
        while widget is not None:
            if widget is self.error_window:
                return
            widget = getattr(widget, "master", None)
        self._hide_error_details()

    def _cancel_error_hide(self, _event=None) -> None:
        if self.error_hide_after is not None:
            self.root.after_cancel(self.error_hide_after)
            self.error_hide_after = None

    def _sort_queue(self, column: str) -> None:
        if self.queue_sort_column == column:
            self.queue_sort_reverse = not self.queue_sort_reverse
        else:
            self.queue_sort_column = column
            self.queue_sort_reverse = False
        self._refresh_queue()

    def _show_error_details(self, item_id: str, error: str, x: int, y: int) -> None:
        if self.error_window is not None and self.error_window.winfo_exists():
            if self.error_window_item == item_id:
                return
            for child in self.error_window.winfo_children():
                if isinstance(child, ttk.Frame):
                    for widget in child.winfo_children():
                        if isinstance(widget, tk.Text):
                            widget.configure(state="normal")
                            widget.delete("1.0", "end")
                            widget.insert("1.0", error)
                            widget.configure(state="disabled")
            self.error_window.title("Tam hata açıklaması")
            self.error_window_item = item_id
            return

        win = tk.Toplevel(self.root)
        self.error_window = win
        self.error_window_item = item_id
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        screen_w = win.winfo_screenwidth()
        screen_h = win.winfo_screenheight()
        width = min(780, max(520, screen_w - 40))
        height = min(520, max(300, screen_h - 60))
        pos_x = min(x + 16, max(0, screen_w - width - 10))
        pos_y = min(y + 16, max(0, screen_h - height - 10))
        win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")
        panel = ttk.Frame(win, padding=8)
        panel.pack(fill="both", expand=True)
        title_row = ttk.Frame(panel)
        title_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        title_row.columnconfigure(0, weight=1)
        ttk.Label(title_row, text="Hata açıklaması", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Button(title_row, text="×", width=3, command=self._hide_error_details).grid(row=0, column=1, sticky="e")
        panel.rowconfigure(1, weight=1)
        panel.columnconfigure(0, weight=1)
        text = tk.Text(panel, wrap="word", height=12)
        scrollbar = ttk.Scrollbar(panel, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scrollbar.set)
        text.insert("1.0", error)
        text.configure(state="disabled")
        text.grid(row=1, column=0, sticky="nsew")
        scrollbar.grid(row=1, column=1, sticky="ns")
        for widget in (win, panel, title_row, text, scrollbar):
            widget.bind("<Leave>", self._schedule_error_hide, add="+")
            widget.bind("<Enter>", self._cancel_error_hide, add="+")

    def _show_queue_menu(self, event) -> None:
        item_id = self.queue_table.identify_row(event.y)
        if item_id and item_id not in self.queue_table.selection():
            self.queue_table.selection_set(item_id)
            self.queue_table.focus(item_id)
        selected_ids = self.queue_table.selection()
        selected_jobs = [item for item in self.jobs if item["id"] in selected_ids]
        can_retry = any(job["state"] == "Hata" for job in selected_jobs)
        can_change_format = any(job["state"] in ("Hata", "Bekliyor") for job in selected_jobs)
        completed = any(item["state"] == "Tamamlandı" for item in self.jobs)
        self.queue_menu.entryconfigure("Yeniden dene", state="normal" if can_retry else "disabled")
        self.queue_menu.entryconfigure("Farklı format ile yeniden dene", state="normal" if can_change_format else "disabled")
        self.queue_menu.entryconfigure("Tamamlananları kaldır", state="normal" if completed else "disabled")
        try:
            self.queue_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.queue_menu.grab_release()

    def _retry_selected(self, output_type: str | None = None) -> None:
        selection = self.queue_table.selection()
        if not selection:
            return
        selected_jobs = [job for job in self.jobs if job["id"] in selection]
        for job in selected_jobs:
            if job["state"] in ("İndiriliyor", "Tamamlandı"):
                continue
            if output_type is None and job["state"] != "Hata":
                continue
            if output_type is not None:
                job["output_type"] = output_type
                if output_type.endswith("(ses)") and job["streams"] == "Yalnızca video":
                    job["format_id"] = ""
                    job["streams"] = ""
                elif output_type.endswith("(video)") and job["streams"] == "Yalnızca ses":
                    job["format_id"] = ""
                    job["streams"] = ""
            job["state"] = "Bekliyor"
            job["error"] = ""
            job["progress"] = 0
            job["speed"] = ""
        self._hide_error_details()
        self._schedule_jobs()

    def _remove_completed(self) -> None:
        self.jobs = [job for job in self.jobs if job["state"] != "Tamamlandı"]
        self._refresh_queue()
        self._update_queue_button()

    def _hide_error_details(self) -> None:
        self._cancel_error_hide()
        if self.error_window is not None:
            try:
                self.error_window.destroy()
            except tk.TclError:
                pass
        self.error_window = None
        self.error_window_item = None

    def _queue_double_click(self, event) -> None:
        item_id = self.queue_table.identify_row(event.y)
        job = next((item for item in self.jobs if item["id"] == item_id), None)
        if not job or job["state"] != "Hata":
            return
        job["state"] = "Bekliyor"
        job["error"] = ""
        job["progress"] = 0
        job["speed"] = ""
        self._hide_error_details()
        self._schedule_jobs()

    def _schedule_jobs(self) -> None:
        running = sum(job["state"] == "İndiriliyor" for job in self.jobs)
        for job in self.jobs:
            if running >= MAX_CONCURRENT_DOWNLOADS:
                break
            if job["state"] != "Bekliyor":
                continue
            job["state"] = "İndiriliyor"
            running += 1
            self.executor.submit(self._download_job, dict(job))
        self._refresh_queue()
        self._update_queue_button()

    def _download_job(self, job: dict) -> None:
        def hook(data: dict) -> None:
            if data.get("status") == "downloading":
                total = data.get("total_bytes") or data.get("total_bytes_estimate")
                percent = float(data.get("downloaded_bytes", 0)) * 100 / total if total else job["progress"]
                self.events.put(("job_progress", (job["id"], percent, data.get("_speed_str", "").strip())))

        output_type = job["output_type"]
        format_id = job["format_id"]
        streams = job["streams"]
        output = output_type.split(" ", 1)[0].lower()
        if output_type.endswith("(ses)"):
            fmt = (f"{format_id}/bestaudio/best" if format_id else "bestaudio/best")
        elif output_type.endswith("(video)") and streams == "Yalnızca video":
            fmt = f"{format_id}+bestaudio/best"
        else:
            fmt = f"{format_id}/best" if format_id else "bestvideo+bestaudio/best"

        options = {
            "format": fmt,
            "outtmpl": str(Path(job["folder"]) / "%(title).180B.%(ext)s"),
            "noplaylist": True,
            "progress_hooks": [hook],
            "quiet": True,
            "no_warnings": True,
        }
        if output_type.endswith("(ses)"):
            options["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": output}]
        elif output_type.endswith("(video)"):
            options["merge_output_format"] = output
            options["postprocessors"] = [{"key": "FFmpegVideoRemuxer", "preferedformat": output}]
        if os.name == "nt":
            bundled_ffmpeg = Path(__file__).resolve().parent / "ffmpeg" / "ffmpeg.exe"
            if bundled_ffmpeg.is_file():
                options["ffmpeg_location"] = str(bundled_ffmpeg)
            elif shutil.which("ffmpeg"):
                options["ffmpeg_location"] = shutil.which("ffmpeg")
        try:
            with yt_dlp.YoutubeDL(options) as downloader:
                downloader.download([job["url"]])
            self.events.put(("job_done", job["id"]))
        except Exception as exc:
            self.events.put(("job_error", (job["id"], str(exc))))

    def _poll(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "formats":
                    self._set_busy(False)
                    result = value
                    self.current_url = result["url"]
                    self.formats = {row[0]: {"values": row} for row in result["rows"]}
                    self.current_sources = result["sources"]
                    self._filter_formats()
                    self.status.set(f"{result['label']} bulundu. Kaynak format tablosu isteğe bağlıdır.")
                elif kind == "error":
                    self._set_busy(False)
                    self.status.set("Bağlantı işlenemedi.")
                    messagebox.showerror("İşlem hatası", f"{value}\n\n{RETRY_HINT}")
                elif kind == "enqueue_resolved":
                    sources, folder, format_id, streams, output_type = value
                    self._append_jobs(sources, Path(folder), format_id, streams, output_type)
                elif kind == "job_progress":
                    job_id, percent, speed = value
                    job = next((item for item in self.jobs if item["id"] == job_id), None)
                    if job:
                        job["progress"] = max(0, min(100, percent))
                        job["speed"] = speed
                        self._refresh_queue()
                        self._update_queue_button()
                elif kind == "job_done":
                    job = next((item for item in self.jobs if item["id"] == value), None)
                    if job:
                        job["state"] = "Tamamlandı"
                        job["progress"] = 100
                        job["speed"] = ""
                    self._schedule_jobs()
                elif kind == "job_error":
                    job_id, error = value
                    job = next((item for item in self.jobs if item["id"] == job_id), None)
                    if job:
                        job["state"] = "Hata"
                        job["error"] = f"{error}\n\n{RETRY_HINT}"
                        job["speed"] = ""
                    self._schedule_jobs()
        except queue.Empty:
            pass
        self.root.after(150, self._poll)


def main() -> None:
    root = tk.Tk()
    DownloaderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
