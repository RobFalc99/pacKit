"""Core archiving logic for PackIt."""

import os
import sys
import csv
import json
import zipfile
import zlib
import hashlib
import fnmatch
import datetime
from collections import defaultdict
from typing import List, Callable, Optional


class Archiver:
    HASH_CHUNK = 8 * 1024 * 1024

    def __init__(
        self,
        source: str,
        destination: str,
        prefix: str = "packit",
        granularity: str = "week",
        threshold_files: int = 10,
        threshold_size_mb: int = 50,
        hash_algo: str = "crc32",
        inventory_formats: Optional[List[str]] = None,
        meta_package: bool = False,
        dry_run: bool = False,
        excludes: Optional[List[str]] = None,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        log_callback: Optional[Callable[[str], None]] = None,
    ):
        self.source = os.path.abspath(source)
        self.destination = os.path.abspath(destination)
        self.prefix = prefix
        self.granularity = granularity
        self.threshold_files = threshold_files
        self.threshold_size = threshold_size_mb * 1024 * 1024
        self.hash_algo = hash_algo.lower()
        self.inventory_formats = inventory_formats or ["csv", "json"]
        self.meta_package = meta_package
        self.dry_run = dry_run
        self.excludes = excludes or []
        self.progress_callback = progress_callback
        self.log_callback = log_callback

        self.files: List[dict] = []
        self.zip_groups: dict = {}
        self.total_original_size = 0
        self.total_zip_size = 0

    def _log(self, message: str) -> None:
        if self.log_callback:
            self.log_callback(message)
        else:
            print(message)

    def _progress(self, current: int, total: int) -> None:
        if self.progress_callback:
            self.progress_callback(current, total)

    def _is_excluded(self, rel_path: str) -> bool:
        rel_norm = rel_path.replace(os.sep, "/")
        basename = os.path.basename(rel_norm)
        for pattern in self.excludes:
            if fnmatch.fnmatch(rel_norm, pattern) or fnmatch.fnmatch(basename, pattern):
                return True
        return False

    def _compute_hash(self, path: str) -> str:
        if self.hash_algo == "none":
            return ""
        if self.hash_algo == "crc32":
            c = 0
            with open(path, "rb") as f:
                while True:
                    chunk = f.read(self.HASH_CHUNK)
                    if not chunk:
                        break
                    c = zlib.crc32(chunk, c)
            return f"{c & 0xffffffff:08X}"
        if self.hash_algo == "md5":
            h = hashlib.md5()
            with open(path, "rb") as f:
                while True:
                    chunk = f.read(self.HASH_CHUNK)
                    if not chunk:
                        break
                    h.update(chunk)
            return h.hexdigest()
        if self.hash_algo == "sha256":
            h = hashlib.sha256()
            with open(path, "rb") as f:
                while True:
                    chunk = f.read(self.HASH_CHUNK)
                    if not chunk:
                        break
                    h.update(chunk)
            return h.hexdigest()
        return ""

    def _group_key(self, mtime: datetime.datetime) -> str:
        if self.granularity == "none":
            return "all"
        if self.granularity == "day":
            return mtime.strftime("%Y-%m-%d")
        if self.granularity == "week":
            year, week, _ = mtime.isocalendar()
            return f"{year}-W{week:02d}"
        if self.granularity == "month":
            return mtime.strftime("%Y-%m")
        if self.granularity == "year":
            return mtime.strftime("%Y")
        return "all"

    def _misc_key(self, base_key: str, mtime: datetime.datetime) -> str:
        if self.granularity == "none":
            return "Misc"
        if self.granularity == "day":
            year, week, _ = mtime.isocalendar()
            return f"{year}-W{week:02d}_Misc"
        if self.granularity == "week":
            return mtime.strftime("%Y-%m_Misc")
        if self.granularity == "month":
            return mtime.strftime("%Y_Misc")
        if self.granularity == "year":
            return "Misc"
        return "Misc"

    def scan(self) -> None:
        self._log("Scanning source folder...")
        count = 0
        for root, _dirs, filenames in os.walk(self.source):
            for f in filenames:
                fp = os.path.join(root, f)
                rel = os.path.relpath(fp, self.source)
                if self._is_excluded(rel):
                    continue
                try:
                    st = os.stat(fp)
                    size = st.st_size
                    mtime = datetime.datetime.fromtimestamp(st.st_mtime)
                    ctime = datetime.datetime.fromtimestamp(st.st_ctime)
                    base_key = self._group_key(mtime)
                    h = self._compute_hash(fp)
                    arcname = rel.replace(os.sep, "/")
                    self.files.append({
                        "path": fp,
                        "rel": rel,
                        "arcname": arcname,
                        "name": f,
                        "ext": os.path.splitext(f)[1].lower(),
                        "size": size,
                        "mtime": mtime.isoformat(),
                        "ctime": ctime.isoformat(),
                        "base_key": base_key,
                        "hash": h,
                    })
                    count += 1
                except Exception as e:
                    self._log(f"  SKIP {rel}: {e}")
        self._log(f"Found {count} files.")
        self.total_original_size = sum(f["size"] for f in self.files)

    def assign_groups(self) -> None:
        by_key = defaultdict(list)
        for f in self.files:
            by_key[f["base_key"]].append(f)

        dense_keys = set()
        for key, items in by_key.items():
            total_size = sum(f["size"] for f in items)
            if len(items) >= self.threshold_files or total_size >= self.threshold_size:
                dense_keys.add(key)

        groups = defaultdict(list)
        for f in self.files:
            if f["base_key"] in dense_keys:
                zip_name = f"{self.prefix}_{f['base_key']}.zip"
            else:
                mtime = datetime.datetime.fromisoformat(f["mtime"])
                misc = self._misc_key(f["base_key"], mtime)
                zip_name = f"{self.prefix}_{misc}.zip"
            f["zip_name"] = zip_name
            groups[zip_name].append(f)

        self.zip_groups = dict(groups)
        dense_count = sum(1 for z in groups if "_Misc.zip" not in z)
        misc_count = sum(1 for z in groups if "_Misc.zip" in z)
        self._log(f"Grouped into {len(groups)} ZIPs ({dense_count} main, {misc_count} misc).")

    def create_inventories(self) -> None:
        if not self.inventory_formats:
            return

        os.makedirs(self.destination, exist_ok=True)

        if "csv" in self.inventory_formats:
            csv_path = os.path.join(self.destination, f"{self.prefix}_Inventory.csv")
            if not self.dry_run:
                with open(csv_path, "w", newline="", encoding="utf-8-sig") as cf:
                    fieldnames = [
                        "filename", "extension", "size_bytes", "hash",
                        "modified", "created", "relative_path",
                        "group_key", "zip_name",
                    ]
                    writer = csv.DictWriter(cf, fieldnames=fieldnames)
                    writer.writeheader()
                    for f in self.files:
                        writer.writerow({
                            "filename": f["name"],
                            "extension": f["ext"],
                            "size_bytes": f["size"],
                            "hash": f["hash"],
                            "modified": f["mtime"],
                            "created": f["ctime"],
                            "relative_path": f["rel"],
                            "group_key": f["base_key"],
                            "zip_name": f["zip_name"],
                        })
            self._log(f"Inventory CSV: {csv_path}")

        if "json" in self.inventory_formats:
            json_path = os.path.join(self.destination, f"{self.prefix}_Inventory.json")
            by_zip = defaultdict(list)
            for f in self.files:
                by_zip[f["zip_name"]].append(f)

            data = {
                "meta": {
                    "source": self.source,
                    "destination": self.destination,
                    "granularity": self.granularity,
                    "hash_algo": self.hash_algo,
                    "total_files": len(self.files),
                    "total_size_bytes": self.total_original_size,
                    "generated_at": datetime.datetime.now().isoformat(),
                },
                "zips": {},
            }
            for zname, items in by_zip.items():
                data["zips"][zname] = {
                    "file_count": len(items),
                    "size_bytes": sum(f["size"] for f in items),
                    "files": [{
                        "filename": f["name"],
                        "extension": f["ext"],
                        "size_bytes": f["size"],
                        "hash": f["hash"],
                        "modified": f["mtime"],
                        "created": f["ctime"],
                        "relative_path": f["rel"],
                        "group_key": f["base_key"],
                    } for f in items],
                }
            if not self.dry_run:
                with open(json_path, "w", encoding="utf-8") as jf:
                    json.dump(data, jf, ensure_ascii=False, indent=2)
            self._log(f"Inventory JSON: {json_path}")

        if "txt" in self.inventory_formats:
            txt_path = os.path.join(self.destination, f"{self.prefix}_Inventory.txt")
            if not self.dry_run:
                with open(txt_path, "w", encoding="utf-8") as tf:
                    tf.write("PACKIT INVENTORY REPORT\n")
                    tf.write("=" * 60 + "\n")
                    tf.write(f"Generated: {datetime.datetime.now().isoformat()}\n")
                    tf.write(f"Source: {self.source}\n")
                    tf.write(f"Files: {len(self.files)}\n")
                    tf.write(f"Size: {self.total_original_size / (1024*1024):.2f} MB\n\n")
                    for zname in sorted(self.zip_groups.keys()):
                        items = self.zip_groups[zname]
                        tf.write(f"\n--- {zname} ({len(items)} files) ---\n")
                        for f in items:
                            tf.write(f"  {f['arcname']} | {f['size']} bytes | {f['mtime'][:10]} | hash={f['hash']}\n")
            self._log(f"Inventory TXT: {txt_path}")

        if "html" in self.inventory_formats:
            html_path = os.path.join(self.destination, f"{self.prefix}_Inventory.html")
            if not self.dry_run:
                with open(html_path, "w", encoding="utf-8") as hf:
                    hf.write("<!DOCTYPE html><html><head><meta charset='utf-8'><title>PackIt Inventory</title>")
                    hf.write("<style>body{font-family:sans-serif;margin:20px;}table{border-collapse:collapse;width:100%;}")
                    hf.write("th,td{border:1px solid #ccc;padding:6px;text-align:left;}th{background:#f0f0f0;}")
                    hf.write("tr:nth-child(even){background:#fafafa;}.zip-header{background:#e0e0e0;font-weight:bold;}")
                    hf.write("input{width:100%;padding:6px;margin-bottom:12px;box-sizing:border-box;}")
                    hf.write("</style></head><body>")
                    hf.write(f"<h1>PackIt Inventory</h1><p>Source: {self.source}</p>")
                    hf.write(f"<p>Files: {len(self.files)} | Size: {self.total_original_size / (1024*1024):.2f} MB</p>")
                    hf.write("<input type='text' id='search' placeholder='Search...' onkeyup='filter()'>")
                    hf.write("<table id='inv'><thead><tr><th>ZIP</th><th>File</th><th>Size</th><th>Modified</th><th>Hash</th></tr></thead><tbody>")
                    for zname in sorted(self.zip_groups.keys()):
                        items = self.zip_groups[zname]
                        for f in items:
                            hf.write(f"<tr><td>{zname}</td><td>{f['arcname']}</td><td>{f['size']}</td>")
                            hf.write(f"<td>{f['mtime'][:10]}</td><td>{f['hash']}</td></tr>")
                    hf.write("</tbody></table>")
                    hf.write("<script>function filter(){")
                    hf.write("var q=document.getElementById('search').value.toLowerCase();")
                    hf.write("var rows=document.querySelectorAll('#inv tbody tr');")
                    hf.write("for(var i=0;i<rows.length;i++){")
                    hf.write("var txt=rows[i].innerText.toLowerCase();")
                    hf.write("rows[i].style.display=txt.indexOf(q)>-1?'':'none';}}")
                    hf.write("</script></body></html>")
            self._log(f"Inventory HTML: {html_path}")

    def create_zips(self) -> None:
        if not self.zip_groups:
            return

        os.makedirs(self.destination, exist_ok=True)
        zip_names = sorted(self.zip_groups.keys())
        total = len(zip_names)

        for idx, zname in enumerate(zip_names, 1):
            items = self.zip_groups[zname]
            total_mb = sum(f["size"] for f in items) / (1024 * 1024)
            self._log(f"[{idx}/{total}] Creating {zname} ({len(items)} files, {total_mb:.1f} MB)")

            if self.dry_run:
                self._progress(idx, total)
                continue

            zpath = os.path.join(self.destination, zname)
            with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
                for f in items:
                    zf.write(f["path"], f["arcname"])
            zsize = os.path.getsize(zpath)
            self.total_zip_size += zsize
            self._log(f"  -> Done: {zsize / (1024*1024):.1f} MB")
            self._progress(idx, total)

    def verify_zips(self) -> bool:
        if self.dry_run:
            self._log("Dry run: skipping verification.")
            return True

        self._log("Verifying archives...")
        all_ok = True
        for zname, items in sorted(self.zip_groups.items()):
            zpath = os.path.join(self.destination, zname)
            with zipfile.ZipFile(zpath, "r") as zf:
                namelist = set(zf.namelist())
                if len(namelist) != len(items):
                    self._log(f"ERROR {zname}: file count mismatch ({len(namelist)} vs {len(items)})")
                    all_ok = False
                    continue
                zip_ok = True
                for f in items:
                    if f["arcname"] not in namelist:
                        self._log(f"ERROR {zname}: missing {f['arcname']}")
                        zip_ok = False
                        all_ok = False
                        continue
                    if self.hash_algo == "crc32":
                        info = zf.getinfo(f["arcname"])
                        z_crc = f"{info.CRC:08X}"
                        if z_crc != f["hash"]:
                            self._log(f"ERROR CRC {zname}/{f['arcname']}: expected {f['hash']}, got {z_crc}")
                            zip_ok = False
                            all_ok = False
                if zip_ok:
                    self._log(f"OK {zname}: {len(items)} files verified")
        return all_ok

    def create_meta_package(self) -> None:
        if not self.meta_package or self.dry_run:
            return

        meta_name = f"{self.prefix}_All.zip"
        meta_path = os.path.join(self.destination, meta_name)
        self._log(f"Creating meta-package: {meta_name}")

        with zipfile.ZipFile(meta_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for zname in sorted(self.zip_groups.keys()):
                zpath = os.path.join(self.destination, zname)
                if os.path.exists(zpath):
                    zf.write(zpath, zname)
            for fmt in self.inventory_formats:
                inv_name = f"{self.prefix}_Inventory.{fmt}"
                inv_path = os.path.join(self.destination, inv_name)
                if os.path.exists(inv_path):
                    zf.write(inv_path, inv_name)
            report_name = f"{self.prefix}_Verification_Report.txt"
            report_path = os.path.join(self.destination, report_name)
            if os.path.exists(report_path):
                zf.write(report_path, report_name)

        msize = os.path.getsize(meta_path)
        self._log(f"Meta-package done: {msize / (1024*1024):.1f} MB")

    def create_report(self, verified_ok: bool) -> None:
        report_name = f"{self.prefix}_Verification_Report.txt"
        report_path = os.path.join(self.destination, report_name)
        if not self.dry_run:
            with open(report_path, "w", encoding="utf-8") as rf:
                rf.write("PACKIT VERIFICATION REPORT\n")
                rf.write("=" * 50 + "\n")
                rf.write(f"Generated: {datetime.datetime.now().isoformat()}\n")
                rf.write(f"Source: {self.source}\n")
                rf.write(f"Destination: {self.destination}\n")
                rf.write(f"Granularity: {self.granularity}\n")
                rf.write(f"Hash: {self.hash_algo}\n")
                rf.write(f"Files: {len(self.files)}\n")
                rf.write(f"Original size: {self.total_original_size / (1024*1024):.1f} MB\n")
                rf.write(f"ZIP size: {self.total_zip_size / (1024*1024):.1f} MB\n")
                rf.write(f"Ratio: {self.total_zip_size / self.total_original_size * 100:.1f}%\n")
                rf.write(f"Verification: {'OK' if verified_ok else 'ERRORS'}\n")
                rf.write(f"Dry run: {'Yes' if self.dry_run else 'No'}\n")
                rf.write(f"Meta-package: {'Yes' if self.meta_package else 'No'}\n\n")
                rf.write("ZIP List:\n")
                for zname in sorted(self.zip_groups.keys()):
                    items = self.zip_groups[zname]
                    zsize = 0
                    zpath = os.path.join(self.destination, zname)
                    if os.path.exists(zpath):
                        zsize = os.path.getsize(zpath)
                    rf.write(f"  {zname}: {len(items)} files, {zsize / (1024*1024):.1f} MB\n")
        self._log(f"Report: {report_path}")

    def run(self) -> bool:
        if not os.path.isdir(self.source):
            raise ValueError(f"Source is not a directory: {self.source}")
        if not os.path.exists(self.destination):
            if not self.dry_run:
                os.makedirs(self.destination, exist_ok=True)

        self._log("PackIt starting")
        self._log(f"Source: {self.source}")
        self._log(f"Destination: {self.destination}")
        self._log(f"Granularity: {self.granularity}")
        self._log(f"Hash: {self.hash_algo}")
        self._log(f"Dry run: {self.dry_run}")

        self.scan()
        self.assign_groups()
        self.create_inventories()
        self.create_zips()
        verified = self.verify_zips()
        self.create_report(verified)
        if self.meta_package:
            self.create_meta_package()

        self._log("Done.")
        return verified
