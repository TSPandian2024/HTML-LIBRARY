"""MyCreatorHub Companion prototype.

Keeps the HTML Snippet Library and YouTube Diary as separate apps while
providing one search window over their exported JSON catalogs.
Requires Python 3.10+ and tkinter (included with most Windows Python installs).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk


APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = Path.home() / ".mycreatorhub_companion.json"
STOP_WORDS = {"a", "an", "and", "for", "find", "from", "in", "me", "my", "of", "on", "open", "play", "show", "the", "to", "video", "with"}


def read_records(path: str) -> list[dict]:
    """Read either app's JSON export and return dictionary records."""
    if not path:
        return []
    raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if isinstance(raw, list):
        records = raw
    elif isinstance(raw, dict):
        records = raw.get("items") or raw.get("snippets") or raw.get("records") or raw.get("entries") or []
    else:
        records = []
    return [row for row in records if isinstance(row, dict)]


class Companion:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MyCreatorHub — Companion")
        self.root.geometry("1240x800")
        self.root.minsize(980, 660)
        self.settings = self._read_settings()
        self.records: list[dict] = []
        self.results: list[tuple[int, list[str], dict]] = []
        self.selected: dict | None = None
        self._configure_theme()
        self._build_ui()
        self.reload_catalogs(show_errors=False)

    def _configure_theme(self) -> None:
        self.colors = {"bg": "#101820", "panel": "#17232d", "field": "#0c141b", "ink": "#f2f5f7", "muted": "#bdc9d2", "accent": "#69d6d0", "accent_dark": "#163d43", "line": "#40515e", "select": "#24565d"}
        self.root.configure(bg=self.colors["bg"])
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        c = self.colors
        style.configure(".", background=c["bg"], foreground=c["ink"], font=("Segoe UI", 11))
        style.configure("TFrame", background=c["bg"])
        style.configure("TLabelframe", background=c["panel"], foreground=c["accent"], bordercolor=c["line"], relief="flat")
        style.configure("TLabelframe.Label", background=c["panel"], foreground=c["accent"], font=("Segoe UI", 11, "bold"))
        style.configure("TLabel", background=c["bg"], foreground=c["ink"], font=("Segoe UI", 11))
        style.configure("TButton", background=c["panel"], foreground=c["ink"], bordercolor=c["line"], padding=(10, 7), font=("Segoe UI", 10, "bold"))
        style.map("TButton", background=[("active", c["select"])], foreground=[("active", "#ffffff")])
        style.configure("TEntry", fieldbackground=c["field"], foreground=c["ink"], insertcolor=c["ink"], bordercolor=c["line"], padding=7)
        style.configure("Treeview", background=c["field"], fieldbackground=c["field"], foreground=c["ink"], rowheight=32, bordercolor=c["line"], font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=c["panel"], foreground=c["accent"], font=("Segoe UI", 10, "bold"), padding=(6, 8))
        style.map("Treeview", background=[("selected", c["select"])], foreground=[("selected", "#ffffff")])
        style.configure("TPanedwindow", background=c["bg"])

    @staticmethod
    def _read_settings() -> dict:
        base = {"snippet_json": "", "diary_json": "", "snippet_app": "", "diary_app": "", "root_folder": ""}
        try:
            saved = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                base.update(saved)
        except (OSError, ValueError):
            pass
        return base

    def _save_settings(self) -> None:
        self.settings.update({
            "snippet_json": self.snippet_json.get().strip(),
            "diary_json": self.diary_json.get().strip(),
            "snippet_app": self.snippet_app.get().strip(),
            "diary_app": self.diary_app.get().strip(),
            "root_folder": self.root_folder.get().strip(),
        })
        try:
            CONFIG_PATH.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")
        except OSError as exc:
            self._status(f"Settings could not be saved: {exc}")

    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 5}
        self.snippet_json = tk.StringVar(value=self.settings["snippet_json"])
        self.diary_json = tk.StringVar(value=self.settings["diary_json"])
        self.snippet_app = tk.StringVar(value=self.settings["snippet_app"] or str(APP_DIR / "HTML LIBRARY 2.html"))
        self.diary_app = tk.StringVar(value=self.settings["diary_app"] or str(APP_DIR / "youtube_diary.html"))
        self.root_folder = tk.StringVar(value=self.settings["root_folder"])
        self.query = tk.StringVar()

        box = ttk.LabelFrame(self.root, text="Connect the two apps")
        box.pack(fill="x", **pad)
        self._path_row(box, 0, "Snippet Library JSON export", self.snippet_json, self._browse_snippet_json, "JSON")
        self._path_row(box, 1, "YouTube Diary index JSON", self.diary_json, self._browse_diary_json, "JSON")
        self._path_row(box, 2, "HTML Snippet Library app", self.snippet_app, self._browse_snippet_app, "HTML")
        self._path_row(box, 3, "YouTube Diary app", self.diary_app, self._browse_diary_app, "HTML")
        self._path_row(box, 4, "Synced MyCreatorHub folder", self.root_folder, self._browse_root, "Folder")
        ttk.Button(box, text="Reload both catalogs", command=self.reload_catalogs).grid(row=5, column=2, padx=5, pady=6)
        box.columnconfigure(1, weight=1)

        search = ttk.LabelFrame(self.root, text="Search both apps by the clues you remember")
        search.pack(fill="x", **pad)
        entry = ttk.Entry(search, textvariable=self.query, font=("Segoe UI", 12))
        entry.pack(side="left", fill="x", expand=True, padx=8, pady=8)
        entry.bind("<Return>", lambda _e: self.search())
        ttk.Button(search, text="Find", command=self.search).pack(side="left", padx=4)
        ttk.Button(search, text="Clear", command=self.clear_search).pack(side="left", padx=(4, 8))
        self.status_var = tk.StringVar(value="Choose the two JSON catalogs, then reload.")
        ttk.Label(self.root, textvariable=self.status_var, foreground=self.colors["accent"]).pack(anchor="w", padx=14)

        panes = ttk.PanedWindow(self.root, orient="horizontal")
        panes.pack(fill="both", expand=True, **pad)
        left, right = ttk.Frame(panes), ttk.Frame(panes)
        panes.add(left, weight=3)
        panes.add(right, weight=2)
        columns = ("app", "score", "title", "type")
        self.tree = ttk.Treeview(left, columns=columns, show="headings", selectmode="browse")
        for col, label, width in (("app", "App", 130), ("score", "Match", 60), ("title", "Title", 360), ("type", "Type", 110)):
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor="w" if col in {"app", "title", "type"} else "center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._selected_row)

        detail = ttk.LabelFrame(right, text="Result details")
        detail.pack(fill="both", expand=True)
        self.details = scrolledtext.ScrolledText(detail, wrap="word", font=("Segoe UI", 10), state="disabled")
        self.details.configure(bg=self.colors["field"], fg=self.colors["ink"], insertbackground=self.colors["ink"], selectbackground=self.colors["select"], relief="flat", padx=12, pady=10)
        self.details.pack(fill="both", expand=True, padx=7, pady=7)
        actions = ttk.Frame(detail)
        actions.pack(fill="x", padx=7, pady=(0, 7))
        self.open_link_btn = ttk.Button(actions, text="Open linked file", command=self.open_linked, state="disabled")
        self.open_link_btn.pack(side="left", padx=(0, 5))
        ttk.Button(actions, text="Open source app", command=self.open_source_app).pack(side="left", padx=5)
        ttk.Button(actions, text="Watch video", command=self.watch_video).pack(side="left", padx=5)
        ttk.Button(actions, text="Preview saved HTML", command=self.preview_html).pack(side="left", padx=5)

    def _path_row(self, parent, row, label, variable, browse, kind):
        ttk.Label(parent, text=label + ":").grid(row=row, column=0, sticky="w", padx=8, pady=4)
        ttk.Entry(parent, textvariable=variable).grid(row=row, column=1, sticky="ew", padx=5, pady=4)
        ttk.Button(parent, text="Browse...", command=browse).grid(row=row, column=2, padx=5, pady=4)

    def _browse_file(self, variable, title, types):
        initial = Path(variable.get()).parent if variable.get() else APP_DIR
        result = filedialog.askopenfilename(title=title, initialdir=str(initial), filetypes=types)
        if result:
            variable.set(result)
            self._save_settings()

    def _browse_snippet_json(self):
        self._browse_file(self.snippet_json, "Choose the Snippet Library JSON export", [("JSON", "*.json"), ("All files", "*.*")])

    def _browse_diary_json(self):
        self._browse_file(self.diary_json, "Choose youtube_index.json", [("JSON", "*.json"), ("All files", "*.*")])

    def _browse_snippet_app(self):
        self._browse_file(self.snippet_app, "Choose the HTML Snippet Library app", [("HTML", "*.html;*.htm"), ("All files", "*.*")])

    def _browse_diary_app(self):
        self._browse_file(self.diary_app, "Choose the YouTube Diary app", [("HTML", "*.html;*.htm"), ("All files", "*.*")])

    def _browse_root(self):
        folder = filedialog.askdirectory(title="Choose your synced MyCreatorHub folder", initialdir=self.root_folder.get() or str(Path.home()))
        if folder:
            self.root_folder.set(folder)
            self._save_settings()
            self.search()

    def reload_catalogs(self, show_errors=True):
        self._save_settings()
        combined = []
        errors = []
        for source, path in (("HTML Snippet Library", self.snippet_json.get().strip()), ("YouTube Diary", self.diary_json.get().strip())):
            if not path:
                continue
            try:
                for record in read_records(path):
                    combined.append(self._normalize(record, source))
            except Exception as exc:
                errors.append(f"{source}: {exc}")
        self.records = combined
        self.search()
        counts = {name: sum(1 for item in combined if item["_source"] == name) for name in ("HTML Snippet Library", "YouTube Diary")}
        self._status(f"Loaded {counts['HTML Snippet Library']} library entries and {counts['YouTube Diary']} video entries." + (" Fix catalog path or JSON if a count is zero." if not combined else ""))
        if errors and show_errors:
            messagebox.showerror("Could not load a catalog", "\n\n".join(errors))

    @staticmethod
    def _normalize(record: dict, source: str) -> dict:
        if source == "YouTube Diary":
            tags = record.get("hints", [])
            if isinstance(tags, str):
                tags = [x.strip() for x in re.split(r"[,;]", tags) if x.strip()]
            fields = [record.get("level", ""), record.get("subject", ""), record.get("description", "")]
            return {
                **record, "_source": source,
                "_title": str(record.get("topic") or record.get("title") or record.get("video_id") or "(Untitled video)"),
                "_kind": "YouTube video", "_tags": tags if isinstance(tags, list) else [],
                "_notes": " · ".join(str(x) for x in fields if x),
                "_description": str(record.get("description") or ""),
                "_path": str(record.get("file") or record.get("path") or ""),
                "_content": "", "_html": "",
            }
        tags = record.get("tags", [])
        if isinstance(tags, str):
            tags = [x.strip() for x in re.split(r"[,;]", tags) if x.strip()]
        return {
            **record, "_source": source,
            "_title": str(record.get("name") or record.get("title") or "(Untitled library item)"),
            "_kind": str(record.get("kind") or record.get("format") or "File"),
            "_tags": tags if isinstance(tags, list) else [],
            "_notes": str(record.get("notes") or ""),
            "_path": str(record.get("folderPath") or record.get("path") or ""),
            "_content": str(record.get("content") or ""),
            "_html": str(record.get("html") or (record.get("content") if record.get("kind") == "html" else "") or ""),
        }

    @staticmethod
    def _tokens(text: str) -> list[str]:
        return [token for token in re.findall(r"[\w°]+", (text or "").casefold()) if token not in STOP_WORDS]

    def _score(self, item: dict, query: str) -> tuple[int, list[str]]:
        tokens = self._tokens(query)
        if not tokens:
            return 1, []
        fields = {
            "title": item["_title"].casefold(),
            "tags": " ".join(map(str, item["_tags"])).casefold(),
            "notes": item["_notes"].casefold(),
            "type": item["_kind"].casefold(),
            "path": item["_path"].casefold(),
            "content": (item["_content"] + " " + item["_html"]).casefold(),
            "video": str(item.get("video_id", "")).casefold(),
        }
        weights = {"title": 7, "tags": 8, "notes": 5, "type": 2, "path": 2, "content": 1, "video": 8}
        hits = []
        score = 0
        for token in tokens:
            token_score = max((weights[key] for key, value in fields.items() if token in value), default=0)
            if token_score:
                score += token_score
                hits.append(token)
        return score, hits

    def search(self):
        query = self.query.get().strip()
        scored = []
        for item in self.records:
            score, hits = self._score(item, query)
            if not query or score:
                scored.append((score, hits, item))
        scored.sort(key=lambda row: (-row[0], row[2]["_source"], row[2]["_title"].casefold()))
        self.results = scored
        for row in self.tree.get_children():
            self.tree.delete(row)
        for index, (score, _hits, item) in enumerate(scored):
            tags = ", ".join(str(tag) for tag in item["_tags"][:3])
            self.tree.insert("", "end", iid=str(index), values=(item["_source"], score, item["_title"], item["_kind"] + (f" · {tags}" if tags else "")))
        if scored:
            self.tree.selection_set("0")
            self._show_details(scored[0])
        else:
            self.selected = None
            self._set_details("")
            self.open_link_btn.configure(state="disabled")
        self._status(f"{len(scored)} match(es) across {len(self.records)} loaded entries.")

    def clear_search(self):
        self.query.set("")
        self.search()

    def _selected_row(self, _event=None):
        selected = self.tree.selection()
        if selected:
            index = int(selected[0])
            if index < len(self.results):
                self._show_details(self.results[index])

    def _show_details(self, result):
        score, hits, item = result
        self.selected = item
        tags = ", ".join(map(str, item["_tags"])) or "(none)"
        notes = item["_notes"] or "(none)"
        link = item["_path"] or "(no linked path)"
        extra = []
        if item.get("video_id"):
            extra.append(f"Video ID: {item['video_id']}")
        if item.get("subject"):
            extra.append(f"Subject: {item['subject']}")
        if item.get("description"):
            extra.append(f"Description: {item['description']}")
        content = item["_content"] or item["_html"]
        text = [f"App: {item['_source']}", f"Title: {item['_title']}", f"Type: {item['_kind']}", f"Matched clues: {', '.join(hits) or '(all entries)'}", f"Tags / hints: {tags}", f"Notes: {notes}", f"Linked file or location: {link}"] + extra
        if content:
            text.extend(["", "Saved content preview:", content[:2500]])
        self._set_details("\n".join(text))
        self.open_link_btn.configure(state="normal" if item["_path"] else "disabled")

    def _set_details(self, text: str):
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", text)
        self.details.configure(state="disabled")

    def _resolve(self, raw: str) -> Path | None:
        if not raw:
            return None
        root = Path(self.root_folder.get().strip()).expanduser() if self.root_folder.get().strip() else None
        candidate = Path(raw).expanduser()
        if not candidate.is_absolute() and root:
            parts = candidate.parts
            if parts and parts[0].casefold() in {"my drive", "google drive"}:
                candidate = Path(*parts[1:]) if len(parts) > 1 else Path()
            candidate = root / candidate
        candidate = candidate.resolve()
        if root:
            resolved_root = root.resolve()
            try:
                candidate.relative_to(resolved_root)
            except ValueError:
                return None
        return candidate

    def open_linked(self):
        if not self.selected:
            return
        target = self._resolve(self.selected["_path"])
        if target is None:
            messagebox.showwarning("Path not available", "Choose the synced root folder and check that this path is inside it.")
        elif not target.exists():
            messagebox.showinfo("File not found", f"This linked path is not present locally yet:\n{target}\n\nCheck Drive sync and the saved path.")
        else:
            self._open_path(target)

    @staticmethod
    def _open_path(target: Path):
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(target))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target)])
        except Exception as exc:
            messagebox.showerror("Could not open", str(exc))

    def open_source_app(self):
        if not self.selected:
            return
        variable = self.snippet_app if self.selected["_source"] == "HTML Snippet Library" else self.diary_app
        path = Path(variable.get().strip())
        if path.exists():
            webbrowser.open(path.resolve().as_uri())
        else:
            messagebox.showinfo("App path not set", "Browse to the corresponding HTML app file first.")

    def watch_video(self):
        if not self.selected or not self.selected.get("video_id"):
            messagebox.showinfo("No video ID", "Select a YouTube Diary entry first.")
            return
        webbrowser.open("https://www.youtube.com/watch?v=" + str(self.selected["video_id"]))

    def preview_html(self):
        if not self.selected:
            return
        html = self.selected.get("_html", "")
        if not html:
            linked = self._resolve(self.selected.get("_path", ""))
            if linked and linked.is_file() and linked.suffix.casefold() in {".html", ".htm"}:
                webbrowser.open(linked.as_uri())
                return
            messagebox.showinfo("No saved HTML", "This entry has no embedded HTML. Select a linked .html file or choose a Snippet Library HTML item.")
            return
        preview_dir = Path(tempfile.gettempdir()) / "MyCreatorHubPreviews"
        preview_dir.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", self.selected["_title"]).strip("_") or "preview"
        target = preview_dir / (safe_name[:60] + ".html")
        target.write_text(html, encoding="utf-8")
        webbrowser.open(target.as_uri())

    def _status(self, text: str):
        if hasattr(self, "status_var"):
            self.status_var.set(text)


def main():
    root = tk.Tk()
    Companion(root)
    root.mainloop()


if __name__ == "__main__":
    main()
