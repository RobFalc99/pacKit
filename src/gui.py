"""Native Tkinter GUI for PackIt."""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import threading

from config import Config
from archiver import Archiver


class PackItGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("PackIt - Organized Archive Tool")
        self.root.geometry("760x620")
        self.root.minsize(600, 480)
        self._build_ui()
        self._load_default_cfg()

    def _build_ui(self):
        pad = {"padx": 10, "pady": 4}

        # Source
        frm_src = ttk.Frame(self.root)
        frm_src.pack(fill=tk.X, **pad)
        ttk.Label(frm_src, text="Source:", width=12).pack(side=tk.LEFT)
        self.ent_src = ttk.Entry(frm_src)
        self.ent_src.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(frm_src, text="Browse...", command=self._browse_src).pack(side=tk.LEFT)

        # Destination
        frm_dst = ttk.Frame(self.root)
        frm_dst.pack(fill=tk.X, **pad)
        ttk.Label(frm_dst, text="Destination:", width=12).pack(side=tk.LEFT)
        self.ent_dst = ttk.Entry(frm_dst)
        self.ent_dst.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(frm_dst, text="Browse...", command=self._browse_dst).pack(side=tk.LEFT)

        # Prefix
        frm_pfx = ttk.Frame(self.root)
        frm_pfx.pack(fill=tk.X, **pad)
        ttk.Label(frm_pfx, text="Prefix:", width=12).pack(side=tk.LEFT)
        self.ent_pfx = ttk.Entry(frm_pfx, width=20)
        self.ent_pfx.pack(side=tk.LEFT, padx=5)
        self.ent_pfx.insert(0, "packit")

        # Row: granularity + hash
        frm_opt1 = ttk.Frame(self.root)
        frm_opt1.pack(fill=tk.X, **pad)
        ttk.Label(frm_opt1, text="Granularity:").pack(side=tk.LEFT)
        self.cmb_gran = ttk.Combobox(
            frm_opt1, values=["none", "day", "week", "month", "year"],
            width=10, state="readonly",
        )
        self.cmb_gran.set("week")
        self.cmb_gran.pack(side=tk.LEFT, padx=5)
        ttk.Label(frm_opt1, text="Hash:", padx=(20, 0)).pack(side=tk.LEFT)
        self.cmb_hash = ttk.Combobox(
            frm_opt1, values=["none", "crc32", "md5", "sha256"],
            width=10, state="readonly",
        )
        self.cmb_hash.set("crc32")
        self.cmb_hash.pack(side=tk.LEFT, padx=5)

        # Row: thresholds
        frm_opt2 = ttk.Frame(self.root)
        frm_opt2.pack(fill=tk.X, **pad)
        ttk.Label(frm_opt2, text="Min files:").pack(side=tk.LEFT)
        self.spn_files = ttk.Spinbox(frm_opt2, from_=0, to=9999, width=6)
        self.spn_files.set(10)
        self.spn_files.pack(side=tk.LEFT, padx=5)
        ttk.Label(frm_opt2, text="Min size (MB):", padx=(20, 0)).pack(side=tk.LEFT)
        self.spn_size = ttk.Spinbox(frm_opt2, from_=0, to=99999, width=8)
        self.spn_size.set(50)
        self.spn_size.pack(side=tk.LEFT, padx=5)

        # Inventory formats
        frm_inv = ttk.LabelFrame(self.root, text="Inventory Formats")
        frm_inv.pack(fill=tk.X, **pad)
        self.var_csv = tk.BooleanVar(value=True)
        self.var_json = tk.BooleanVar(value=True)
        self.var_txt = tk.BooleanVar(value=False)
        self.var_html = tk.BooleanVar(value=False)
        ttk.Checkbutton(frm_inv, text="CSV", variable=self.var_csv).pack(side=tk.LEFT, padx=5)
        ttk.Checkbutton(frm_inv, text="JSON", variable=self.var_json).pack(side=tk.LEFT, padx=5)
        ttk.Checkbutton(frm_inv, text="TXT", variable=self.var_txt).pack(side=tk.LEFT, padx=5)
        ttk.Checkbutton(frm_inv, text="HTML", variable=self.var_html).pack(side=tk.LEFT, padx=5)

        # Exclusions
        frm_ex = ttk.Frame(self.root)
        frm_ex.pack(fill=tk.X, **pad)
        ttk.Label(frm_ex, text="Excludes:").pack(side=tk.LEFT)
        self.ent_ex = ttk.Entry(frm_ex)
        self.ent_ex.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.ent_ex.insert(0, "*.tmp, *.bak, ~$*")

        # Checkboxes
        frm_chk = ttk.Frame(self.root)
        frm_chk.pack(fill=tk.X, **pad)
        self.var_meta = tk.BooleanVar(value=False)
        self.var_dry = tk.BooleanVar(value=False)
        ttk.Checkbutton(frm_chk, text="Create meta-package ZIP", variable=self.var_meta).pack(side=tk.LEFT, padx=5)
        ttk.Checkbutton(frm_chk, text="Dry run only", variable=self.var_dry).pack(side=tk.LEFT, padx=5)

        # Progress
        self.prg = ttk.Progressbar(self.root, mode="determinate")
        self.prg.pack(fill=tk.X, **pad)

        # Log
        frm_log = ttk.LabelFrame(self.root, text="Log")
        frm_log.pack(fill=tk.BOTH, expand=True, **pad)
        self.txt_log = scrolledtext.ScrolledText(frm_log, state="disabled", wrap=tk.WORD, height=14)
        self.txt_log.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Buttons
        frm_btn = ttk.Frame(self.root)
        frm_btn.pack(fill=tk.X, **pad)
        ttk.Button(frm_btn, text="Dry Run", command=lambda: self._run(dry=True)).pack(side=tk.LEFT, padx=5)
        ttk.Button(frm_btn, text="Run Archive", command=lambda: self._run(dry=False)).pack(side=tk.LEFT, padx=5)
        ttk.Button(frm_btn, text="Save Config", command=self._save_cfg).pack(side=tk.LEFT, padx=5)
        ttk.Button(frm_btn, text="Load Config", command=self._load_cfg_dialog).pack(side=tk.LEFT, padx=5)

    def _browse_src(self):
        d = filedialog.askdirectory()
        if d:
            self.ent_src.delete(0, tk.END)
            self.ent_src.insert(0, d)

    def _browse_dst(self):
        d = filedialog.askdirectory()
        if d:
            self.ent_dst.delete(0, tk.END)
            self.ent_dst.insert(0, d)

    def _log(self, msg: str):
        self.txt_log.configure(state="normal")
        self.txt_log.insert(tk.END, msg + "\n")
        self.txt_log.see(tk.END)
        self.txt_log.configure(state="disabled")

    def _progress(self, current: int, total: int):
        if total > 0:
            self.prg["value"] = (current / total) * 100
        else:
            self.prg["value"] = 0
        self.root.update_idletasks()

    def _get_formats(self) -> list:
        fmts = []
        if self.var_csv.get():
            fmts.append("csv")
        if self.var_json.get():
            fmts.append("json")
        if self.var_txt.get():
            fmts.append("txt")
        if self.var_html.get():
            fmts.append("html")
        return fmts

    def _make_archiver(self, dry: bool):
        src = self.ent_src.get().strip()
        dst = self.ent_dst.get().strip()
        if not src or not os.path.isdir(src):
            messagebox.showerror("Error", "Please select a valid source folder.")
            return None
        if not dst:
            messagebox.showerror("Error", "Please select a destination folder.")
            return None

        excludes = [x.strip() for x in self.ent_ex.get().split(",") if x.strip()]
        return Archiver(
            source=src,
            destination=dst,
            prefix=self.ent_pfx.get().strip() or "packit",
            granularity=self.cmb_gran.get(),
            threshold_files=int(self.spn_files.get() or 0),
            threshold_size_mb=int(self.spn_size.get() or 0),
            hash_algo=self.cmb_hash.get(),
            inventory_formats=self._get_formats(),
            meta_package=self.var_meta.get(),
            dry_run=dry,
            excludes=excludes,
            progress_callback=self._progress,
            log_callback=self._log,
        )

    def _run(self, dry: bool):
        archiver = self._make_archiver(dry)
        if archiver is None:
            return

        def thread_target():
            try:
                ok = archiver.run()
                self.root.after(0, lambda: self._done(ok, dry))
            except Exception as e:
                self.root.after(0, lambda err=e: self._log(f"ERROR: {err}"))

        self.prg["value"] = 0
        self.txt_log.configure(state="normal")
        self.txt_log.delete("1.0", tk.END)
        self.txt_log.configure(state="disabled")
        t = threading.Thread(target=thread_target, daemon=True)
        t.start()

    def _done(self, ok: bool, dry: bool):
        if ok:
            messagebox.showinfo(
                "PackIt",
                "Dry run completed successfully." if dry else "Archive completed successfully.",
            )
        else:
            messagebox.showerror("PackIt", "Completed with errors. Check the log.")
        self.prg["value"] = 100

    def _save_cfg(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if not path:
            return
        cfg = self._cfg_from_ui()
        cfg.save(path)
        messagebox.showinfo("PackIt", f"Config saved to {path}")

    def _load_cfg_dialog(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not path:
            return
        cfg = Config.load(path)
        self._ui_from_cfg(cfg)
        messagebox.showinfo("PackIt", f"Config loaded from {path}")

    def _cfg_from_ui(self) -> Config:
        cfg = Config()
        cfg.source = self.ent_src.get().strip()
        cfg.destination = self.ent_dst.get().strip()
        cfg.prefix = self.ent_pfx.get().strip() or "packit"
        cfg.granularity = self.cmb_gran.get()
        cfg.threshold_files = int(self.spn_files.get() or 0)
        cfg.threshold_size_mb = int(self.spn_size.get() or 0)
        cfg.hash_algo = self.cmb_hash.get()
        cfg.inventory_formats = self._get_formats()
        cfg.meta_package = self.var_meta.get()
        cfg.dry_run = self.var_dry.get()
        cfg.excludes = [x.strip() for x in self.ent_ex.get().split(",") if x.strip()]
        return cfg

    def _ui_from_cfg(self, cfg: Config):
        self.ent_src.delete(0, tk.END)
        self.ent_src.insert(0, cfg.source)
        self.ent_dst.delete(0, tk.END)
        self.ent_dst.insert(0, cfg.destination)
        self.ent_pfx.delete(0, tk.END)
        self.ent_pfx.insert(0, cfg.prefix)
        self.cmb_gran.set(cfg.granularity)
        self.cmb_hash.set(cfg.hash_algo)
        self.spn_files.delete(0, tk.END)
        self.spn_files.insert(0, str(cfg.threshold_files))
        self.spn_size.delete(0, tk.END)
        self.spn_size.insert(0, str(cfg.threshold_size_mb))
        self.ent_ex.delete(0, tk.END)
        self.ent_ex.insert(0, ", ".join(cfg.excludes))
        self.var_csv.set("csv" in cfg.inventory_formats)
        self.var_json.set("json" in cfg.inventory_formats)
        self.var_txt.set("txt" in cfg.inventory_formats)
        self.var_html.set("html" in cfg.inventory_formats)
        self.var_meta.set(cfg.meta_package)
        self.var_dry.set(cfg.dry_run)

    def _load_default_cfg(self):
        try:
            cfg = Config.load()
            if cfg.source or cfg.destination:
                self._ui_from_cfg(cfg)
        except Exception:
            pass


def gui_main():
    root = tk.Tk()
    app = PackItGUI(root)
    root.mainloop()
