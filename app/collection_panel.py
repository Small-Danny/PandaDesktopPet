"""The active member's collection, built from the same data as chat and desktop playback."""
from __future__ import annotations

import logging
from pathlib import Path
import random
import sys
from time import perf_counter
import tkinter as tk
from tkinter import font as tkfont, ttk

from app import personalities
from app.action_frames import DESKTOP_TAG, available_actions, xmas_poses
from app.engine.contracts import BASE_ACTIONS
from app.engine.progression import VERSION, collected
from app.i18n import get_action_label, get_member_short_name, t
from app.official_mv_links import OFFICIAL_CHANNEL_URL, lookup_official_mv, open_official_youtube
from app.paths import resource_dir
from app.platform.win32 import ui_scale
from app.resource_store import open_resource_image
from app.status_card import MEMBER_THEMES

log = logging.getLogger(__name__)
INK, MUTED = "#43363f", "#6d616a"     # text; everything else takes the shown member's colours


def _apply_window_icon(win):
    """Give every Tk window the project icon instead of the default feather.

    Tk builds new icon handles for each ``iconbitmap`` call on a window and never frees
    them (+21 GDI, +7 USER per open). One default on the root is shared by all windows.
    """
    try:
        root = win._root()
        if getattr(root, "_panda_icon_ready", False) is True:
            return
        ico_path = Path(__file__).resolve().parent.parent / "build" / "PandaDesktopPet.ico"
        if ico_path.is_file():
            root.iconbitmap(default=str(ico_path))
        elif getattr(sys, "frozen", False) and sys.executable.lower().endswith(".exe"):
            root.iconbitmap(default=sys.executable)
        else:
            from PIL import Image, ImageTk

            avatar = resource_dir() / "work" / "characters" / "chorong" / "idle_01.png"
            with open_resource_image(avatar) as raw:
                img = raw.convert("RGBA").resize((32, 32), Image.Resampling.LANCZOS)
            root._panda_icon_photo = ImageTk.PhotoImage(img, master=root)
            root.iconphoto(True, root._panda_icon_photo)
        root._panda_icon_ready = True
    except Exception:
        log.debug("window icon unavailable", exc_info=True)


def action_candidates(library, member):
    """Skip loose source stills. Exact approval and fallback checks follow in small batches."""
    registry = getattr(library, "registry", None)
    if registry is None:
        return ()
    names = set(xmas_poses(library, member))
    for item in registry.data["assets"].values():
        if not isinstance(item, dict) or item.get("member") != member or item.get("runtime_ok") is not True:
            continue
        tags, name = item.get("tags", []), item.get("action")
        if isinstance(name, str) and name and isinstance(tags, list):
            if "static" not in tags or DESKTOP_TAG in tags:
                names.add(name)
    return sorted(names)


def action_row(action, member, lang):
    """(icon, name) for the list: signature moves bring their own icon, others get the play mark.

    Menus write "🥞 Namjoo: Chef Pancake Flip"; here the member is already in the heading.
    """
    icon, name = "▶", get_action_label(action, lang, member)
    head, _, rest = name.partition(" ")
    if rest and not any(c.isalnum() for c in head):
        icon, name = head, rest
        for mark in ("：", ": "):
            name = name.removeprefix(get_member_short_name(member, lang) + mark)
    return icon, name


def action_label(action, member, lang):
    return action_row(action, member, lang)[1]


