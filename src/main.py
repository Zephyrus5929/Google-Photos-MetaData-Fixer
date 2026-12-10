#!/usr/bin/env python3
"""
Google Takeout Metadata Fixer - Material You dark theme GUI.

All file logic lives in ``takeout_core.py``; this module is only the Tk front end.
Worker threads never touch widgets: they put messages on ``ui_queue`` and the
main thread drains it on a timer.

Requirements:
    pip install -r requirements.txt      (ExifTool recommended, see README)

Author: Zephyrus5929
License: MIT
"""

import os
import queue
import sys
import threading
import time
import traceback
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, scrolledtext
    import takeout_core as core
except ImportError as e:
    print(f"Missing required package: {e}")
    print("\nInstall requirements with:")
    print("pip install -r requirements.txt")
    sys.exit(1)

try:  # drag & drop is optional
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except Exception:
    HAS_DND = False

MAX_LOG_LINES = 5000


class MaterialColors:
    """Material Design 3 dark palette"""
    PRIMARY = '#A8C7FA'
    PRIMARY_CONTAINER = '#1E3A5F'
    ON_PRIMARY = '#00131F'
    ON_PRIMARY_CONTAINER = '#D3E3FD'
    SECONDARY = '#C2C7F0'
    SECONDARY_CONTAINER = '#2E3147'
    SURFACE = '#131316'
    SURFACE_VARIANT = '#1C1C1F'
    SURFACE_CONTAINER = '#232327'
    SURFACE_CONTAINER_HIGH = '#2C2C30'
    ON_SURFACE = '#E6E1E5'
    ON_SURFACE_VARIANT = '#C4C6D0'
    OUTLINE = '#49454F'
    OUTLINE_VARIANT = '#363639'
    SUCCESS = '#7DD87D'
    WARNING = '#F4B860'
    ERROR = '#F48771'
    INFO = '#82CFFF'
    SCROLLBAR_BG = '#1C1C1F'
    SCROLLBAR_THUMB = '#49454F'
    SCROLLBAR_THUMB_HOVER = '#5F5B6B'


class ModernCard(tk.Frame):
    """Card with a subtle border"""
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=MaterialColors.SURFACE_CONTAINER,
                         highlightbackground=MaterialColors.OUTLINE_VARIANT,
                         highlightthickness=1, **kwargs)


class MaterialButton(tk.Canvas):
    """Canvas button with hover effect; ``state='disabled'`` is supported."""
    def __init__(self, parent, text="Button", command=None, style="filled", width=120, height=40):
        super().__init__(parent, width=width, height=height,
                         bg=MaterialColors.SURFACE, highlightthickness=0)
        self.text, self.command, self.style = text, command, style
        self.btn_width, self.btn_height = width, height
        self.is_hovered = False
        self.is_disabled = False
        self.bind('<Enter>', self._on_enter)
        self.bind('<Leave>', self._on_leave)
        self.bind('<Button-1>', self._on_click)
        self.draw_button()

    def draw_button(self):
        c = MaterialColors
        self.delete('all')
        if self.is_disabled:
            bg, fg, border = c.SURFACE_VARIANT, c.OUTLINE, c.OUTLINE_VARIANT
        elif self.style == "filled":
            bg = c.PRIMARY_CONTAINER if self.is_hovered else c.PRIMARY
            fg, border = c.ON_PRIMARY, bg
        elif self.style == "tonal":
            bg = c.SURFACE_CONTAINER_HIGH if self.is_hovered else c.SECONDARY_CONTAINER
            fg, border = c.SECONDARY, bg
        else:
            bg = c.SURFACE_CONTAINER_HIGH if self.is_hovered else c.SURFACE_CONTAINER
            fg = c.PRIMARY
            border = c.PRIMARY if self.is_hovered else c.OUTLINE
        self._rounded_rect(2, 2, self.btn_width - 2, self.btn_height - 2, 20,
                           fill=bg, outline=border, width=2)
        self.create_text(self.btn_width / 2, self.btn_height / 2, text=self.text,
                         fill=fg, font=('Segoe UI', 10, 'bold'))

    def _rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
               x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.create_polygon(pts, smooth=True, **kwargs)

    def _on_enter(self, _event):
        if not self.is_disabled:
            self.is_hovered = True
            self.draw_button()

    def _on_leave(self, _event):
        self.is_hovered = False
        self.draw_button()

    def _on_click(self, _event):
        if self.command and not self.is_disabled:
            self.command()

    def configure(self, cnf=None, **kwargs):
        state = kwargs.pop('state', None)
        if state is not None:
            self.is_disabled = (state == 'disabled')
            self.is_hovered = False
            self.draw_button()
        if cnf or kwargs or state is None:
            return super().configure(cnf, **kwargs)

    config = configure


