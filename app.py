import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import sys

try:
    import yt_dlp
except ImportError:
    messagebox.showerror("Missing Dependency", "yt-dlp is not installed.\nRun: pip install yt-dlp")
    sys.exit(1)


# ─────────────────────────────────────────────
#  THEME / PALETTE
# ─────────────────────────────────────────────
BG        = "#0d0f14"
SURFACE   = "#151820"
CARD      = "#1c2030"
BORDER    = "#252a3a"
ACCENT    = "#5865f2"
ACCENT2   = "#7289ff"
SUCCESS   = "#3ba55c"
ERROR     = "#ed4245"
TEXT      = "#e8eaf0"
TEXT_DIM  = "#7b82a0"
FONT_MAIN = ("Segoe UI", 10)
FONT_HEAD = ("Segoe UI Semibold", 12)
FONT_BIG  = ("Segoe UI Semibold", 18)


# ─────────────────────────────────────────────
#  DOWNLOADER LOGIC
# ─────────────────────────────────────────────
class Downloader:
    def __init__(self, on_progress, on_status, on_done):
        self.on_progress = on_progress
        self.on_status   = on_status
        self.on_done     = on_done

    def _hook(self, d):
        if d["status"] == "downloading":
            pct_raw = d.get("_percent_str", "0%").strip().replace("%", "")
            try:
                pct = float(pct_raw)
            except ValueError:
                pct = 0
            speed = d.get("_speed_str", "").strip()
            eta   = d.get("_eta_str", "").strip()
            self.on_progress(pct, f"Downloading… {pct:.1f}%  |  {speed}  |  ETA {eta}")
        elif d["status"] == "finished":
            self.on_status("Processing file…")

    def download(self, url, fmt, quality, out_dir):
        if fmt == "MP3 (Audio)":
            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": os.path.join(out_dir, "%(title)s.%(ext)s"),
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }],
                "progress_hooks": [self._hook],
                "quiet": True,
                "no_warnings": True,
            }
        else:
            q_map = {
                "Best Available": "bestvideo[vcodec^=avc1]+bestaudio/bestvideo+bestaudio/best",
                "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
                "720p":  "bestvideo[height<=720]+bestaudio/best[height<=720]",
                "480p":  "bestvideo[height<=480]+bestaudio/best[height<=480]",
                "360p":  "bestvideo[height<=360]+bestaudio/best[height<=360]",
            }
            ydl_opts = {
                "format": q_map.get(quality, "best"),
                "outtmpl": os.path.join(out_dir, "%(title)s.%(ext)s"),
                "merge_output_format": "mp4",
                "progress_hooks": [self._hook],
                "quiet": True,
                "no_warnings": True,
            }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get("title", "Unknown")
            self.on_done(True, title)
        except Exception as e:
            self.on_done(False, str(e))