class CollectionPanel:
    _closed = False
    _viewing = None
    _theme_member = None

    def __init__(self, pet, tab=None, member=None):
        self.pet = pet
        self._closed = False
        self.member = None
        self.view(member)
        self.tab = tab if tab in ("quotes", "actions", "songs") else "quotes"
        self.song_index = 0
        self.song_open = True      # its story is unfolded under its own row
        self.song_matches = []
        self._song_page = None
        self._song_url = None
        self._track_lines = {}
        self._copy_track = None
        self._scan_id = None
        self._action_lines = {}
        self._reset_status()
        self.window = win = tk.Toplevel(pet.root)
        win.withdraw()
        _apply_window_icon(win)
        win.attributes("-topmost", True)
        win.protocol("WM_DELETE_WINDOW", self.close)
        win.bind("<Escape>", lambda _: self.close())
        win.bind("<Destroy>", self._on_destroy, add="+")
        area = pet._pet_work_area()
        if area:
            # Tk geometry sizes only the client. Measure the hidden window on
            # the pet's monitor before reserving space for its caption and borders.
            win.geometry(f"200x200+{pet.x}+{pet.y}")
            win.update_idletasks()
            # The withdrawn wrapper can still report winfo_x/y == 0 after
            # iconbitmap, even though its client origin has already moved.
            border = max(0, win.winfo_rootx() - pet.x)
            frame_width = 2 * border
            frame_height = max(0, win.winfo_rooty() - pet.y) + border
        scale = ui_scale(win)
        if area:
            scale = min(scale, (area.width - frame_width) / 460, (area.height - frame_height) / 500)

        def px(n):
            return max(1, round(scale * n))

        width, height = px(460), px(500)
        x, y = pet.x - width - px(12), pet.y
        if area:
            x -= frame_width
            if x < area.left:
                x = pet.x + pet.width + px(12)
            x, y = area.clamp(x, y, width + frame_width, height + frame_height)
        win.geometry(f"{width}x{height}+{x}+{y}")
        font = ("Microsoft JhengHei UI", -px(14))
        win.configure(padx=px(18), pady=px(14))
        self.summary = tk.Label(win, font=(font[0], -px(18), "bold"))
        self.summary.pack(anchor="w")
        self.hint = tk.Label(win, font=font, fg=INK, justify="left", wraplength=px(416))
        self.hint.pack(anchor="w", pady=px(8))
        self._tabs = tabs = tk.Frame(win)
        tabs.pack(fill="x", pady=px(6))
        self.buttons = {}
        for tab in ("quotes", "actions", "songs"):
            button = tk.Button(tabs, font=font, relief="flat", pady=px(5), fg=INK, activeforeground=INK,
                               command=lambda key=tab: self.select(key))
            button.pack(side="left", fill="x", expand=True)
            self.buttons[tab] = button
        self.filters = tk.Frame(win)
        self._filter_pady = px(3)
        self.year = ttk.Combobox(self.filters, width=9, state="readonly", font=font)
        self.year.pack(side="left")
        self.year.bind("<<ComboboxSelected>>", self._filter_songs)
        self.topic = ttk.Combobox(self.filters, width=17, state="readonly", font=font)
        self.topic.pack(side="left", padx=(px(4), 0))
        self.topic.bind("<<ComboboxSelected>>", self._filter_songs)
        self.query = tk.StringVar(win)
        self.clear_songs = tk.Button(self.filters, text="×", font=font, command=self._clear_songs,
                                     relief="flat", fg=INK, activeforeground=INK)
        self.clear_songs.pack(side="right")
        self.search = tk.Entry(self.filters, width=8, textvariable=self.query, font=font, fg=INK)
        self.search.pack(side="left", fill="x", expand=True, padx=px(6))
        self._query_trace = self.query.trace_add("write", self._filter_songs)
        self.footer = tk.Frame(win)
        self.footer.pack(side="bottom", pady=(px(10), 0))
        self.play = tk.Button(self.footer, font=font, fg="white", relief="flat", activeforeground="white",
                              padx=px(10), pady=px(5), command=self.discover)
        self.play.pack(side="right")
        link_style = dict(font=(font[0], -px(13)), relief="flat", activeforeground=INK, padx=px(7), pady=px(5))
        self.youtube = tk.Button(self.footer, command=self._open_youtube, **link_style)
        self.copy_song = tk.Button(self.footer, command=self._copy_song, **link_style)
        self.status = tk.Label(win, font=font, wraplength=px(416))
        scroll = tk.Scrollbar(win)
        scroll.pack(side="right", fill="y")
        self._row_spacing = px(9)
        self._song_spacing = px(5)
        self.body = tk.Text(win, font=font, bg="white", fg=INK, relief="flat", wrap="word",
                            padx=px(12), pady=px(8), spacing3=self._row_spacing, yscrollcommand=scroll.set)
        self.body.pack(fill="both", expand=True)
        small = (font[0], -px(12))
        bold = (font[0], -px(14), "bold")
        # Wrapped lines start below the first character after "01  " or "▶  ".
        indent = tkfont.Font(root=win, font=small).measure("00\u00a0\u00a0")
        self.body.tag_configure("locked", foreground=MUTED)
        # An unfolded story sits under its row, indented and lightly tinted.
        self.body.tag_configure("detail", lmargin1=px(20), lmargin2=px(20))
        self.body.tag_configure("track_row", lmargin1=px(20), lmargin2=px(20) + indent)
        self.body.tag_configure("section", font=bold,
                                spacing1=px(5), spacing3=px(5), lmargin1=px(6))
        self.body.tag_configure("number", foreground=MUTED, font=small)
        self.body.tag_configure("entry", lmargin2=indent)
        # Icons share one column, so every name starts at the same place.
        self.body.tag_configure("action_row", tabs=(px(26),), lmargin2=px(26))
        self.body.tag_configure("action", foreground=INK, font=bold)
        self.body.tag_configure("play_icon", font=("Segoe UI Symbol", -px(13)))
        self.body.tag_configure("own_icon", font=("Segoe UI Emoji", -px(14)))
        self.body.tag_configure("fold", font=("Segoe UI Symbol", -px(17)))
        self.body.tag_configure("song", font=(font[0], -px(16), "bold"))
        self.body.tag_configure("date", foreground=MUTED, font=small, underline=False)
        self.body.tag_configure("title", foreground=INK, font=bold)
        self.body.tag_configure("credit", font=small, spacing2=px(4))
        self.body.tag_configure("selected_track")
        self.body.tag_bind("track", "<Button-1>", self._select_track)
        self.body.tag_configure("jump_hover")
        for tag in ("jump", "action"):
            self.body.tag_bind(tag, "<Enter>", self._hover_row)
            self.body.tag_bind(tag, "<Motion>", self._hover_row)
            self.body.tag_bind(tag, "<Leave>", self._clear_hover)
        self.body.tag_bind("jump", "<Button-1>", self._toggle_song)
        self.body.tag_bind("jump", "<Double-Button-1>", lambda _: "break")   # a double click is one click
        self.body.tag_bind("action", "<Button-1>", self._click_action)
        scroll.configure(command=self.body.yview)
        self.refresh()
        win.deiconify()

    def _apply_theme(self, member):
        """The colours of the member on show, as in the other panels."""
        if self._theme_member == member:
            return
        self._theme_member = member
        theme = MEMBER_THEMES.get(member, MEMBER_THEMES["chorong"])
        bg, accent, soft, tint = theme["soft_bg"], theme["accent"], theme["pill_fill"], theme["header_fill"]
        strong = theme["border"]
        self._tab_bg = (tint, strong)            # other tab, current tab
        for widget in (self.window, self._tabs, self.filters, self.footer, self.hint):
            widget.configure(bg=bg)
        for label in (self.summary, self.status):
            label.configure(bg=bg, fg=accent)
        for button in (*self.buttons.values(), self.clear_songs):
            button.configure(bg=tint, activebackground=strong)
        self.play.configure(bg=theme["primary"], activebackground=accent)
        for link in (self.youtube, self.copy_song):
            link.configure(bg=tint, fg=accent, activebackground=strong)
        for tag in ("section", "play_icon", "own_icon", "fold", "song", "credit", "selected_track"):
            self.body.tag_configure(tag, foreground=accent)
        for tag, color in (("detail", bg), ("section", soft), ("credit", tint),
                           ("selected_track", tint), ("jump_hover", soft)):
            self.body.tag_configure(tag, background=color)
        for tag in ("credit", "selected_track"):
            self.body.tag_configure(tag, lmargincolor=bg)      # the badge colour stays off the indent

    def _is_closed(self):
        if getattr(self, "_closed", False) or self.pet is None:
            return True
        win = getattr(self, "window", None)
        if isinstance(win, tk.Misc):
            try:
                return not win.winfo_exists()
            except tk.TclError:
                return True
        return False

    def _on_destroy(self, event=None):
        if event is not None and getattr(event, "widget", None) is not getattr(self, "window", None):
            return
        self._closed = True
        self._cancel_scan()
        self._reset_status()
        pet = self.pet
        self.pet = None
        if pet is not None and getattr(pet, "collection_panel", None) is self:
            pet.collection_panel = None

    def _cancel_scan(self):
        scan_id = getattr(self, "_scan_id", None)
        if scan_id is not None:
            self._scan_id = None
            try:
                self.window.after_cancel(scan_id)
            except tk.TclError:
                pass

    def _scan(self):
        # Registry checks may hash files on first access. Yield between batches.
        self._scan_id = None
        if self._is_closed():
            return
        deadline = perf_counter() + 0.006
        for name in self._pending:
            self.actions.extend(available_actions(self.pet.sprites, self.member, (name,)))
            if perf_counter() >= deadline:
                self._scan_id = self.window.after(5, self._scan)
                return
        self.refresh()

    def view(self, member):
        """Show this member's collection until the pet changes; None follows the pet."""
        host = self.pet.char_key
        self._viewing = (host, member) if member and member != host else None

    def _shown_member(self):
        host = self.pet.char_key
        if self._viewing is not None and self._viewing[0] != host:
            self._viewing = None
        return self._viewing[1] if self._viewing is not None else host

    def _on_stage(self, run):
        """Run once the shown member is the pet; she comes on stage first if needed."""
        if self.member == self.pet.char_key:
            run()
            return

        def arrived():
            if not self._is_closed() and self.member == self.pet.char_key:
                run()
            return True

        self.pet._with_member(self.member, arrived)

    def select(self, tab):
        if self._is_closed() or tab not in self.buttons:
            return
        if self.tab == "songs" and tab != "songs":
            self.filters.pack_forget()
            self.body.configure(spacing3=self._row_spacing)
            self._clear_song_tools()
            self._song_page = None
        if self.tab == "actions" and tab != "actions":
            self._reset_status()
            self.status.pack_forget()
        self.tab = tab
        self.refresh()
        self.body.yview_moveto(0)
        if tab == "songs":
            self._place_song()     # come back to the story left open

    def _clear_songs(self):
        if self._is_closed():
            return
        self.year.current(0)
        self.topic.current(0)
        self.query.set("")

    def _filter_songs(self, *_):
        if self._is_closed():
            return
        if self.tab == "songs":
            self.song_index, self.song_open = None, True      # the first match
            self.refresh()
            self.body.yview_moveto(0)

    def _clear_hover(self, event):
        if not self._is_closed():
            self.body.tag_remove("jump_hover", "1.0", "end")

    def _hover_row(self, event):
        if self._is_closed():
            return
        index = self.body.index(f"@{event.x},{event.y}")
        if "jump_hover" not in self.body.tag_names(index):
            self._clear_hover(event)
            self.body.tag_add("jump_hover", f"{index} linestart", f"{index} lineend")

    def _toggle_song(self, event):
        """Unfold the clicked story under its own row, or fold it; the row stays under the mouse."""
        if self._is_closed():
            return
        line = int(self.body.index(f"@{event.x},{event.y}").split(".")[0])
        if line in self._song_lines:
            row = self.body.dlineinfo(f"{line}.0")
            index = self._song_lines[line]
            self.song_open = not (self.song_open and index == self.song_index)
            self.song_index = index
            self.refresh()
            self._place_song(row[1] if row else 0)
        return "break"

    def _place_song(self, y=0):
        """Scroll so the current row is ``y`` pixels down, higher if its story would not fit below."""
        lines = list(self._song_lines)
        line = next((n for n in lines if self._song_lines[n] == self.song_index), None)
        if line is None:
            return
        start, pad = f"{line}.0", int(str(self.body["pady"]))
        self.body.yview(start)
        self.body.update_idletasks()
        row = self.body.dlineinfo(start)
        if row is None:
            return
        if self.song_open:
            after = lines.index(line) + 1
            end = f"{lines[after]}.0" if after < len(lines) else "end-1c"
            height = self.body.tk.call(self.body, "count", "-update", "-ypixels", start, end)
            height = int(height[0] if isinstance(height, tuple) else height or 0)
            y = min(y, self.body.winfo_height() - pad - height)
        y = max(pad, y)            # never cut off the row itself
        self.body.yview_scroll(row[1] - y, "pixels")

    def _insert_credits(self, credits, lang):
        from app.song_timeline import credit_labels
        labels = credit_labels(credits, lang)
        if labels:
            for i, label in enumerate(labels):
                if i:
                    self.body.insert("end", "  ")
                # Keep a name and its role together when the badges wrap.
                self.body.insert("end", "\u00a0" + label.replace(" ", "\u00a0") + "\u00a0", "credit")
            self.body.insert("end", "\n")

    def _clear_song_tools(self):
        self.youtube.pack_forget()
        self.copy_song.pack_forget()
        self.status.pack_forget()
        self._song_url = self._copy_track = None
        self._track_lines.clear()

    def _song_status(self, key, **values):
        self.status.configure(text=t(key, self.pet.lang, **values))
        self.status.pack(side="bottom", after=self.footer, fill="x")

    def _open_youtube(self):
        if self._is_closed() or self.tab != "songs" or not self._song_url:
            return
        self.status.pack_forget()
        if not open_official_youtube(self._song_url):
            self._song_status("collection_browser_failed")

    def _select_track(self, event):
        if self._is_closed() or self.tab != "songs":
            return
        line = int(self.body.index(f"@{event.x},{event.y}").split(".")[0])
        if line in self._track_lines:
            self._mark_track(line)
            self.status.pack_forget()
        return "break"

    def _mark_track(self, line):
        self._copy_track = self._track_lines[line]
        self.body.tag_remove("selected_track", "1.0", "end")
        self.body.tag_add("selected_track", f"{line}.0", f"{line}.end")

    def _copy_song(self):
        if self._is_closed() or self.tab != "songs" or not self._copy_track:
            return
        try:
            self.window.clipboard_clear()
            self.window.clipboard_append(self._copy_track)
        except tk.TclError:
            self._song_status("collection_copy_failed")
        else:
            self._song_status("collection_copied", name=self._copy_track)

    def _render_songs(self, lang):
        from app.song_timeline import DATES, SONGS, TOPICS, matching
        year = self.year.get() if self.year.current() > 0 else ""
        topic_index = max(0, self.topic.current())
        query = self.query.get()
        # Progress saves refresh the summary. Leave unchanged text in place so
        # Tk's estimates for wrapped line heights cannot shift the viewport.
        filters = (lang, year, topic_index, query)
        if self._song_page == (filters, self.song_index, self.song_open):
            return
        years = sorted({d[:4] for d in DATES}, reverse=True)
        self.year.configure(values=[t("collection_years", lang), *years])
        self.year.current(years.index(year) + 1 if year else 0)
        self.filters.pack(before=self.footer, fill="x", pady=self._filter_pady)
        self.topic.configure(values=[labels[lang] for labels in TOPICS.values()])
        self.topic.current(topic_index)
        self.song_matches = ids = matching(year, query, tuple(TOPICS)[topic_index])
        self.play.configure(text=t("collection_song_next", lang), state="normal" if ids else "disabled")
        scroll = self.body.yview()[0]
        self.body.configure(state="normal", spacing3=self._song_spacing)
        self.body.delete("1.0", "end")
        self._song_lines = {}
        self._clear_song_tools()
        if ids:
            if self.song_index not in ids:
                self.song_index = ids[0]
            for i in ids:
                opened = self.song_open and i == self.song_index
                self._song_lines[int(self.body.index("end-1c").split(".")[0])] = i
                self.body.insert("end", "▾ " if opened else "▸ ", ("jump", "fold"))
                self.body.insert("end", f"{DATES[i]}   ", ("jump", "date"))
                self.body.insert("end", SONGS[i][1], ("jump", "song" if opened else "title"))
                self.body.insert("end", "\n")
                if opened:
                    start = self.body.index("end-1c")
                    self._insert_story(i, lang)
                    self.body.tag_add("detail", start, "end-1c")
        else:
            self.body.insert("end", t("collection_no_song", lang))
        self.body.configure(state="disabled")
        self.body.yview_moveto(scroll)
        self._song_page = (filters, self.song_index, self.song_open)

    def _insert_story(self, index, lang):
        from app.song_timeline import DATES, ITEMS, SONGS, track_title
        ids = self.song_matches
        _, title, story, *_ = SONGS[index]
        item = ITEMS[index]
        credit = item.credit if item else t("collection_event", lang)
        # The verified link belongs to this release, not every track on it.
        mv = lookup_official_mv(DATES[index], title) if item else None
        self._song_url = mv["url"] if mv else OFFICIAL_CHANNEL_URL
        self.youtube.configure(text=t("collection_watch_mv" if mv else "collection_channel", lang))
        self.youtube.pack(side="left", padx=(0, self._filter_pady))
        if item and not mv:
            self.copy_song.configure(text=t("collection_copy_song", lang))
            self.copy_song.pack(side="left", padx=(0, self._filter_pady))
        detail = f"{credit}    {ids.index(index)+1} / {len(ids)}"
        if mv:
            detail += f"    ·    MV   {mv['label']}"
        elif item:
            detail += "    ·    " + t("collection_pick_track", lang)
        self.body.insert("end", detail + "\n", "locked")
        if item:
            self._insert_credits(item.member_credits, lang)
        self.body.insert("end", story.get(lang, story["zh_TW"]) + "\n")
        if item:
            for n, (raw, credits) in enumerate(zip(item.tracks, item.track_credits, strict=True), 1):
                if not mv:
                    self._track_lines[int(self.body.index("end-1c").split(".")[0])] = raw
                tags = ("track_row",) if mv else ("track_row", "track")
                self.body.insert("end", f"{n:02d}   ", ("number", *tags))
                self.body.insert("end", track_title(raw, lang) + "\n", tags)
                self._insert_credits(credits, lang)
            if self._track_lines:
                self._mark_track(next(iter(self._track_lines)))

    def _cancel_status_check(self):
        if getattr(self, "_status_id", None) is not None:
            try:
                self.window.after_cancel(self._status_id)
            except tk.TclError:
                pass
        self._status_id = None

    def _reset_status(self):
        self._cancel_status_check()
        self._status_action = None
        self._status_key = "collection_pick"
        self._was_locked = False

    def _show_status(self):
        lang = self.pet.lang
        name = action_label(self._status_action, self.member, lang) if self._status_action else ""
        self.status.configure(text=t(self._status_key, lang, name=name))

    def _check_playback(self):
        # Accepted requests can still be waiting for frames. Only report playback
        # once the desktop renderer has selected this action for the visible pet.
        self._status_id = None
        if self._is_closed() or self.tab != "actions" or self.pet.char_key != self.member:
            return
        shown = (getattr(self.pet, "_resolved_action", None) == self._status_action
                 and self.pet._pet_is_visible())
        previous = self._status_key
        if shown:
            self._status_key = "collection_playing"
        elif previous == "collection_playing":
            self._status_key = "collection_played"
        if previous != self._status_key:
            self._show_status()
        # Follow a running action to its real end. Only the wait for a slow
        # load has a limit; a calm state such as sleep is checked less often.
        if shown or (self._status_key == "collection_selected" and perf_counter() < self._status_deadline):
            self._status_id = self.window.after(250 if shown else 100, self._check_playback)

    def _click_action(self, event):
        if self._is_closed() or self.tab != "actions":
            return
        index = self.body.index(f"@{event.x},{event.y}")
        action = self._action_lines.get(int(index.split(".")[0]))
        if action and "action" in self.body.tag_names(index):
            self._on_stage(lambda: self._play_action(action))
        return "break"

    def _play_action(self, action):
        if (self._is_closed() or self.tab != "actions" or self.member != self.pet.char_key
                or self._scan_id is not None or action not in self.actions
                or self.pet.runtime["progression"]["version"] != VERSION):
            return
        self._reset_status()
        self._status_action = action
        row = self.pet.runtime["progression"]["members"].get(self.member, {})
        self._was_locked = action not in row.get("actions", ())
        self._status_key = "collection_selected"
        self._show_status()
        if action == "cheer":
            accepted = self.pet.trigger_cheer(kind="collection.play")
        elif action in BASE_ACTIONS:
            self.pet.set_state(action)
            accepted = True
        else:
            accepted = self.pet.trigger_special_action(action, kind="collection.play")
        if self._is_closed() or self._status_action != action or self._status_key != "collection_selected":
            return
        if not accepted:
            self._status_key = "collection_unavailable"
            self._show_status()
            return
        self._status_deadline = perf_counter() + 15
        self._check_playback()

    def discover(self):
        if self._is_closed():
            return
        if self.tab == "songs":
            ids = self.song_matches
            if ids:
                self.song_index = ids[(ids.index(self.song_index) + 1) % len(ids)]
                self.song_open = True
                self.refresh()
                self._place_song()
        elif self.tab == "quotes":
            self._on_stage(lambda: self.pet.chat_with_pet())
        elif self.playable:
            action = random.choice(self.playable)
            self._on_stage(lambda: self._play_action(action))

    def _action_controls(self, catalog, known):
        unlocked = set(known)
        # Never change ambient state (e.g. sleep) from the random button.
        specials = [a for a in catalog if a not in BASE_ACTIONS]
        new = [a for a in specials if a not in unlocked]
        self.playable = new or specials
        if self._was_locked and self._status_action in unlocked and self._status_key != "collection_unavailable":
            self._cancel_status_check()
            self._was_locked = False
            self._status_key = "collection_discovered"
        self.status.pack(side="bottom", after=self.footer, fill="x")
        self._show_status()
        return "collection_explore" if new else "collection_play"

    def refresh(self):
        if self._is_closed():
            return
        lang = self.pet.lang
        shown = self._shown_member()
        self._apply_theme(shown)
        progress = self.pet.runtime["progression"]
        self.window.title(t("collection", lang))
        if progress["version"] != VERSION:
            self.summary.configure(text=t("collection_newer", lang))
            for button in self.buttons.values():
                button.configure(state="disabled")
            self.body.configure(state="disabled")
            self.play.configure(state="disabled")
            return
        changed = self.member != shown
        if changed:
            self._cancel_scan()
            self._reset_status()
            self.member = shown
            self.actions = []
            self._pending = iter(action_candidates(self.pet.sprites, self.member))
            self._scan_id = self.window.after(1, self._scan)
        row = progress["members"].get(self.member, {})
        self.summary.configure(text=t("collection_summary", lang, name=get_member_short_name(self.member, lang),
                                      points=row.get("affinity", 0), days=row.get("days", 0)))
        songs = self.tab == "songs"
        self.hint.configure(text=t("collection_song_hint" if songs else "collection_hint", lang))
        quotes = personalities.member_quote_catalog(self.member, lang)
        scanning = self._scan_id is not None
        catalogs = {"quotes": quotes, "actions": () if scanning else self.actions}
        visible = {tab: collected(catalog, row.get(tab, ())) for tab, catalog in catalogs.items()}
        for tab, catalog in catalogs.items():
            done = len(visible[tab])
            count = "…" if tab == "actions" and scanning else f"{done}/{len(catalog)}"
            self.buttons[tab].configure(text=f"{t('collection_' + tab, lang)} {count}",
                                        bg=self._tab_bg[self.tab == tab])
        self.buttons["songs"].configure(text=t("collection_songs", lang),
                                        bg=self._tab_bg[songs])
        if songs:
            self._render_songs(lang)
            return
        chat = self.tab == "quotes"
        catalog = catalogs[self.tab]
        known = visible[self.tab]
        self._action_lines = {}
        button_key = "collection_chat" if chat else self._action_controls(catalog, known)
        self.play.configure(text=t(button_key, lang), state="normal" if chat or self.playable else "disabled")
        top = 0 if changed else self.body.yview()[0]
        self.body.configure(state="normal")
        self.body.delete("1.0", "end")
        if not chat and scanning:
            self.body.insert("end", "…")
        else:
            title = t("collection_collected" if chat else "collection_unlocked", lang)
            self.body.insert("end", f"{title}    {len(known)}\n", "section")
            for n, key in enumerate(known, 1):
                if chat:
                    self.body.insert("end", f"{n:02d}\u00a0\u00a0", ("number", "entry"))
                    self.body.insert("end", quotes[key] + "\n", "entry")
                else:
                    line = int(self.body.index("end-1c").split(".")[0])
                    self._action_lines[line] = key
                    icon, name = action_row(key, self.member, lang)
                    self.body.insert("end", icon, ("action", "action_row", "play_icon" if icon == "▶" else "own_icon"))
                    self.body.insert("end", "\t" + name, ("action", "action_row"))
                    self.body.insert("end", "\n", "action_row")
            remaining = len(catalog) - len(known)
            self.body.insert("end", f"{t('collection_locked', lang)}    {remaining}\n", "section")
            if remaining:
                hint = "collection_more_quotes" if chat else "collection_more_actions"
                self.body.insert("end", t(hint, lang), "locked")
        self.body.configure(state="disabled")
        self.body.yview_moveto(top)

    def close(self):
        if getattr(self, "_closed", False):
            return
        self._closed = True
        self._cancel_scan()
        self._reset_status()
        win = getattr(self, "window", None)
        if isinstance(win, tk.Misc):
            try:
                win.tk.call("tk::CancelRepeat")
            except tk.TclError:
                pass
        trace = getattr(self, "_query_trace", None)
        query = getattr(self, "query", None)
        if trace is not None and query is not None:
            self._query_trace = None
            try:
                query.trace_remove("write", trace)
            except tk.TclError:
                pass
        pet = self.pet
        self.pet = None
        if pet is not None and getattr(pet, "collection_panel", None) is self:
            pet.collection_panel = None
        if win is not None:
            try:
                from app.cursor_manager import release_cursor_hooks

                release_cursor_hooks((win,))
            except Exception:
                pass
            try:
                if not isinstance(win, tk.Misc) or win.winfo_exists():
                    win.withdraw()
                    win.destroy()
            except tk.TclError:
                    pass