class ScrollableFrame(tk.Frame):
    """Vertically scrollable frame using a styled ttk scrollbar"""
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.canvas = tk.Canvas(self, bg=MaterialColors.SURFACE, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview,
                                       style='Material.Vertical.TScrollbar')
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.scrollable_frame = tk.Frame(self.canvas, bg=MaterialColors.SURFACE)
        self.scrollable_frame.bind(
            "<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)   # Linux
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        down = event.num == 5 or getattr(event, 'delta', 0) < 0
        self.canvas.yview_scroll(3 if down else -3, "units")


class GoogleTakeoutGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Google Takeout Metadata Fixer")
        self.root.geometry("1200x900")
        self.root.minsize(900, 700)
        self.root.configure(bg=MaterialColors.SURFACE)

        self.input_dir = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.processing = False
        self.stats = core.ProcessingStats()
        self.cancel_event = threading.Event()
        self.ui_queue = queue.Queue()
        self._completed = 0          # written by the worker, read by the UI timer
        self._total = 0
        self._phase = "Ready to process"

        self.tools, self.exiftool_status = core.Tools.detect()

        self.setup_styles()
        self.create_ui()

        if self.tools.exiftool:
            self.log_message(f"✅ {self.exiftool_status}", 'success')
        else:
            self.log_message(f"⚠️  {self.exiftool_status}", 'warning')
            self.log_message("   Without ExifTool: JPEG/PNG use built-in writers; "
                             "videos, HEIC, GIF, WebP and TIFF cannot be processed", 'warning')

        self.root.after(100, self._tick)

    # ------------------------------------------------------------------ styles
    def setup_styles(self):
        c = MaterialColors
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Title.TLabel', background=c.SURFACE, foreground=c.ON_SURFACE,
                        font=('Segoe UI', 24, 'bold'))
        style.configure('Subtitle.TLabel', background=c.SURFACE, foreground=c.ON_SURFACE_VARIANT,
                        font=('Segoe UI', 11))
        style.configure('Body.TLabel', background=c.SURFACE_CONTAINER, foreground=c.ON_SURFACE,
                        font=('Segoe UI', 10))
        style.configure('Caption.TLabel', background=c.SURFACE_CONTAINER,
                        foreground=c.ON_SURFACE_VARIANT, font=('Segoe UI', 9))
        style.configure('Modern.TCheckbutton', background=c.SURFACE_CONTAINER, foreground=c.ON_SURFACE,
                        font=('Segoe UI', 10), borderwidth=0)
        style.map('Modern.TCheckbutton', background=[('active', c.SURFACE_CONTAINER)],
                  foreground=[('active', c.PRIMARY)])
        style.configure('Modern.Horizontal.TProgressbar', background=c.PRIMARY,
                        troughcolor=c.SURFACE_VARIANT, borderwidth=0, thickness=8)
        style.layout('Material.Vertical.TScrollbar',
                     [('Vertical.Scrollbar.trough', {'sticky': 'ns', 'children': [
                         ('Vertical.Scrollbar.thumb', {'expand': '1', 'sticky': 'nswe'})]})])
        style.configure('Material.Vertical.TScrollbar', background=c.SCROLLBAR_THUMB,
                        troughcolor=c.SCROLLBAR_BG, bordercolor=c.SCROLLBAR_BG,
                        lightcolor=c.SCROLLBAR_THUMB, darkcolor=c.SCROLLBAR_THUMB, width=12)
        style.map('Material.Vertical.TScrollbar',
                  background=[('active', c.SCROLLBAR_THUMB_HOVER), ('pressed', c.SCROLLBAR_THUMB_HOVER)])

    # ---------------------------------------------------------------------- UI
    def create_ui(self):
        self.scrollable_container = ScrollableFrame(self.root)
        self.scrollable_container.pack(fill=tk.BOTH, expand=True)
        main = tk.Frame(self.scrollable_container.scrollable_frame, bg=MaterialColors.SURFACE)
        main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        self.create_header(main)
        self.create_io_section(main)
        self.create_options_section(main)
        self.create_progress_section(main)
        self.create_stats_section(main)
        self.create_log_section(main)
        self.create_action_buttons(main)

    def create_header(self, parent):
        c = MaterialColors
        header = tk.Frame(parent, bg=c.SURFACE, height=100)
        header.pack(fill=tk.X, pady=(0, 20))
        header.pack_propagate(False)
        box = tk.Frame(header, bg=c.SURFACE)
        box.pack(side=tk.LEFT, fill=tk.Y)
        tk.Label(box, text="📸", font=('Segoe UI Emoji', 48), bg=c.SURFACE,
                 fg=c.PRIMARY).pack(side=tk.LEFT, padx=(0, 15))
        text = tk.Frame(box, bg=c.SURFACE)
        text.pack(side=tk.LEFT, fill=tk.Y)
        ttk.Label(text, text="Google Takeout", style='Title.TLabel').pack(anchor=tk.W)
        ttk.Label(text, text="Restore your photo memories with Material Design",
                  style='Subtitle.TLabel').pack(anchor=tk.W)

    def _path_row(self, parent, label, var, browse_cmd, pady):
        c = MaterialColors
        row = tk.Frame(parent, bg=c.SURFACE_CONTAINER)
        row.pack(fill=tk.X, pady=pady)
        ttk.Label(row, text=label, style='Body.TLabel').pack(anchor=tk.W, pady=(0, 5))
        line = tk.Frame(row, bg=c.SURFACE_CONTAINER)
        line.pack(fill=tk.X)
        entry = tk.Entry(line, textvariable=var, font=('Segoe UI', 10), bg=c.SURFACE_VARIANT,
                         fg=c.ON_SURFACE, insertbackground=c.PRIMARY, relief=tk.FLAT, borderwidth=0)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=10, padx=(0, 10))
        if HAS_DND:
            try:
                entry.drop_target_register(DND_FILES)
                entry.dnd_bind('<<Drop>>', self._make_drop_handler(var, label))
            except Exception:
                pass  # root is a plain Tk (tkdnd failed to load)
        MaterialButton(line, text="Browse", command=browse_cmd, style="tonal", width=100).pack(side=tk.LEFT)

    def create_io_section(self, parent):
        card = ModernCard(parent)
        card.pack(fill=tk.X, pady=(0, 15))
        frame = tk.Frame(card, bg=MaterialColors.SURFACE_CONTAINER)
        frame.pack(fill=tk.BOTH, padx=20, pady=20)
        ttk.Label(frame, text="📁 Directories", style='Body.TLabel',
                  font=('Segoe UI', 12, 'bold')).pack(anchor=tk.W, pady=(0, 15))
        self._path_row(frame, "Input Folder (Takeout)", self.input_dir, self.browse_input, (0, 12))
        self._path_row(frame, "Output Folder (Optional)", self.output_dir, self.browse_output, (0, 8))
        ttk.Label(frame, style='Caption.TLabel',
                  text="💡 Leave output empty to modify files in-place (originals are backed up "
                       "under <input>/backups/ when backups are on)").pack(anchor=tk.W)

    def create_options_section(self, parent):
        c = MaterialColors
        card = ModernCard(parent)
        card.pack(fill=tk.X, pady=(0, 15))
        frame = tk.Frame(card, bg=c.SURFACE_CONTAINER)
        frame.pack(fill=tk.BOTH, padx=20, pady=20)
        ttk.Label(frame, text="⚙️  Processing Options", style='Body.TLabel',
                  font=('Segoe UI', 12, 'bold')).pack(anchor=tk.W, pady=(0, 15))
        grid = tk.Frame(frame, bg=c.SURFACE_CONTAINER)
        grid.pack(fill=tk.X)
        grid.columnconfigure(0, weight=1, uniform="col")
        grid.columnconfigure(1, weight=1, uniform="col")

        specs = [
            ('create_backup', "✓ Create backups (in-place only)", True),
            ('dry_run', "🔍 Dry run (preview)", False),
            ('organize_date', "📅 Organize by year (output folder)", False),
            ('skip_videos', "📹 Skip videos", False),
            ('verbose', "📝 Verbose logging", False),
            ('copy_no_metadata', "📋 Copy files without metadata (output folder)", False),
            ('copy_failed', "⚠️  Keep files that failed (output folder)", False),
            ('use_multithreading', "⚡ Multi-threading", True),
            ('set_file_times', "🕒 Set file modified time", True),
        ]
        for i, (attr, text, default) in enumerate(specs):
            var = tk.BooleanVar(value=default)
            setattr(self, attr, var)
            ttk.Checkbutton(grid, text=text, variable=var, style='Modern.TCheckbutton',
                            command=self.toggle_thread_count if attr == 'use_multithreading' else None
                            ).grid(row=i // 2, column=i % 2, sticky=tk.W, pady=5, padx=(0, 15))

        thread_frame = tk.Frame(frame, bg=c.SURFACE_CONTAINER)
        thread_frame.pack(fill=tk.X, pady=(15, 0))
        ttk.Label(thread_frame, text="Worker threads:", style='Body.TLabel').pack(side=tk.LEFT)
        self.thread_count = tk.IntVar(value=6)
        self.thread_spinbox = tk.Spinbox(
            thread_frame, from_=1, to=32, textvariable=self.thread_count, width=5,
            font=('Segoe UI', 10), bg=c.SURFACE_VARIANT, fg=c.ON_SURFACE,
            buttonbackground=c.SURFACE_CONTAINER_HIGH, relief=tk.FLAT)
        self.thread_spinbox.pack(side=tk.LEFT, padx=(10, 15))
        ttk.Label(thread_frame, text="(Recommended: 6-8)", style='Caption.TLabel').pack(side=tk.LEFT)

    def create_progress_section(self, parent):
        card = ModernCard(parent)
        card.pack(fill=tk.X, pady=(0, 15))
        frame = tk.Frame(card, bg=MaterialColors.SURFACE_CONTAINER)
        frame.pack(fill=tk.BOTH, padx=20, pady=20)
        self.progress_label = ttk.Label(frame, text="Ready to process", style='Body.TLabel',
                                        font=('Segoe UI', 11))
        self.progress_label.pack(anchor=tk.W, pady=(0, 8))
        self.progress = ttk.Progressbar(frame, mode='determinate', style='Modern.Horizontal.TProgressbar')
        self.progress.pack(fill=tk.X)

    def create_stats_section(self, parent):
        c = MaterialColors
        container = tk.Frame(parent, bg=c.SURFACE)
        container.pack(fill=tk.X, pady=(0, 15))
        self.stat_labels = {}
        tiles = [('Total Files', c.INFO), ('Processed', c.PRIMARY), ('Succeeded', c.SUCCESS),
                 ('Failed', c.ERROR), ('No Metadata', c.WARNING), ('Copied w/o Meta', c.SECONDARY)]
        for i, (name, color) in enumerate(tiles):
            card = tk.Frame(container, bg=c.SURFACE_CONTAINER_HIGH,
                            highlightbackground=c.OUTLINE_VARIANT, highlightthickness=1)
            card.grid(row=i // 3, column=i % 3, sticky="nsew", padx=5, pady=5)
            inner = tk.Frame(card, bg=c.SURFACE_CONTAINER_HIGH)
            inner.pack(fill=tk.BOTH, padx=15, pady=15)
            tk.Label(inner, text=name, font=('Segoe UI', 9), fg=c.ON_SURFACE_VARIANT,
                     bg=c.SURFACE_CONTAINER_HIGH).pack(anchor=tk.W)
            value = tk.Label(inner, text='0', font=('Segoe UI', 24, 'bold'), fg=color,
                             bg=c.SURFACE_CONTAINER_HIGH)
            value.pack(anchor=tk.W)
            self.stat_labels[name] = value
        for i in range(3):
            container.columnconfigure(i, weight=1)

    def create_log_section(self, parent):
        c = MaterialColors
        card = ModernCard(parent)
        card.pack(fill=tk.X, pady=(0, 15))
        frame = tk.Frame(card, bg=c.SURFACE_CONTAINER)
        frame.pack(fill=tk.BOTH, padx=20, pady=20)
        ttk.Label(frame, text="📋 Processing Log", style='Body.TLabel',
                  font=('Segoe UI', 12, 'bold')).pack(anchor=tk.W, pady=(0, 10))
        self.log_text = scrolledtext.ScrolledText(
            frame, height=12, wrap=tk.WORD, font=('Cascadia Code', 9), bg=c.SURFACE, fg=c.ON_SURFACE,
            insertbackground=c.PRIMARY, relief=tk.FLAT, borderwidth=0,
            selectbackground=c.PRIMARY_CONTAINER, selectforeground=c.ON_PRIMARY_CONTAINER)
        self.log_text.pack(fill=tk.BOTH)
        # Scroll the log itself, and stop the event reaching the page-level handler.
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.log_text.bind(seq, self._on_log_wheel)
        for tag, color in (('info', c.INFO), ('success', c.SUCCESS), ('warning', c.WARNING),
                           ('error', c.ERROR), ('debug', c.SECONDARY)):
            self.log_text.tag_config(tag, foreground=color)

    def _on_log_wheel(self, event):
        down = event.num == 5 or getattr(event, 'delta', 0) < 0
        self.log_text.yview_scroll(3 if down else -3, "units")
        return "break"

    def create_action_buttons(self, parent):
        c = MaterialColors
        bar = tk.Frame(parent, bg=c.SURFACE)
        bar.pack(fill=tk.X, pady=(10, 0))
        left = tk.Frame(bar, bg=c.SURFACE)
        left.pack(side=tk.LEFT)
        self.start_btn = MaterialButton(left, text="▶️  Start Processing", command=self.start_processing,
                                        style="filled", width=180, height=45)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.stop_btn = MaterialButton(left, text="⏹️  Stop", command=self.stop_processing,
                                       style="tonal", width=120, height=45)
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.stop_btn.configure(state='disabled')
        right = tk.Frame(bar, bg=c.SURFACE)
        right.pack(side=tk.RIGHT)
        MaterialButton(right, text="💾 Save Log", command=self.save_log, style="outlined",
                       width=120, height=45).pack(side=tk.LEFT, padx=(0, 10))
        MaterialButton(right, text="🗑️  Clear", command=self.clear_log, style="outlined",
                       width=120, height=45).pack(side=tk.LEFT)

    # ------------------------------------------------------------ small actions
    def toggle_thread_count(self):
        self.thread_spinbox.config(state='normal' if self.use_multithreading.get() else 'disabled')

    def browse_input(self):
        directory = filedialog.askdirectory(title="Select Google Takeout Folder")
        if directory:
            self.input_dir.set(directory)
            self.log_message(f"📁 Input directory: {directory}", 'info')

    def browse_output(self):
        directory = filedialog.askdirectory(title="Select Output Folder")
        if directory:
            self.output_dir.set(directory)
            self.log_message(f"📁 Output directory: {directory}", 'info')

    def _make_drop_handler(self, var, label):
        def handler(event):
            paths = self.root.tk.splitlist(event.data)   # handles {paths with spaces}
            if paths and os.path.isdir(paths[0]):
                var.set(paths[0])
                self.log_message(f"📁 {label}: {paths[0]}", 'info')
        return handler

    def clear_log(self):
        self.log_text.delete(1.0, tk.END)

    def save_log(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt", filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=f"takeout_log_{datetime.now():%Y%m%d_%H%M%S}.txt")
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.log_text.get(1.0, tk.END))
                self.log_message(f"💾 Log saved to: {filename}", 'success')
            except Exception as e:
                self.log_message(f"❌ Failed to save log: {e}", 'error')

    # --------------------------------------------- thread-safe UI plumbing
    def log_message(self, message: str, level: str = 'info'):
        """Safe from any thread."""
        self.ui_queue.put(('log', message, level))

    def _tick(self):
        """Main-thread timer: drains the queue and refreshes progress/stats."""
        try:
            lines, done = [], None
            for _ in range(500):
                try:
                    item = self.ui_queue.get_nowait()
                except queue.Empty:
                    break
                if item[0] == 'log':
                    lines.append(item)
                elif item[0] == 'done':
                    done = item[1]
            if lines:
                self._append_log(lines)
            self._refresh_progress()
            if done is not None:
                self._finish(done)
        finally:
            self.root.after(100, self._tick)

    def _append_log(self, lines):
        at_bottom = self.log_text.yview()[1] >= 0.999
        for _, message, level in lines:
            self.log_text.insert(tk.END, message + '\n', level)
        count = int(self.log_text.index('end-1c').split('.')[0])
        if count > MAX_LOG_LINES:
            self.log_text.delete('1.0', f'{count - MAX_LOG_LINES + 1}.0')
        if at_bottom:
            self.log_text.see(tk.END)

    def _refresh_progress(self):
        stats = self.stats.get_stats()
        for name, key in (('Total Files', 'total'), ('Processed', 'processed'), ('Succeeded', 'succeeded'),
                          ('Failed', 'failed'), ('No Metadata', 'no_metadata'),
                          ('Copied w/o Meta', 'copied_without_metadata')):
            self.stat_labels[name].config(text=f"{stats[key]:,}")
        if self.processing:
            if self._total:
                pct = self._completed / self._total * 100
                self.progress['value'] = pct
                self.progress_label.config(
                    text=f"Processing: {self._completed:,} / {self._total:,} files ({pct:.1f}%)")
            else:
                self.progress_label.config(text=self._phase)

    # --------------------------------------------------------------- processing
    def start_processing(self):
        if self.processing:
            return
        in_text, out_text = self.input_dir.get().strip(), self.output_dir.get().strip()
        input_path = Path(in_text) if in_text else None
        if input_path is None or not input_path.is_dir():
            messagebox.showerror("Error", "Input directory does not exist!")
            return
        output_path: Optional[Path] = Path(out_text) if out_text else None
        if output_path is not None and output_path.resolve() == input_path.resolve():
            messagebox.showerror("Error", "Output folder must be different from the input folder.\n"
                                          "Leave it empty to modify files in-place.")
            return

        opts = core.Options(
            dry_run=self.dry_run.get(), backup=self.create_backup.get(),
            organize_by_year=self.organize_date.get(), copy_no_metadata=self.copy_no_metadata.get(),
            copy_failed=self.copy_failed.get(), set_file_times=self.set_file_times.get())
        try:
            workers = max(1, min(32, int(self.thread_count.get())))
        except (tk.TclError, ValueError):
            workers = 6
        if not self.use_multithreading.get():
            workers = 1
        include_videos = not self.skip_videos.get()
        verbose = self.verbose.get()

        if output_path is not None and not opts.dry_run:
            try:
                output_path.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                messagebox.showerror("Error", f"Failed to create output directory: {e}")
                return

        self.processing = True
        self.cancel_event.clear()
        self._completed = self._total = 0
        self._phase = "Scanning for media files..."
        self.stats.reset()
        self.progress['value'] = 0
        self.start_btn.configure(state='disabled')
        self.stop_btn.configure(state='normal')
        threading.Thread(
            target=self.process_files_thread,
            args=(input_path, output_path, opts, workers, include_videos, verbose),
            daemon=True).start()

    def stop_processing(self):
        self.cancel_event.set()
        self.log_message("⏹️  Stopping processing...", 'warning')

    def _handle_result(self, task, result, verbose):
        """Runs in the worker thread: update stats and queue log lines only."""
        self.stats.record(result)
        self._completed += 1
        name = task.src.name
        if result.status == 'success':
            if verbose:
                suffix = f" ({result.message})" if result.message else ""
                self.log_message(f"✅ {name}{suffix}", 'success')
        elif result.status == 'no_metadata':
            if verbose:
                note = " - copied without metadata" if result.copied else ""
                self.log_message(f"⚠️  {name} - {result.message}{note}", 'warning')
        elif result.status == 'failed':
            note = " (unmodified copy kept)" if result.copied else ""
            self.log_message(f"❌ {name} - {result.message}{note}", 'error')

    def process_files_thread(self, input_path, output_path, opts, workers, include_videos, verbose):
        started = time.time()
        try:
            log = self.log_message
            log("=" * 60)
            log("🚀 Starting Google Takeout Metadata Restoration")
            log("=" * 60)
            log(f"📁 Input: {input_path}")
            log(f"📁 Output: {output_path}" if output_path else "📁 Output: In-place modification")
            if opts.dry_run:
                log("🔍 Dry run: no files will be changed", 'warning')
            log("")

            log("🔍 Scanning for media files...")
            exclude = [output_path] if output_path else []
            media = core.scan_media(input_path, include_videos=include_videos, exclude=exclude)
            for ext, n in sorted(Counter(p.suffix.lower() for p in media).items()):
                log(f"   Found {n:,} {ext} files")
            self.stats.set_total(len(media))
            if not media:
                log("⚠️  No media files found", 'warning')
                return

            backup_root = None
            if opts.backup and output_path is None and not opts.dry_run:
                backup_root = input_path / core.BACKUP_PARENT / f"backup_{datetime.now():%Y%m%d_%H%M%S}"
                log(f"💾 Backups will go to: {backup_root}")

            self._phase = "Matching metadata files..."
            log("⚙️  Matching metadata files...")
            tasks = core.plan_tasks(media, input_path, output_path, backup_root, opts,
                                    core.MetadataIndex(), cancel=self.cancel_event)
            if self.cancel_event.is_set():
                return

            self._total = len(tasks)
            log(f"⚙️  Processing {len(tasks):,} files" + (f" with {workers} threads" if workers > 1 else "") + "...")
            work_started = time.time()
            core.run_tasks(tasks, opts, self.tools, self.cancel_event, workers,
                           lambda task, result: self._handle_result(task, result, verbose))
            elapsed = max(time.time() - work_started, 1e-9)
            if not self.cancel_event.is_set():
                log("")
                log(f"⏱️  Completed in {elapsed:.1f} seconds ({len(tasks) / elapsed:.1f} files/second)")
        except Exception as e:
            self.log_message(f"❌ Critical error: {e}", 'error')
            self.log_message(traceback.format_exc(), 'error')
        finally:
            stats = self.stats.get_stats()
            cancelled = self.cancel_event.is_set()
            self.log_message("")
            self.log_message("=" * 60)
            self.log_message("⏹️  Stopped by user" if cancelled else "✨ Processing Complete!",
                             'warning' if cancelled else 'success')
            self.log_message("=" * 60)
            self.log_message(f"Total files: {stats['total']:,}")
            self.log_message(f"Successfully processed: {stats['succeeded']:,}", 'success')
            self.log_message(f"Failed: {stats['failed']:,}", 'error' if stats['failed'] else 'info')
            self.log_message(f"No metadata: {stats['no_metadata']:,}", 'warning' if stats['no_metadata'] else 'info')
            self.log_message(f"Copied without metadata: {stats['copied_without_metadata']:,}")
            if cancelled:
                self.log_message(f"Not processed (stopped): {stats['skipped']:,}", 'warning')
            if opts.dry_run:
                self.log_message("ℹ️  This was a dry run - no files were modified", 'warning')
            self.ui_queue.put(('done', {'stats': stats, 'cancelled': cancelled, 'dry_run': opts.dry_run,
                                        'elapsed': time.time() - started}))

    def _finish(self, info):
        """Main thread: reset controls and show the summary dialog."""
        stats = info['stats']
        self.processing = False
        self.start_btn.configure(state='normal')
        self.stop_btn.configure(state='disabled')
        if info['cancelled']:
            self.progress_label.config(text="Stopped")
        else:
            self.progress['value'] = 100
            self.progress_label.config(text="Processing complete!")

        message = (f"Successfully processed: {stats['succeeded']:,}\n"
                   f"Failed: {stats['failed']:,}\n"
                   f"No metadata: {stats['no_metadata']:,}\n"
                   f"Copied without metadata: {stats['copied_without_metadata']:,}")
        if info['cancelled']:
            messagebox.showwarning("Stopped", "Processing was stopped before finishing.\n\n" + message)
        elif stats['failed'] > 0:
            messagebox.showwarning("Processing Complete", message)
        else:
            messagebox.showinfo("Success!", message)


def main():
    root = None
    if HAS_DND:
        try:
            root = TkinterDnD.Tk()
        except Exception:
            root = None
    if root is None:
        root = tk.Tk()
        print("Note: drag & drop not available (tkinterdnd2 missing or failed to load)")
    GoogleTakeoutGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