# ─────────────────────────────────────────────
#  MAIN APP
# ─────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("VidGet  •  Multi-Platform Downloader")
        self.geometry("720x600")
        self.minsize(640, 540)
        self.configure(bg=BG)
        self._build_ui()
        self._apply_style()
        self._busy = False

    # ── ttk style ──────────────────────────────
    def _apply_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("TFrame",      background=BG)
        style.configure("Card.TFrame", background=CARD)

        style.configure("TLabel",
            background=BG, foreground=TEXT,
            font=FONT_MAIN)
        style.configure("Dim.TLabel",
            background=BG, foreground=TEXT_DIM,
            font=("Segoe UI", 9))
        style.configure("Card.TLabel",
            background=CARD, foreground=TEXT,
            font=FONT_MAIN)
        style.configure("Head.TLabel",
            background=BG, foreground=TEXT,
            font=FONT_BIG)

        style.configure("TEntry",
            fieldbackground=SURFACE, foreground=TEXT,
            insertcolor=TEXT, borderwidth=0,
            relief="flat", font=FONT_MAIN)
        style.map("TEntry", fieldbackground=[("focus", SURFACE)])

        style.configure("TCombobox",
            fieldbackground=SURFACE, foreground=TEXT,
            background=SURFACE, selectbackground=ACCENT,
            selectforeground=TEXT, borderwidth=0,
            relief="flat", font=FONT_MAIN, arrowcolor=TEXT_DIM)
        style.map("TCombobox",
            fieldbackground=[("readonly", SURFACE)],
            selectbackground=[("readonly", SURFACE)],
            selectforeground=[("readonly", TEXT)])

        style.configure("Accent.TButton",
            background=ACCENT, foreground=TEXT,
            font=("Segoe UI Semibold", 10),
            relief="flat", borderwidth=0, padding=(16, 8))
        style.map("Accent.TButton",
            background=[("active", ACCENT2), ("disabled", BORDER)],
            foreground=[("disabled", TEXT_DIM)])

        style.configure("Ghost.TButton",
            background=SURFACE, foreground=TEXT_DIM,
            font=FONT_MAIN, relief="flat",
            borderwidth=0, padding=(10, 7))
        style.map("Ghost.TButton",
            background=[("active", CARD)],
            foreground=[("active", TEXT)])

        style.configure("TProgressbar",
            troughcolor=BORDER, background=ACCENT,
            borderwidth=0, thickness=6)

    # ── UI layout ──────────────────────────────
    def _build_ui(self):
        root = ttk.Frame(self, padding=30)
        root.pack(fill="both", expand=True)

        # ── header
        hdr = ttk.Frame(root)
        hdr.pack(fill="x", pady=(0, 28))

        tk.Label(hdr, text="VidGet", font=("Segoe UI Semibold", 22),
                 bg=BG, fg=TEXT).pack(side="left")
        tk.Label(hdr, text="  multi-platform downloader",
                 font=("Segoe UI", 11), bg=BG, fg=TEXT_DIM).pack(side="left", pady=(6, 0))

        # ── supported platforms badge row
        badge_row = ttk.Frame(root)
        badge_row.pack(fill="x", pady=(0, 22))
        platforms = ["YouTube", "TikTok", "Instagram", "Twitter/X", "Facebook", "Vimeo", "1000+ sites"]
        for p in platforms:
            tk.Label(badge_row, text=p,
                     font=("Segoe UI", 8), bg=BORDER, fg=TEXT_DIM,
                     padx=8, pady=3).pack(side="left", padx=(0, 6))

        # ── URL input card
        self._section_label(root, "VIDEO URL")
        url_frame = tk.Frame(root, bg=SURFACE, bd=0)
        url_frame.pack(fill="x", pady=(4, 18), ipady=2)

        self.url_var = tk.StringVar()
        url_entry = tk.Entry(url_frame, textvariable=self.url_var,
                             bg=SURFACE, fg=TEXT, insertbackground=TEXT,
                             relief="flat", font=("Segoe UI", 10),
                             bd=0)
        url_entry.pack(side="left", fill="x", expand=True, padx=14, pady=10)
        url_entry.insert(0, "Paste URL here…")
        url_entry.bind("<FocusIn>",  self._clear_placeholder)
        url_entry.bind("<FocusOut>", self._add_placeholder)

        ttk.Button(url_frame, text="Paste", style="Ghost.TButton",
                   command=self._paste_url).pack(side="right", padx=6)

        # ── options row
        opt_row = ttk.Frame(root)
        opt_row.pack(fill="x", pady=(0, 18))

        # format
        fmt_col = ttk.Frame(opt_row)
        fmt_col.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self._section_label(fmt_col, "FORMAT")
        self.fmt_var = tk.StringVar(value="MP4 (Video)")
        fmt_cb = ttk.Combobox(fmt_col, textvariable=self.fmt_var,
                              values=["MP4 (Video)", "MP3 (Audio)"],
                              state="readonly", font=FONT_MAIN)
        fmt_cb.pack(fill="x", pady=(4, 0), ipady=6)
        fmt_cb.bind("<<ComboboxSelected>>", self._on_fmt_change)

        # quality
        qual_col = ttk.Frame(opt_row)
        qual_col.pack(side="left", fill="x", expand=True, padx=(10, 0))
        self._section_label(qual_col, "QUALITY")
        self.qual_var = tk.StringVar(value="Best Available")
        self.qual_cb = ttk.Combobox(qual_col, textvariable=self.qual_var,
                                    values=["Best Available", "1080p", "720p", "480p", "360p"],
                                    state="readonly", font=FONT_MAIN)
        self.qual_cb.pack(fill="x", pady=(4, 0), ipady=6)

        # ── output folder
        self._section_label(root, "SAVE TO")
        dir_frame = tk.Frame(root, bg=SURFACE)
        dir_frame.pack(fill="x", pady=(4, 22))

        self.dir_var = tk.StringVar(value=os.path.expanduser("~/Downloads"))
        dir_entry = tk.Entry(dir_frame, textvariable=self.dir_var,
                             bg=SURFACE, fg=TEXT, insertbackground=TEXT,
                             relief="flat", font=("Segoe UI", 10), bd=0)
        dir_entry.pack(side="left", fill="x", expand=True, padx=14, pady=10)

        ttk.Button(dir_frame, text="Browse", style="Ghost.TButton",
                   command=self._browse).pack(side="right", padx=6)

        # ── download button
        self.dl_btn = ttk.Button(root, text="⬇  Download",
                                 style="Accent.TButton",
                                 command=self._start_download)
        self.dl_btn.pack(fill="x", pady=(0, 20), ipady=4)

        # ── progress area
        prog_frame = ttk.Frame(root)
        prog_frame.pack(fill="x")

        self.prog_var = tk.DoubleVar(value=0)
        self.progress = ttk.Progressbar(prog_frame, variable=self.prog_var,
                                        maximum=100, style="TProgressbar")
        self.progress.pack(fill="x")

        self.status_var = tk.StringVar(value="Ready")
        tk.Label(prog_frame, textvariable=self.status_var,
                 bg=BG, fg=TEXT_DIM, font=("Segoe UI", 9),
                 anchor="w").pack(fill="x", pady=(6, 0))

        # ── history log
        self._section_label(root, "HISTORY")
        log_frame = tk.Frame(root, bg=SURFACE, bd=0)
        log_frame.pack(fill="both", expand=True, pady=(4, 0))

        self.log = tk.Text(log_frame, bg=SURFACE, fg=TEXT_DIM,
                           font=("Segoe UI", 9), relief="flat",
                           bd=0, state="disabled", wrap="word",
                           height=5, cursor="arrow",
                           selectbackground=BORDER)
        scroll = tk.Scrollbar(log_frame, command=self.log.yview, bg=SURFACE,
                              troughcolor=SURFACE, relief="flat")
        self.log.configure(yscrollcommand=scroll.set)
        self.log.pack(side="left", fill="both", expand=True, padx=10, pady=8)
        scroll.pack(side="right", fill="y")

        # color tags for log
        self.log.tag_configure("ok",  foreground=SUCCESS)
        self.log.tag_configure("err", foreground=ERROR)
        self.log.tag_configure("dim", foreground=TEXT_DIM)

    # ── helpers ────────────────────────────────
    def _section_label(self, parent, text):
        tk.Label(parent, text=text,
                 font=("Segoe UI Semibold", 7), bg=BG, fg=TEXT_DIM,
                 anchor="w").pack(fill="x")

    def _clear_placeholder(self, e):
        if e.widget.get() == "Paste URL here…":
            e.widget.delete(0, "end")
            e.widget.configure(fg=TEXT)

    def _add_placeholder(self, e):
        if not e.widget.get():
            e.widget.insert(0, "Paste URL here…")
            e.widget.configure(fg=TEXT_DIM)

    def _paste_url(self):
        try:
            clip = self.clipboard_get()
            self.url_var.set(clip)
        except Exception:
            pass

    def _browse(self):
        folder = filedialog.askdirectory(initialdir=self.dir_var.get())
        if folder:
            self.dir_var.set(folder)

    def _on_fmt_change(self, *_):
        if self.fmt_var.get() == "MP3 (Audio)":
            self.qual_cb.configure(state="disabled")
            self.qual_var.set("—")
        else:
            self.qual_cb.configure(state="readonly")
            self.qual_var.set("Best Available")

    def _log(self, msg, tag="dim"):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n", tag)
        self.log.see("end")
        self.log.configure(state="disabled")

    # ── download ───────────────────────────────
    def _start_download(self):
        if self._busy:
            return

        url = self.url_var.get().strip()
        if not url or url == "Paste URL here…":
            messagebox.showwarning("No URL", "Please paste a video URL first.")
            return

        out_dir = self.dir_var.get().strip()
        if not os.path.isdir(out_dir):
            messagebox.showerror("Bad Folder", f"Folder not found:\n{out_dir}")
            return

        self._busy = True
        self.dl_btn.configure(state="disabled", text="Downloading…")
        self.prog_var.set(0)
        self.status_var.set("Starting…")
        self._log(f"↓  {url}", "dim")

        downloader = Downloader(
            on_progress=self._on_progress,
            on_status=self._on_status,
            on_done=self._on_done,
        )

        thread = threading.Thread(
            target=downloader.download,
            args=(url, self.fmt_var.get(), self.qual_var.get(), out_dir),
            daemon=True,
        )
        thread.start()

    def _on_progress(self, pct, msg):
        self.after(0, lambda: self.prog_var.set(pct))
        self.after(0, lambda: self.status_var.set(msg))

    def _on_status(self, msg):
        self.after(0, lambda: self.status_var.set(msg))

    def _on_done(self, success, info):
        def _update():
            self._busy = False
            self.dl_btn.configure(state="normal", text="⬇  Download")
            if success:
                self.prog_var.set(100)
                self.status_var.set(f"✓  Done — {info}")
                self._log(f"✓  {info}", "ok")
            else:
                self.prog_var.set(0)
                self.status_var.set("✗  Error — check log")
                self._log(f"✗  {info}", "err")
        self.after(0, _update)


# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = App()
    app.mainloop()