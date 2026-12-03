"""CustomTkinter view layer for MellowDesk."""

import ctypes
import colorsys
import json
import os
import sys
import tkinter as tk

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk


class ThemeManagerUI:
    APP_NAME = "MellowDesk"
    APP_TAGLINE = "Your desktop personalization workspace."
    APP_USER_MODEL_ID = "MellowDesk.Personalization.1"

    _hue_base_img: Image.Image
    _sv_base_img: Image.Image
    _hue_photo: ImageTk.PhotoImage
    _sv_photo: ImageTk.PhotoImage

    BG = "#111318"
    SURFACE = "#191C24"
    PILL = "#222733"
    PILL_HOVER = "#2B3140"
    BORDER = "#262B36"
    TEXT = "#F3F4F6"
    MUTED = "#9CA3AF"
    BODY = "#D1D5DB"
    ACCENT = "#4F6BED"

    def __init__(self, callbacks, preset_limit):
        self._set_app_user_model_id()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.cb = callbacks
        self.preset_limit = preset_limit
        self._icon_path = self._resource_path(os.path.join("assets", "mellowdesk.ico"))
        self.root = ctk.CTk()
        self.root.title(self.APP_NAME)
        self.root.configure(fg_color=self.BG)
        self.apply_window_icon(self.root)

        self.wallpaper_path = tk.StringVar(master=self.root)
        self.wallpaper_engine_project_path = tk.StringVar(master=self.root)
        self.selected_color = tk.StringVar(master=self.root, value=self.ACCENT)
        self.optional_color_vars = [tk.StringVar(master=self.root) for _ in range(5)]
        self.transparency_var = tk.BooleanVar(master=self.root, value=True)
        self.we_update_var = tk.BooleanVar(master=self.root, value=False)
        self.control_panel_color_vars = {
            key: tk.StringVar(master=self.root)
            for key in ("Hilight", "HotTrackingColor", "MenuHilight")
        }
        self.color_rows = {}
        self.optional_preview_labels = []
        self.control_panel_preview_labels = {}
        self._copied_tooltip = None
        self._copied_tooltip_after_id = None
        self._copy_icon = self._make_copy_icon("#9CA3AF")
        self._copy_icon_hover = self._make_copy_icon("#F3F4F6")

        self._build_header()
        self._build_footer()
        self._build_main_grid()
        self.root.update_idletasks()
        self._fit_window_to_work_area(self.root, minimum_width=1060,
                                      root_minimum_width=940)
        self._dark_titlebar()
        self.update_accent(self.ACCENT)

    @staticmethod
    def _set_app_user_model_id():
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                ThemeManagerUI.APP_USER_MODEL_ID)
        except (AttributeError, OSError, TypeError):
            pass

    @staticmethod
    def _resource_path(relative_path):
        bundle_root = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(bundle_root, relative_path)

    def apply_window_icon(self, window):
        if not os.path.isfile(self._icon_path):
            return
        try:
            window.iconbitmap(self._icon_path)
        except (AttributeError, OSError, tk.TclError):
            pass

    @staticmethod
    def _desktop_work_area(window):
        try:
            from ctypes import wintypes

            rect = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(
                    0x0030, 0, ctypes.byref(rect), 0):
                width = rect.right - rect.left
                height = rect.bottom - rect.top
                if width > 0 and height > 0:
                    return rect.left, rect.top, width, height
        except (AttributeError, OSError, TypeError, ValueError):
            pass
        try:
            return (0, 0, window.winfo_screenwidth(), window.winfo_screenheight())
        except tk.TclError:
            return 0, 0, 1280, 720

    def _fit_window_to_work_area(self, window, minimum_width=0, root_minimum_width=None):
        window.update_idletasks()
        req_h = window.winfo_reqheight()
        req_w = max(minimum_width, window.winfo_reqwidth())
        work_x, work_y, work_w, work_h = self._desktop_work_area(window)
        target_w = max(1, min(req_w, int(work_w * 0.94)))
        target_h = max(1, min(req_h + 8, int(work_h * 0.94)))
        if root_minimum_width is not None:
            window.minsize(min(root_minimum_width, target_w), target_h)
        x = work_x + (work_w - target_w) // 2
        y = work_y + (work_h - target_h) // 2
        window.geometry(f"{target_w}x{target_h}+{x}+{y}")
        return target_w, target_h

    def _card(self, parent, title, padding=11):
        card = ctk.CTkFrame(parent, fg_color=self.SURFACE, corner_radius=12,
                            border_width=1, border_color=self.BORDER)
        ctk.CTkLabel(card, text=title, text_color=self.TEXT,
                     font=("Segoe UI", 14, "bold")).pack(
                         anchor="w", padx=padding, pady=(9, 4))
        body = ctk.CTkFrame(card, fg_color="transparent", corner_radius=0)
        body.pack(fill="both", expand=True, padx=padding, pady=(0, padding))
        return card, body

    def _build_header(self):
        header = ctk.CTkFrame(self.root, fg_color="transparent", corner_radius=0)
        header.pack(fill="x", padx=18, pady=(11, 3))
        ctk.CTkLabel(header, text=self.APP_NAME, text_color=self.TEXT,
                     font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ctk.CTkLabel(header,
                     text=self.APP_TAGLINE,
                     text_color=self.MUTED, font=("Segoe UI", 12)).pack(anchor="w", pady=(1, 0))

    def _build_main_grid(self):
        main = ctk.CTkFrame(self.root, fg_color="transparent", corner_radius=0)
        main.pack(fill="both", expand=True, padx=16, pady=(7, 9))
        main.grid_columnconfigure(0, weight=4, uniform="main")
        main.grid_columnconfigure(1, weight=6, uniform="main")
        main.grid_rowconfigure(0, weight=1)
        left = ctk.CTkFrame(main, fg_color="transparent", corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        right = ctk.CTkFrame(main, fg_color="transparent", corner_radius=0)
        right.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        self._build_accent_card(left)
        self._build_wallpaper_card(left)
        self._build_system_colors_card(right)
        self._build_presets_card(right)
        self._build_effects_card(right)

    def _keep_preview_aspect(self, event):
        target_height = max(120, round(max(1, event.width) * 9 / 16))
        if abs(self.wallpaper_frame.winfo_height() - target_height) > 2:
            self.wallpaper_frame.configure(height=target_height)

    def _build_system_colors_card(self, parent):
        card, body = self._card(parent, "System colors", padding=10)
        card.pack(fill="x", pady=(0, 8))
        descriptions = [
            ("Links & Privacy Icons",
             "Hyperlinks in Settings, microphone/location tray icons, and system prompts"),
            ("Taskbar & Alt+Tab Focus",
             "Active app underlines on the taskbar and window switcher outlines"),
            ("Media & Volume Sliders",
             "Progress bars and playback controls in Windows media players"),
            ("Settings Toggles & Buttons",
             "Active switches, radio buttons, and primary controls in Windows Settings"),
            ("Flyouts & System Popups",
             "Quick Settings, Calendar, Notifications, and system dialog accents"),
            ("Selected Text & Items",
             "Highlighted text and selected files/rows in File Explorer"),
            ("Hover & Drag Selection Box",
             "Desktop drag-selection rectangle and hovered items"),
            ("Context Menu Highlight",
             "Hovered options in classic right-click and app menus"),
        ]
        cp_keys = ["Hilight", "HotTrackingColor", "MenuHilight"]
        for index, (title, subtitle) in enumerate(descriptions):
            kind = "optional" if index < 5 else "control_panel"
            key = index if index < 5 else cp_keys[index - 5]
            row = ctk.CTkFrame(body, fg_color="transparent", corner_radius=7, height=50)
            row.pack(fill="x", pady=2)
            row.pack_propagate(False)
            description_stack = ctk.CTkFrame(row, fg_color="transparent", corner_radius=0)
            description_stack.pack(side="left", fill="both", expand=True,
                                   padx=(7, 3), pady=2)
            title_row = ctk.CTkFrame(description_stack, fg_color="transparent", corner_radius=0)
            title_row.pack(anchor="w", fill="x", pady=(3, 1))
            name = ctk.CTkLabel(title_row, text=title, text_color=self.TEXT,
                                font=("Segoe UI", 11.5, "bold"), anchor="w",
                                height=20)
            name.pack(side="left")
            if kind == "control_panel":
                ctk.CTkLabel(
                    title_row, text="Sign-out required", fg_color="#232834",
                    text_color="#F3F4F6", font=("Segoe UI", 9.5, "bold"),
                    height=18, corner_radius=5, border_width=1,
                    border_color="#343C4E", padx=6, pady=0,
                ).pack(side="left", padx=(8, 0), pady=1)
            subtitle_label = ctk.CTkLabel(
                description_stack, text=subtitle, text_color=self.MUTED,
                font=("Segoe UI", 10), anchor="w", height=18)
            subtitle_label.pack(anchor="w", fill="x", pady=(0, 4))
            actions = ctk.CTkFrame(row, fg_color="transparent", corner_radius=0)
            actions.pack(side="right", padx=(3, 5))
            set_callback = (lambda idx=key: self.cb["choose_optional"](idx)) if kind == "optional" else (
                lambda cp_key=key: self.cb["choose_control_panel"](cp_key))
            set_button = ctk.CTkButton(actions, text="+ Set", width=67, height=27,
                                       corner_radius=8, fg_color=self.PILL,
                                       hover_color=self.PILL_HOVER, text_color=self.MUTED,
                                       font=("Segoe UI", 10), command=set_callback)
            selected = ctk.CTkFrame(actions, fg_color=self.PILL, corner_radius=8, height=30)
            copy_button = ctk.CTkLabel(
                selected, text="", image=self._copy_icon, width=24, height=24,
                corner_radius=6, fg_color="transparent", cursor="hand2")
            copy_button.pack(side="left", padx=(4, 0), pady=3)
            copy_button.bind("<Button-1>", lambda _event, k=kind, value=key,
                             target=copy_button: self._copy_system_color(k, value, target))
            copy_button.bind("<Enter>", lambda _event, button=copy_button:
                             button.configure(image=self._copy_icon_hover,
                                              fg_color=self.PILL_HOVER))
            copy_button.bind("<Leave>", lambda _event, button=copy_button:
                             button.configure(image=self._copy_icon,
                                              fg_color="transparent"))
            middle = ctk.CTkFrame(selected, fg_color="transparent", corner_radius=6)
            middle.pack(side="left", pady=3, padx=(4, 0))
            dot = ctk.CTkFrame(middle, width=12, height=12, fg_color=self.ACCENT,
                               corner_radius=6)
            dot.pack(side="left", padx=(0, 6), pady=6)
            hex_label = ctk.CTkLabel(middle, text="", text_color=self.BODY,
                                     font=("Consolas", 12), cursor="hand2",
                                     padx=6, height=24)
            hex_label.pack(side="left")

            def open_color_picker(_event=None, color_kind=kind, color_key=key):
                if color_kind == "optional":
                    optional_key = int(color_key)
                    current = self.optional_color_vars[optional_key].get()
                    self.cb["choose_optional"](optional_key, current)
                else:
                    control_key = str(color_key)
                    current_rgb = self.control_panel_color_vars[control_key].get()
                    current = self._rgb_hex(current_rgb) if current_rgb else self.ACCENT
                    self.cb["choose_control_panel"](control_key, current)

            def brighten_middle(_event, container=middle, label=hex_label):
                container.configure(fg_color=self.PILL_HOVER)
                label.configure(text_color=self.TEXT)

            def restore_middle(_event, container=middle, label=hex_label):
                container.configure(fg_color="transparent")
                label.configure(text_color=self.BODY)

            for interactive in (middle, dot, hex_label):
                interactive.configure(cursor="hand2")
                interactive.bind("<Button-1>", open_color_picker)
                interactive.bind("<Enter>", brighten_middle)
                interactive.bind("<Leave>", restore_middle)

            divider = ctk.CTkFrame(selected, width=1, height=16, fg_color="#2E3442",
                                   corner_radius=0)
            divider.pack(side="left", padx=4, pady=7)
            reset_button = ctk.CTkButton(
                selected, text="×", width=22, height=22, corner_radius=6,
                fg_color="transparent", hover_color="#3B1D22", text_color=self.MUTED,
                font=("Segoe UI", 12), cursor="hand2",
                command=lambda k=kind, value=key: self.cb["reset_color"](k, value),
            )
            reset_button.pack(side="left", padx=(4, 4), pady=4)
            reset_button.bind("<Enter>", lambda _event, button=reset_button:
                              button.configure(text_color="#F87171"), add=True)
            reset_button.bind("<Leave>", lambda _event, button=reset_button:
                              button.configure(text_color=self.MUTED), add=True)
            set_button.pack(side="right")
            def hover_row(_event=None, target=row):
                target.configure(fg_color="#20242E")

            def restore_row(_event=None, target=row):
                def restore_if_outside():
                    pointer_x, pointer_y = self.root.winfo_pointerxy()
                    left, top = target.winfo_rootx(), target.winfo_rooty()
                    right, bottom = left + target.winfo_width(), top + target.winfo_height()
                    if not (left <= pointer_x < right and top <= pointer_y < bottom):
                        target.configure(fg_color="transparent")
                self.root.after_idle(restore_if_outside)

            for hover_widget in (row, name, subtitle_label):
                hover_widget.bind("<Enter>", hover_row)
                hover_widget.bind("<Leave>", restore_row)
            self.color_rows[(kind, key)] = {"set": set_button, "selected": selected,
                                            "dot": dot, "hex": hex_label,
                                            "copy": copy_button, "middle": middle,
                                            "divider": divider, "reset": reset_button}
            if kind == "optional":
                self.optional_preview_labels.append(row)
            else:
                self.control_panel_preview_labels[key] = row
            self.refresh_color_row(kind, key)

    def _build_presets_card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=self.SURFACE, corner_radius=12,
                            border_width=1, border_color=self.BORDER)
        card.pack(fill="x", pady=(0, 8))
        header = ctk.CTkFrame(card, fg_color="transparent", corner_radius=0)
        header.pack(fill="x", padx=11, pady=(8, 3))
        ctk.CTkLabel(header, text="Saved Presets", text_color=self.TEXT,
                     font=("Segoe UI", 14, "bold")).pack(side="left")
        ctk.CTkLabel(
            header, text="Select to load & edit · Apply Changes to activate",
            text_color=self.MUTED, font=("Segoe UI", 10.5),
        ).pack(side="left", padx=(10, 8))
        self.preset_count = ctk.CTkLabel(header, text=f"0/{self.preset_limit}",
                                         text_color=self.MUTED, fg_color=self.PILL,
                                         corner_radius=9, font=("Segoe UI", 10),
                                         padx=9, pady=3)
        self.preset_count.pack(side="right")
        self.preset_frame = ctk.CTkFrame(card, fg_color="transparent", corner_radius=0,
                         height=34)
        self.preset_frame.pack(fill="x", padx=8, pady=(2, 8))
        self.preset_frame.pack_propagate(False)

    def _build_effects_card(self, parent):
        card, body = self._card(parent, "Effects & behavior", padding=10)
        card.pack(fill="x")
        ctk.CTkSwitch(body, text="Transparency", variable=self.transparency_var,
                      command=self.cb["toggle_transparency"], progress_color=self.ACCENT,
                      button_color="#E5E7EB", button_hover_color="#FFFFFF",
                      text_color=self.BODY, font=("Segoe UI", 11)).pack(anchor="w", pady=(0, 5))
        ctk.CTkSwitch(body, text="Disable Wallpaper Engine Updating",
                      variable=self.we_update_var, progress_color=self.ACCENT,
                      button_color="#E5E7EB", button_hover_color="#FFFFFF",
                      text_color=self.BODY, font=("Segoe UI", 11)).pack(anchor="w")

    def _build_accent_card(self, parent):
        card, body = self._card(parent, "Accent color")
        card.pack(fill="x", pady=(0, 11))
        row = ctk.CTkFrame(body, fg_color="transparent", corner_radius=0)
        row.pack(fill="x")
        self.accent_swatch = ctk.CTkFrame(row, width=42, height=42,
                                          fg_color=self.ACCENT, corner_radius=10)
        self.accent_swatch.pack(side="left", padx=(0, 9))
        self.accent_swatch.pack_propagate(False)
        copy_group = ctk.CTkFrame(row, fg_color="transparent", corner_radius=0)
        copy_group.pack(side="left", fill="x", expand=True)
        self.accent_hex_label = ctk.CTkLabel(copy_group, text=self.ACCENT,
                                             text_color=self.TEXT,
                                             font=("Consolas", 12, "bold"))
        self.accent_hex_label.pack(anchor="w")
        ctk.CTkButton(copy_group, text="Copy", width=54, height=24, corner_radius=7,
                      fg_color=self.PILL, hover_color=self.PILL_HOVER,
                      text_color=self.BODY, font=("Segoe UI", 10),
                      command=self._copy_accent).pack(anchor="w", pady=(3, 0))
        ctk.CTkButton(row, text="Choose color", width=108, height=36, corner_radius=8,
                      fg_color=self.ACCENT, hover_color="#405BD4", text_color="#FFFFFF",
                      font=("Segoe UI", 11, "bold"),
                      command=self.cb["choose_accent"]).pack(side="right", padx=(6, 0))

    def _build_wallpaper_card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=self.SURFACE, corner_radius=12,
                            border_width=1, border_color=self.BORDER)
        card.pack(fill="both", expand=True)
        card_header = ctk.CTkFrame(card, fg_color="transparent", corner_radius=0)
        card_header.pack(fill="x", padx=11, pady=(9, 4))
        ctk.CTkLabel(card_header, text="Wallpaper", text_color=self.TEXT,
                     font=("Segoe UI", 14, "bold")).pack(side="left")
        self.wallpaper_source_badge = ctk.CTkLabel(
            card_header, text="", corner_radius=8, font=("Segoe UI", 10, "bold"),
            padx=8, pady=3)
        body = ctk.CTkFrame(card, fg_color="transparent", corner_radius=0)
        body.pack(fill="both", expand=True, padx=11, pady=(0, 10))
        self.wallpaper_label = ctk.CTkLabel(body, text="No wallpaper selected",
                                            text_color=self.MUTED,
                                            font=("Segoe UI", 11), anchor="w")
        self.wallpaper_label.pack(fill="x", pady=(0, 7))
        self.wallpaper_frame = ctk.CTkFrame(body, fg_color="#13161D", corner_radius=10,
                                            border_width=1, border_color=self.BORDER, height=170)
        self.wallpaper_frame.pack(fill="x", pady=(0, 10))
        self.wallpaper_frame.pack_propagate(False)
        self.wallpaper_preview = ctk.CTkLabel(
            self.wallpaper_frame, text="No wallpaper selected", text_color="#667085",
            fg_color="transparent", corner_radius=8, font=("Segoe UI", 11))
        self.wallpaper_preview.pack(fill="both", expand=True, padx=2, pady=2)
        self.wallpaper_frame.bind("<Configure>", self._keep_preview_aspect)
        actions = ctk.CTkFrame(body, fg_color="transparent", corner_radius=0)
        actions.pack(fill="x")
        actions.grid_columnconfigure((0, 1), weight=1, uniform="wallpaper-buttons")
        for column, (text, callback) in enumerate((
            ("Choose wallpaper", self.cb["choose_wallpaper"]),
            ("Wallpaper Engine", self.cb["launch_wallpaper_engine"]),
        )):
            ctk.CTkButton(actions, text=text, height=36, corner_radius=8,
                          fg_color=self.PILL, hover_color=self.PILL_HOVER,
                          text_color=self.BODY, font=("Segoe UI", 11),
                          command=callback).grid(row=0, column=column, sticky="ew",
                                                padx=(0, 5) if column == 0 else (5, 0))

        self.we_status_card = ctk.CTkFrame(
            body, fg_color="#13161D", corner_radius=10,
            border_width=1, border_color=self.BORDER)
        self.we_status_card.pack(fill="x", pady=(10, 0))
        self.we_status_card.grid_columnconfigure(1, weight=1)
        self.we_status_thumb = ctk.CTkLabel(
            self.we_status_card, text="▧", width=64, height=36, corner_radius=6,
            fg_color=self.SURFACE, text_color="#667085", font=("Segoe UI", 18))
        self.we_status_thumb.grid(row=0, column=0, padx=(10, 10), pady=10)
        self.we_status_text_stack = ctk.CTkFrame(
            self.we_status_card, fg_color="transparent", corner_radius=0)
        self.we_status_text_stack.grid(row=0, column=1, sticky="ew", pady=8)
        self.we_status_micro = ctk.CTkLabel(
            self.we_status_text_stack, text="WALLPAPER ENGINE", height=15,
            text_color=self.MUTED, font=("Segoe UI", 9.5, "bold"), anchor="w")
        self.we_status_micro.pack(fill="x")
        self.we_status_title = ctk.CTkLabel(
            self.we_status_text_stack, text="No Wallpaper Engine wallpaper detected",
            height=19, text_color=self.TEXT, font=("Segoe UI", 12, "bold"), anchor="w")
        self.we_status_title.pack(fill="x")
        self.we_status_metadata = ctk.CTkLabel(
            self.we_status_text_stack, text="Sync to read the active wallpaper",
            height=16, text_color=self.MUTED, font=("Segoe UI", 10.5), anchor="w")
        self.we_status_metadata.pack(fill="x")
        self.we_status_actions = ctk.CTkFrame(
            self.we_status_card, fg_color="transparent", corner_radius=0)
        self.we_status_actions.grid(row=0, column=2, padx=(8, 10), pady=10)
        ctk.CTkButton(
            self.we_status_actions, text="Sync", width=46, height=26, corner_radius=6,
            fg_color=self.PILL, hover_color=self.PILL_HOVER, text_color=self.BODY,
            font=("Segoe UI", 10), command=self.cb["sync_wallpaper_engine"],
        ).pack(side="left")
        self.we_clear_button = ctk.CTkButton(
            self.we_status_actions, text="×", width=24, height=26, corner_radius=6,
            fg_color="transparent", hover_color="#3B1D22", text_color=self.MUTED,
            font=("Segoe UI", 15), command=self.cb["clear_wallpaper_engine"],
        )

    def set_wallpaper_details(self, title="", source=None):
        self.wallpaper_label.configure(
            text=title or "No wallpaper selected",
            text_color=self.BODY if title else self.MUTED)
        if source == "wallpaper_engine":
            self.wallpaper_source_badge.configure(
                text="Wallpaper Engine", fg_color="#1E293B", text_color="#60A5FA")
            self.wallpaper_source_badge.pack(side="right")
        elif source == "static":
            self.wallpaper_source_badge.configure(
                text="Static Image", fg_color=self.PILL, text_color=self.BODY)
            self.wallpaper_source_badge.pack(side="right")
        else:
            self.wallpaper_source_badge.pack_forget()

    def set_wallpaper_engine_status(self, info=None, state="live", selected=False, image=None):
        previous_path = getattr(self, "_we_status_path", None)
        current_path = info.get("project_path") if info else None
        self.wallpaper_engine_status_info = info
        self._we_status_path = current_path
        if info:
            self.we_status_micro.configure(
                text="SAVED IN PRESET" if state == "saved" else "LIVE IN WALLPAPER ENGINE")
            title = str(info.get("title") or "Wallpaper Engine wallpaper")
            self.we_status_title.configure(text=title if len(title) <= 23 else title[:20] + "…")
            details = [str(info.get("type") or "Wallpaper")]
            if info.get("workshop_id"):
                details.append(f"ID {info['workshop_id']}")
            self.we_status_metadata.configure(text=" • ".join(details))
        else:
            self.we_status_micro.configure(text="WALLPAPER ENGINE")
            self.we_status_title.configure(text="No active wallpaper detected")
            self.we_status_metadata.configure(text="Sync to read current wallpaper")
        if image is not None:
            self.we_status_thumb.configure(image=image, text="")
            self._we_status_image = image
        elif not info or previous_path != current_path:
            self.we_status_thumb.configure(image=None, text="▧")
            self._we_status_image = None
        if selected:
            self.we_clear_button.pack(side="left", padx=(3, 0))
        else:
            self.we_clear_button.pack_forget()

    def _build_footer(self):
        footer = ctk.CTkFrame(self.root, fg_color="transparent", corner_radius=0)
        footer.pack(side="bottom", fill="x", padx=16, pady=(0, 9))
        ctk.CTkFrame(footer, fg_color=self.PILL, height=1, corner_radius=0).pack(
            fill="x", pady=(0, 8))
        actions = ctk.CTkFrame(footer, fg_color="transparent", corner_radius=0)
        actions.pack(fill="x")
        status = ctk.CTkFrame(actions, fg_color="transparent", corner_radius=0)
        status.pack(side="left")
        self.status_dot = ctk.CTkFrame(status, width=8, height=8,
                                       fg_color="#10B981", corner_radius=5)
        self.status_dot.pack(side="left", padx=(0, 8), pady=6)
        self.status_label = ctk.CTkLabel(status, text="Ready", text_color=self.MUTED,
                                         font=("Segoe UI", 11))
        self.status_label.pack(side="left")
        ctk.CTkFrame(actions, width=1, height=18, fg_color=self.BORDER,
                     corner_radius=0).pack(side="left", padx=(14, 14))
        ctk.CTkButton(
            actions, text="Sign out…", width=92, height=34, corner_radius=8,
            fg_color="transparent", hover_color="#3B1D22", border_width=1,
            border_color="#3B2327", text_color="#F87171", font=("Segoe UI", 11),
            command=self._confirm_sign_out,
        ).pack(side="left")
        button_group = ctk.CTkFrame(actions, fg_color="transparent", corner_radius=0)
        button_group.pack(side="right")
        ctk.CTkButton(button_group, text="Save Preset", width=112, height=36,
                      corner_radius=8, fg_color=self.PILL, hover_color=self.PILL_HOVER,
                      text_color=self.BODY, font=("Segoe UI", 11),
                      command=self.cb["save_preset"]).pack(side="left", padx=(0, 8))
        self.apply_button = ctk.CTkButton(
            button_group, text="Apply Changes", width=136, height=36, corner_radius=8,
            fg_color=self.ACCENT, hover_color="#405BD4", text_color="#FFFFFF",
            font=("Segoe UI", 11, "bold"), command=self.cb["apply"],
        )
        self.apply_button.pack(side="left")

    def _confirm_sign_out(self):
        popup = ctk.CTkToplevel(self.root)
        popup.title(self.APP_NAME)
        popup.resizable(False, False)
        popup.configure(fg_color=self.BG)
        popup.transient(self.root)
        popup.grab_set()
        self.apply_window_icon(popup)

        def cancel():
            try:
                if popup.grab_current() is popup:
                    popup.grab_release()
            except tk.TclError:
                pass
            popup.destroy()

        def confirm():
            cancel()
            self.cb["logoff"]()

        popup.protocol("WM_DELETE_WINDOW", cancel)
        popup.bind("<Escape>", lambda _event: cancel())
        ctk.CTkLabel(
            popup, text="Sign out to apply all changes?", text_color=self.TEXT,
            font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=20, pady=(18, 12))

        explanation = ctk.CTkFrame(
            popup, fg_color=self.SURFACE, corner_radius=10,
            border_width=1, border_color=self.BORDER)
        explanation.pack(fill="x", padx=20)
        ctk.CTkLabel(
            explanation,
            text=("Some Windows colors—such as selection rectangles, highlighted text, "
                  "and classic menu highlights—are cached by Windows and won't update "
                  "until you sign out of your account."),
            text_color=self.BODY, font=("Segoe UI", 11), justify="left",
            anchor="w", wraplength=380).pack(fill="x", padx=13, pady=(12, 6))
        ctk.CTkLabel(
            explanation,
            text=("Signing out acts like a fast refresh without restarting your PC. "
                  "Your new colors will appear as soon as you sign back in."),
            text_color=self.MUTED, font=("Segoe UI", 11), justify="left",
            anchor="w", wraplength=380).pack(fill="x", padx=13, pady=(0, 12))

        warning = ctk.CTkFrame(
            popup, fg_color="#1D222D", corner_radius=8,
            border_width=1, border_color="#333B4D")
        warning.pack(fill="x", padx=20, pady=(10, 0))
        warning_content = ctk.CTkFrame(warning, fg_color="transparent", corner_radius=0)
        warning_content.pack(fill="x", padx=11, pady=8)
        ctk.CTkLabel(
            warning_content, text="Important:", text_color="#FCA5A5",
            font=("Segoe UI", 11, "bold"), anchor="w").pack(side="left", anchor="n")
        ctk.CTkLabel(
            warning_content,
            text="Save any open files first—Windows will close all open apps when signing out.",
            text_color=self.TEXT, font=("Segoe UI", 11), justify="left",
            anchor="w", wraplength=290).pack(side="left", fill="x", expand=True, padx=(5, 0))

        buttons = ctk.CTkFrame(popup, fg_color="transparent", corner_radius=0)
        buttons.pack(fill="x", padx=20, pady=(12, 16))
        ctk.CTkButton(
            buttons, text="Cancel", width=100, height=34, corner_radius=8,
            fg_color=self.PILL, hover_color=self.PILL_HOVER, text_color=self.BODY,
            font=("Segoe UI", 11), command=cancel,
        ).pack(side="left")
        ctk.CTkButton(
            buttons, text="Sign out now", width=126, height=34, corner_radius=8,
            fg_color="#DC2626", hover_color="#B91C1C", text_color="#FFFFFF",
            font=("Segoe UI", 11, "bold"), command=confirm,
        ).pack(side="right")
        self._fit_window_to_work_area(popup, minimum_width=440)
        self._dark_titlebar(popup)
        popup.focus_set()

    def _dark_titlebar(self, window=None):
        try:
            target_window = window or self.root
            target_window.update_idletasks()
            hwnd = target_window.winfo_id()
            enabled = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 20, ctypes.byref(enabled), ctypes.sizeof(enabled))
            color = ctypes.c_int(0x00181311)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 35, ctypes.byref(color), ctypes.sizeof(color))
            text_color = ctypes.c_int(0x00F4F3F3)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 36, ctypes.byref(text_color), ctypes.sizeof(text_color))
        except (AttributeError, OSError, TypeError):
            pass

    def update_accent(self, color):
        self.accent_color = color.upper()
        self.accent_swatch.configure(fg_color=color)
        self.accent_hex_label.configure(text=color.upper())
        self.apply_button.configure(fg_color=color, hover_color="#405BD4")

    def refresh_color_row(self, kind, key):
        widgets = self.color_rows.get((kind, key))
        if not widgets:
            return
        raw = self.optional_color_vars[key].get() if kind == "optional" else self.control_panel_color_vars[key].get()
        color = raw if kind == "optional" else self._rgb_hex(raw)
        if not color:
            widgets["selected"].pack_forget()
            widgets["set"].pack(side="right")
            return
        widgets["set"].pack_forget()
        widgets["dot"].configure(fg_color=color)
        widgets["hex"].configure(text=color)
        widgets["selected"].pack(side="right")

    @staticmethod
    def _rgb_hex(value):
        try:
            red, green, blue = (int(part) for part in value.split())
            if all(0 <= channel <= 255 for channel in (red, green, blue)):
                return f"#{red:02X}{green:02X}{blue:02X}"
        except (AttributeError, ValueError):
            pass
        return ""

    def update_status(self, message, is_loading=False, is_error=False):
        dot_color = "#FBBF24" if is_loading else "#EF4444" if is_error else "#10B981"
        self.status_dot.configure(fg_color=dot_color)
        self.status_label.configure(text_color="#F87171" if is_error else self.MUTED)
        self.status_label.configure(text=message)
        self.root.update_idletasks()

    def _copy_accent(self):
        color = self.accent_color
        self.root.clipboard_clear()
        self.root.clipboard_append(color)
        self.update_status(f"Copied {color}")

    @staticmethod
    def _make_copy_icon(color):
        image = Image.new("RGBA", (28, 28), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((8, 3, 24, 20), radius=3, outline=color, width=2)
        draw.rounded_rectangle((4, 8, 20, 25), radius=3, outline=color, width=2)
        return ctk.CTkImage(light_image=image, dark_image=image, size=(14, 14))

    def _show_copied_tooltip(self, target_widget, text="Copied"):
        if self._copied_tooltip_after_id is not None:
            try:
                self.root.after_cancel(self._copied_tooltip_after_id)
            except tk.TclError:
                pass
            self._copied_tooltip_after_id = None
        if self._copied_tooltip is not None:
            try:
                if self._copied_tooltip.winfo_exists():
                    self._copied_tooltip.destroy()
            except tk.TclError:
                pass

        tooltip = ctk.CTkToplevel(self.root)
        self._copied_tooltip = tooltip
        self.apply_window_icon(tooltip)
        tooltip.overrideredirect(True)
        tooltip.attributes("-topmost", True)
        tooltip.configure(fg_color="#111318")
        badge = ctk.CTkFrame(tooltip, fg_color="#111318", corner_radius=6,
                             border_width=1, border_color="#2E3442")
        badge.pack()
        ctk.CTkLabel(badge, text=text, text_color="#10B981",
                     font=("Segoe UI", 11, "bold")).pack(padx=9, pady=3)
        tooltip.update_idletasks()
        x = target_widget.winfo_rootx() + target_widget.winfo_width() // 2
        y = target_widget.winfo_rooty() - 28
        tooltip.geometry(f"+{x - tooltip.winfo_width() // 2}+{y}")

        def close_tooltip():
            if self._copied_tooltip is tooltip:
                self._copied_tooltip = None
                self._copied_tooltip_after_id = None
            try:
                if tooltip.winfo_exists():
                    tooltip.destroy()
            except tk.TclError:
                pass

        self._copied_tooltip_after_id = self.root.after(1200, close_tooltip)

    def _copy_system_color(self, kind, key, target_widget):
        widgets = self.color_rows.get((kind, key))
        if not widgets:
            return
        color = widgets["hex"].cget("text").upper()
        if not color:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(color)
        self.update_status(f"Copied {color}")
        self._show_copied_tooltip(target_widget)

    def refresh_presets(self):
        for child in self.preset_frame.winfo_children():
            child.destroy()
        files = self.cb["list_presets"]()
        self.preset_count.configure(text=f"{len(files)}/{self.preset_limit}")
        rows = max(1, (len(files) + 3) // 4)
        self.preset_frame.configure(height=34 if not files else rows * 35 + 4)
        for column in range(4):
            self.preset_frame.grid_columnconfigure(column, weight=1, uniform="preset-chips")
        if not files:
            ctk.CTkLabel(self.preset_frame,
                         text="No saved presets yet. Save one to pin it here.",
                         text_color=self.MUTED, font=("Segoe UI", 11)).grid(
                             row=0, column=0, columnspan=4, sticky="w", padx=4, pady=5)
            return
        for index, path in enumerate(files):
            name = os.path.splitext(os.path.basename(path))[0]
            color = self._preset_color(path)
            chip = ctk.CTkFrame(self.preset_frame, fg_color=self.PILL,
                                corner_radius=8, height=31)
            chip.grid(row=index // 4, column=index % 4, sticky="ew", padx=3, pady=2)
            chip.grid_columnconfigure(1, weight=1)
            accent_dot = ctk.CTkFrame(chip, width=10, height=10, fg_color=color,
                                      corner_radius=5)
            accent_dot.pack_propagate(False)
            accent_dot.grid_propagate(False)
            accent_dot.grid(row=0, column=0, padx=(7, 5), pady=8)
            ctk.CTkButton(chip, text=name, command=lambda p=path: self.cb["apply_preset"](p),
                          fg_color="transparent", hover_color=self.PILL_HOVER,
                          text_color=self.BODY, height=27, corner_radius=6,
                          anchor="w", font=("Segoe UI", 10)).grid(
                              row=0, column=1, sticky="ew", pady=2)
            ctk.CTkButton(chip, text="×", width=24, height=27, corner_radius=6,
                          fg_color="transparent", hover_color="#3B1D22",
                          text_color=self.MUTED, font=("Segoe UI", 14),
                          command=lambda p=path: self.cb["delete_preset"](p)).grid(
                              row=0, column=2, padx=(1, 2), pady=2)

    def _preset_color(self, path):
        try:
            with open(path, "r", encoding="utf-8") as file:
                preset = json.load(file)
            if isinstance(preset, dict):
                for key in ("accent_color", "accent", "selected_color", "color"):
                    color = preset.get(key)
                    if isinstance(color, str) and self._valid_hex(color):
                        return color.upper()
            return self.ACCENT
        except (OSError, ValueError, AttributeError):
            return self.ACCENT

    def set_wallpaper_preview(self, image=None, text=""):
        self.wallpaper_preview.configure(image=image, text="" if image else text)
        # Keep the prior CTkImage alive while CTkLabel updates its underlying
        # Tcl image handle; dropping it first can leave a stale pyimage name.
        self.wallpaper_image = image

    def open_color_picker(self, initial_color, callback=None):
        _, _, work_width, work_height = self._desktop_work_area(self.root)
        width = min(456, max(320, work_width - 70))
        body_height = min(450, max(300, work_height - 150))
        hue_height, square_height = 18, 150
        colors = self.cb["load_favorites"]()
        colors = list(dict.fromkeys(
            value.upper() for value in colors
            if isinstance(value, str) and self._valid_hex(value)))[:16]
        selected = initial_color.upper() if self._valid_hex(initial_color) else self.ACCENT
        popup = ctk.CTkToplevel(self.root)
        popup.title(self.APP_NAME)
        popup.configure(fg_color=self.BG)
        self.apply_window_icon(popup)
        popup.resizable(False, False)
        popup.transient(self.root)
        popup.grab_set()

        header = ctk.CTkFrame(popup, fg_color=self.SURFACE, corner_radius=0)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="Choose a color", text_color=self.TEXT,
                     font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=18, pady=(12, 0))
        ctk.CTkLabel(header, text="Drag to refine, enter a hex value, or choose a saved color.",
                     text_color=self.MUTED, font=("Segoe UI", 11)).pack(
                         anchor="w", padx=18, pady=(2, 12))

        # Keep the header and action buttons visible while the picker body scrolls.
        # Saving a favorite changes the body's height; a scrollable body prevents it
        # from growing over the footer on scaled or smaller displays.
        content = ctk.CTkScrollableFrame(
            popup, width=width + 2, height=body_height, corner_radius=0,
            fg_color="transparent", scrollbar_button_color=self.PILL,
            scrollbar_button_hover_color=self.PILL_HOVER,
        )
        content.pack(fill="both", expand=True, padx=16, pady=12)
        summary = ctk.CTkFrame(content, fg_color=self.SURFACE, corner_radius=10,
                               border_width=1, border_color=self.BORDER, height=72)
        summary.pack(fill="x", pady=(0, 10))
        summary.pack_propagate(False)
        preview = ctk.CTkFrame(summary, width=70, fg_color=selected, corner_radius=9)
        preview.pack(side="left", fill="y", padx=(2, 10), pady=2)
        preview.pack_propagate(False)
        entry_group = ctk.CTkFrame(summary, fg_color="transparent", corner_radius=0)
        entry_group.pack(side="left", fill="both", expand=True, pady=7)
        ctk.CTkLabel(entry_group, text="Selected color", text_color=self.MUTED,
                     font=("Segoe UI", 10)).pack(anchor="w")
        color_var = tk.StringVar(master=popup, value=selected)
        entry = ctk.CTkEntry(entry_group, textvariable=color_var, width=145, height=27,
                             fg_color=self.PILL, border_color=self.BORDER,
                             text_color=self.TEXT, font=("Consolas", 13))
        entry.pack(anchor="w", pady=(2, 0))
        warning = ctk.CTkLabel(entry_group, text="", text_color="#F87171",
                       font=("Segoe UI", 10))
        warning.pack(anchor="w", pady=(1, 0))

        picker_card = ctk.CTkFrame(content, fg_color=self.SURFACE, corner_radius=10,
                                   border_width=1, border_color=self.BORDER)
        picker_card.pack(fill="x", pady=(0, 10))
        self.hue_label = tk.Label(picker_card, bd=0, highlightthickness=0,
                                  cursor="hand2", padx=0, pady=0)
        self.hue_label.pack(padx=10, pady=(10, 7))
        self.sv_label = tk.Label(picker_card, bd=0, highlightthickness=0,
                                 cursor="crosshair", padx=0, pady=0)
        self.sv_label.pack(padx=10, pady=(0, 10))

        self._hue_base_img = Image.new("RGB", (width, hue_height))
        hue_row = [tuple(round(channel * 255) for channel in colorsys.hsv_to_rgb(
            x / (width - 1), 1, 1)) for x in range(width)]
        self._hue_base_img.putdata(hue_row * hue_height)
        shade_column = Image.new("L", (1, square_height))
        shade_column.putdata([round(255 * y / (square_height - 1))
                              for y in range(square_height)])
        shade_mask = shade_column.resize((width, square_height), Image.Resampling.NEAREST)

        footer = ctk.CTkFrame(popup, fg_color=self.SURFACE, corner_radius=0, height=58)
        footer.pack(side="bottom", fill="x")
        footer.pack_propagate(False)
        footer_buttons = ctk.CTkFrame(footer, fg_color="transparent", corner_radius=0)
        footer_buttons.pack(fill="both", expand=True, padx=16, pady=9)
        footer_buttons.grid_columnconfigure((0, 1), weight=1, uniform="picker-footer")
        favorite_row = ctk.CTkFrame(content, fg_color=self.SURFACE, corner_radius=10,
                                    border_width=1, border_color=self.BORDER)
        favorite_row.pack(fill="x", pady=(0, 8))
        feedback = ctk.CTkLabel(content, text="", text_color=self.MUTED,
                                font=("Segoe UI", 10))
        feedback.pack(anchor="e")
        selected_channels = tuple(int(selected[i:i + 2], 16) / 255 for i in (1, 3, 5))
        hue, saturation, brightness = colorsys.rgb_to_hsv(*selected_channels)
        syncing = False

        def clamp(value, lower, upper):
            return max(lower, min(upper, value))

        def render_sv_selector():
            x = int(round(saturation * (width - 1)))
            y = int(round((1 - brightness) * (square_height - 1)))
            frame = self._sv_base_img.copy()
            draw = ImageDraw.Draw(frame)
            draw.ellipse((x - 9, y - 9, x + 9, y + 9), outline="#000000", width=3)
            draw.ellipse((x - 6, y - 6, x + 6, y + 6), outline="#FFFFFF", width=2)
            self._sv_photo = ImageTk.PhotoImage(frame)
            self.sv_label.configure(image=self._sv_photo)

        def render_hue_selector():
            x = int(round(hue * (width - 1)))
            frame = self._hue_base_img.copy()
            draw = ImageDraw.Draw(frame)
            draw.rectangle((x - 3, 0, x + 3, hue_height - 1), fill="#111318")
            draw.rectangle((x - 1, 2, x + 1, hue_height - 3), fill="#FFFFFF")
            self._hue_photo = ImageTk.PhotoImage(frame)
            self.hue_label.configure(image=self._hue_photo)

        def rebuild_sv_base():
            red, green, blue = (round(value * 255) for value in colorsys.hsv_to_rgb(hue, 1, 1))
            base_row = [(
                round(255 + (red - 255) * x / (width - 1)),
                round(255 + (green - 255) * x / (width - 1)),
                round(255 + (blue - 255) * x / (width - 1)),
            ) for x in range(width)]
            base = Image.new("RGB", (width, 1))
            base.putdata(base_row)
            image = base.resize((width, square_height), Image.Resampling.NEAREST)
            self._sv_base_img = Image.composite(
                Image.new("RGB", image.size, "#000000"), image, shade_mask)

        def set_from_hsv():
            nonlocal syncing
            rgb = colorsys.hsv_to_rgb(hue, saturation, brightness)
            value = "#%02X%02X%02X" % tuple(round(part * 255) for part in rgb)
            syncing = True
            color_var.set(value)
            syncing = False
            preview.configure(fg_color=value)
            use_color_button.configure(fg_color=value)
            warning.configure(text="")
            render_sv_selector()

        def sync_hex(*_):
            nonlocal hue, saturation, brightness
            if syncing:
                return
            value = color_var.get().strip().upper()
            if not self._valid_hex(value):
                warning.configure(text="Use #RRGGBB")
                return
            red, green, blue = (int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))
            new_hue, saturation, brightness = colorsys.rgb_to_hsv(red, green, blue)
            changed_hue = new_hue != hue
            hue = new_hue
            render_hue_selector()
            preview.configure(fg_color=value)
            use_color_button.configure(fg_color=value)
            warning.configure(text="")
            if changed_hue:
                rebuild_sv_base()
            render_sv_selector()

        def select_hue(event):
            nonlocal hue
            new_hue = clamp(event.x, 0, width - 1) / (width - 1)
            changed_hue = new_hue != hue
            hue = new_hue
            render_hue_selector()
            if changed_hue:
                rebuild_sv_base()
            set_from_hsv()

        def select_square(event):
            nonlocal saturation, brightness
            saturation = clamp(event.x, 0, width - 1) / (width - 1)
            brightness = 1 - clamp(event.y, 0, square_height - 1) / (square_height - 1)
            set_from_hsv()

        def draw_favorites():
            for child in favorite_inner.winfo_children():
                child.destroy()
            if colors:
                clear_favorites_button.pack(side="right")
                favorites_hint.pack(anchor="w", padx=3, pady=(2, 0))
            else:
                clear_favorites_button.pack_forget()
                favorites_hint.pack_forget()
            if not colors:
                ctk.CTkLabel(favorite_inner, text="Saved colors appear here.",
                             text_color=self.MUTED, font=("Segoe UI", 10)).pack(
                                 anchor="w", padx=3, pady=2)
                return
            for index, value in enumerate(colors):
                tile_container = ctk.CTkFrame(
                    favorite_inner, width=42, height=42, corner_radius=8,
                    fg_color="transparent")
                tile_container.grid(row=index // 8, column=index % 8, padx=1, pady=1)
                tile_container.grid_propagate(False)
                tile = ctk.CTkFrame(
                    tile_container, width=36, height=36, corner_radius=8,
                    fg_color=value, border_width=1, border_color="#2E3442")
                tile.place(relx=0.5, rely=0.5, anchor="center")
                remove_badge = ctk.CTkLabel(
                    tile, text="×", width=16, height=16, corner_radius=8,
                    fg_color="#111318", text_color="#D1D5DB",
                    font=("Segoe UI", 10, "bold"), cursor="hand2", padx=0, pady=0)
                remove_badge.place(relx=1.0, rely=0.0, anchor="ne")
                remove_badge.place_forget()
                pending_hide = {"id": None}

                def show_badge(_event, badge=remove_badge, hide_state=pending_hide):
                    if hide_state["id"] is not None:
                        try:
                            popup.after_cancel(hide_state["id"])
                        except tk.TclError:
                            pass
                        hide_state["id"] = None
                    badge.place(relx=1.0, rely=0.0, anchor="ne")

                def hide_badge(_event, container=tile_container, swatch=tile,
                               badge=remove_badge, hide_state=pending_hide):
                    def hide_if_outside():
                        pointer_x, pointer_y = popup.winfo_pointerxy()
                        under_pointer = popup.winfo_containing(pointer_x, pointer_y)
                        inside_tile = False
                        while under_pointer is not None:
                            if under_pointer in (container, swatch, badge):
                                inside_tile = True
                                break
                            parent_name = under_pointer.winfo_parent()
                            if not parent_name:
                                break
                            try:
                                under_pointer = under_pointer.nametowidget(parent_name)
                            except (KeyError, tk.TclError):
                                break
                        if not inside_tile:
                            try:
                                if badge.winfo_exists():
                                    badge.place_forget()
                            except tk.TclError:
                                pass
                        hide_state["id"] = None
                    hide_state["id"] = popup.after(70, hide_if_outside)

                def apply_saved_color(_event=None, color=value):
                    color_var.set(color)

                def highlight_badge(_event, badge=remove_badge):
                    badge.configure(fg_color="#EF4444", text_color="#FFFFFF")

                def restore_badge(_event, badge=remove_badge):
                    badge.configure(fg_color="#111318", text_color="#D1D5DB")

                def remove_this_favorite(_event=None, color=value):
                    remove_favorite(color)

                tile_container.bind("<Enter>", show_badge)
                tile_container.bind("<Leave>", hide_badge)
                tile.bind("<Enter>", show_badge)
                tile.bind("<Leave>", hide_badge)
                remove_badge.bind("<Enter>", highlight_badge)
                remove_badge.bind("<Leave>", restore_badge)
                remove_badge.bind("<Button-1>", remove_this_favorite)
                tile.bind("<Button-1>", apply_saved_color)
                tile.bind("<Button-3>", remove_this_favorite)
                tile_container.bind("<Button-1>", apply_saved_color)
                tile_container.bind("<Button-3>", remove_this_favorite)

        def remove_favorite(value):
            while value in colors:
                colors.remove(value)
            self.cb["save_favorites"](colors)
            draw_favorites()

        def clear_favorites():
            colors.clear()
            self.cb["save_favorites"](colors)
            draw_favorites()

        def save_favorite():
            value = color_var.get().strip().upper()
            if not self._valid_hex(value):
                warning.configure(text="Use #RRGGBB")
            elif value in colors:
                feedback.configure(text="Already saved")
            else:
                colors.insert(0, value)
                del colors[16:]
                self.cb["save_favorites"](colors)
                draw_favorites()
                feedback.configure(text="Saved")

        def close_picker():
            popup.destroy()

        def apply_color():
            value = color_var.get().strip().upper()
            if not self._valid_hex(value):
                warning.configure(text="Use #RRGGBB")
                entry.focus_set()
                return
            if callback:
                callback(value)
            close_picker()

        rebuild_sv_base()
        color_var.trace_add("write", sync_hex)
        self.hue_label.bind("<Button-1>", select_hue)
        self.hue_label.bind("<B1-Motion>", select_hue)
        self.sv_label.bind("<Button-1>", select_square)
        self.sv_label.bind("<B1-Motion>", select_square)
        popup.bind("<Return>", lambda _event: apply_color())
        popup.bind("<Escape>", lambda _event: close_picker())
        popup.protocol("WM_DELETE_WINDOW", close_picker)
        ctk.CTkButton(summary, text="Save favorite", width=112, height=34, corner_radius=8,
                      fg_color=self.PILL, hover_color=self.PILL_HOVER, text_color=self.BODY,
                      font=("Segoe UI", 11), command=save_favorite).pack(
                          side="right", padx=12, pady=18)
        favorite_header = ctk.CTkFrame(favorite_row, fg_color="transparent", corner_radius=0)
        favorite_header.pack(fill="x", padx=9, pady=(6, 0))
        ctk.CTkLabel(favorite_header, text="Saved colors", text_color=self.TEXT,
                     font=("Segoe UI", 11, "bold")).pack(side="left")
        clear_favorites_button = ctk.CTkButton(
            favorite_header, text="Clear all", width=58, height=22, corner_radius=6,
            fg_color="transparent", hover_color="#EF4444", text_color="#9CA3AF",
            font=("Segoe UI", 10), command=clear_favorites)
        favorite_inner = ctk.CTkFrame(favorite_row, fg_color="transparent", corner_radius=0)
        favorite_inner.pack(fill="x", padx=7, pady=(1, 6))
        favorites_hint = ctk.CTkLabel(
            favorite_row, text="Left-click a color to apply  ·  Right-click to remove",
            text_color="#6B7280", font=("Segoe UI", 10.5))
        use_color_button = ctk.CTkButton(
            footer_buttons, text="Use this color", height=34, corner_radius=8,
            fg_color=selected, hover_color="#405BD4", text_color="#FFFFFF",
            font=("Segoe UI", 11, "bold"), command=apply_color,
        )
        use_color_button.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        ctk.CTkButton(footer_buttons, text="Cancel", height=34, corner_radius=8,
                      fg_color=self.PILL, hover_color=self.PILL_HOVER,
                      text_color=self.BODY, font=("Segoe UI", 11),
                      command=close_picker).grid(row=0, column=1, padx=(5, 0), sticky="ew")
        draw_favorites()
        sync_hex()
        entry.focus_set()
        self._fit_window_to_work_area(popup, minimum_width=min(500, work_width))
        self._dark_titlebar(popup)

    @staticmethod
    def _valid_hex(value):
        if not isinstance(value, str) or len(value) != 7 or not value.startswith("#"):
            return False
        try:
            int(value[1:], 16)
            return True
        except ValueError:
            return False

    @staticmethod
    def _contrast(hex_color):
        red, green, blue = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
        return "#111318" if red * 0.299 + green * 0.587 + blue * 0.114 > 168 else "#FFFFFF"
