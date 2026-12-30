import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont, messagebox, ttk
from typing import Callable

from PIL import Image, ImageChops, ImageTk

from bonsai_app.image_processing import paint_round_brush

CONTENT_BG = "#ffffff"
TOOLBAR_BG = "#f7f9fb"
CANVAS_BG = "#e6eaee"
BORDER_COLOR = "#d5dbe1"
TEXT_COLOR = "#2f3a45"
MUTED_TEXT = "#5b6773"


class MaskEditor(ttk.Frame):
    def __init__(
        self,
        parent: tk.Misc,
        source_path: str | Path,
        on_cutout: Callable[[Image.Image], None],
    ) -> None:
        super().__init__(parent, style="Editor.TFrame")
        self._configure_styles()
        self.source_path = Path(source_path)
        self.on_cutout = on_cutout

        with Image.open(self.source_path) as image:
            self.source = image.convert("RGBA")
        self.mask = Image.new("L", self.source.size, 0)
        self.zoom = 1.0
        self.brush_cursor_point: tuple[float, float] | None = None

        toolbar = ttk.Frame(self, style="EditorToolbar.TFrame", padding=(10, 8, 10, 6))
        toolbar.pack(fill="x")

        mode_row = ttk.Frame(toolbar, style="EditorToolbar.TFrame")
        mode_row.pack(fill="x")
        ttk.Label(mode_row, text="Chế độ:", style="Editor.TLabel").pack(
            side="left", padx=(0, 8)
        )
        self.mode = tk.StringVar(value="keep")
        ttk.Radiobutton(
            mode_row,
            text="✏ Giữ thân",
            variable=self.mode,
            value="keep",
            command=self.update_cursor,
            style="Editor.TRadiobutton",
        ).pack(side="left")
        ttk.Radiobutton(
            mode_row,
            text="⌫ Sửa vùng đã tô",
            variable=self.mode,
            value="erase",
            command=self.update_cursor,
            style="Editor.TRadiobutton",
        ).pack(side="left", padx=(10, 0))
        ttk.Separator(
            mode_row, orient="vertical", style="Editor.TSeparator"
        ).pack(side="left", fill="y", padx=10, pady=2)
        ttk.Label(mode_row, text="Cọ (px):", style="Editor.TLabel").pack(
            side="left", padx=(0, 6)
        )
        self.brush_size = tk.IntVar(value=32)
        self.brush_size_control = ttk.Spinbox(
            mode_row,
            from_=4,
            to=120,
            width=5,
            textvariable=self.brush_size,
            style="Editor.TSpinbox",
        )
        self.brush_size_control.pack(side="left")
        self.brush_size.trace_add("write", self.on_brush_size_changed)
        ttk.Button(
            mode_row,
            text="↺ Làm lại",
            command=self.clear_mask,
            style="Editor.TButton",
        ).pack(side="right")

        zoom_row = ttk.Frame(toolbar, style="EditorToolbar.TFrame")
        zoom_row.pack(fill="x", pady=(8, 0))
        ttk.Label(zoom_row, text="Thu phóng:", style="Editor.TLabel").pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(
            zoom_row,
            text="⊖ Zoom",
            command=lambda: self.zoom_by(0.8),
            style="Editor.TButton",
        ).pack(side="left")
        ttk.Button(
            zoom_row,
            text="⊕ Zoom",
            command=lambda: self.zoom_by(1.25),
            style="Editor.TButton",
        ).pack(side="left", padx=(6, 0))
        ttk.Button(
            zoom_row,
            text="⛶ Vừa khung",
            command=self.reset_zoom,
            style="Editor.TButton",
        ).pack(side="left", padx=(6, 0))
        self.zoom_label = ttk.Label(
            zoom_row, text="100%", style="Editor.TLabel", width=6, anchor="w"
        )
        self.zoom_label.pack(side="left", padx=(10, 0))
        ttk.Separator(self, orient="horizontal", style="Editor.TSeparator").pack(
            fill="x"
        )

        self.set_display_image()
        canvas_frame = ttk.Frame(self, style="Editor.TFrame")
        canvas_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        canvas_frame.rowconfigure(0, weight=1)
        canvas_frame.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            canvas_frame,
            width=min(self.display_image.width, 900),
            height=min(self.display_image.height, 650),
            background=CANVAS_BG,
            borderwidth=0,
            highlightthickness=0,
            cursor="crosshair",
        )
        self.horizontal_scrollbar = ttk.Scrollbar(
            canvas_frame,
            orient="horizontal",
            command=self.canvas.xview,
            style="Editor.Horizontal.TScrollbar",
        )
        self.vertical_scrollbar = ttk.Scrollbar(
            canvas_frame,
            orient="vertical",
            command=self.canvas.yview,
            style="Editor.Vertical.TScrollbar",
        )
        self.canvas.configure(
            xscrollcommand=self.horizontal_scrollbar.set,
            yscrollcommand=self.vertical_scrollbar.set,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        self.horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        self.photo = None
        self.image_item = self.canvas.create_image(0, 0, anchor="nw")
        self.brush_outline_black = self.canvas.create_oval(
            0, 0, 0, 0, outline="black", width=4, state="hidden"
        )
        self.brush_outline_white = self.canvas.create_oval(
            0, 0, 0, 0, outline="white", width=2, state="hidden"
        )
        self.previous_point: tuple[float, float] | None = None
        self.canvas.bind("<Button-1>", self.begin_stroke)
        self.canvas.bind("<B1-Motion>", self.continue_stroke)
        self.canvas.bind("<ButtonRelease-1>", self.end_stroke)
        self.canvas.bind("<Motion>", self.update_brush_cursor)
        self.canvas.bind("<Leave>", self.hide_brush_cursor)
        self.update_canvas_image_size()

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        family = tkfont.nametofont("TkDefaultFont").actual("family")
        self.ui_font = tkfont.Font(self, family=family, size=10)
        base_font = (family, 10)

        style.configure("Editor.TFrame", background=CONTENT_BG)
        style.configure("EditorToolbar.TFrame", background=TOOLBAR_BG)
        style.configure(
            "Editor.TLabel",
            background=TOOLBAR_BG,
            foreground=TEXT_COLOR,
            font=base_font,
        )
        style.configure(
            "Editor.TRadiobutton",
            background=TOOLBAR_BG,
            foreground=TEXT_COLOR,
            font=base_font,
            padding=(2, 2),
            focuscolor=TOOLBAR_BG,
        )
        style.map(
            "Editor.TRadiobutton",
            background=[("active", TOOLBAR_BG)],
            foreground=[("disabled", MUTED_TEXT)],
        )
        style.configure("Editor.TSeparator", background=BORDER_COLOR)
        style.configure(
            "Editor.TSpinbox",
            fieldbackground="#ffffff",
            background="#ffffff",
            foreground=TEXT_COLOR,
            bordercolor=BORDER_COLOR,
            lightcolor="#ffffff",
            darkcolor="#ffffff",
            arrowcolor=TEXT_COLOR,
            padding=(4, 3),
            font=base_font,
        )
        style.map(
            "Editor.TSpinbox",
            bordercolor=[("focus", "#9fb6c9")],
            fieldbackground=[("disabled", "#eef1f4")],
        )
        style.configure(
            "Editor.TButton",
            font=base_font,
            padding=(10, 5),
            background="#ffffff",
            foreground=TEXT_COLOR,
            bordercolor=BORDER_COLOR,
            lightcolor="#ffffff",
            darkcolor="#e8ecef",
            relief="solid",
            borderwidth=1,
            focuscolor="#9fb6c9",
        )
        style.map(
            "Editor.TButton",
            background=[("pressed", "#e2e7ec"), ("active", "#eef2f5")],
            bordercolor=[("focus", "#9fb6c9")],
        )
        for suffix in ("Vertical", "Horizontal"):
            style.configure(
                f"Editor.{suffix}.TScrollbar",
                background="#c7d0d9",
                troughcolor="#eef1f4",
                bordercolor="#eef1f4",
                lightcolor="#c7d0d9",
                darkcolor="#c7d0d9",
                arrowcolor=MUTED_TEXT,
                relief="flat",
            )
            style.map(
                f"Editor.{suffix}.TScrollbar",
                background=[("active", "#b3bec9"), ("pressed", "#9fabb7")],
            )

    def set_display_image(self) -> None:
        fit_image = self.source.copy()
        fit_image.thumbnail((900, 650), Image.Resampling.LANCZOS)
        width = max(1, round(fit_image.width * self.zoom))
        height = max(1, round(fit_image.height * self.zoom))
        self.display_image = self.source.resize(
            (width, height), Image.Resampling.LANCZOS
        )
        self.scale_x = self.source.width / self.display_image.width
        self.scale_y = self.source.height / self.display_image.height

    def canvas_point(self, event: tk.Event) -> tuple[float, float]:
        return self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)

    def begin_stroke(self, event: tk.Event) -> None:
        x, y = self.canvas_point(event)
        self.previous_point = (x, y)
        self.paint_to(x, y, x, y)

    def continue_stroke(self, event: tk.Event) -> None:
        if self.previous_point is None:
            return
        x, y = self.canvas_point(event)
        self.paint_to(*self.previous_point, x, y)
        self.previous_point = (x, y)

    def end_stroke(self, _event: tk.Event) -> None:
        self.previous_point = None

    def update_cursor(self) -> None:
        if hasattr(self, "canvas"):
            self.canvas.configure(cursor="crosshair")
            self.refresh_brush_cursor()

    def on_brush_size_changed(self, *_args: str) -> None:
        self.refresh_brush_cursor()

    def update_brush_cursor(self, event: tk.Event) -> None:
        x, y = self.canvas_point(event)
        if not (0 <= x <= self.display_image.width and 0 <= y <= self.display_image.height):
            self.hide_brush_cursor()
            return
        self.brush_cursor_point = (event.x, event.y)
        self.position_brush_cursor(x, y)

    def refresh_brush_cursor(self) -> None:
        if self.brush_cursor_point is None:
            return
        viewport_x, viewport_y = self.brush_cursor_point
        x = self.canvas.canvasx(viewport_x)
        y = self.canvas.canvasy(viewport_y)
        if 0 <= x <= self.display_image.width and 0 <= y <= self.display_image.height:
            self.position_brush_cursor(x, y)
        else:
            self.hide_brush_cursor()

    def position_brush_cursor(self, x: float, y: float) -> None:
        try:
            diameter = max(1, int(self.brush_size.get()))
        except (tk.TclError, ValueError):
            diameter = 32
        radius_x = diameter / self.scale_x / 2
        radius_y = diameter / self.scale_y / 2
        bounds = (x - radius_x, y - radius_y, x + radius_x, y + radius_y)
        self.canvas.coords(self.brush_outline_black, *bounds)
        self.canvas.coords(self.brush_outline_white, *bounds)
        self.canvas.itemconfigure(self.brush_outline_black, state="normal")
        self.canvas.itemconfigure(self.brush_outline_white, state="normal")

    def hide_brush_cursor(self, _event: tk.Event | None = None) -> None:
        if hasattr(self, "brush_outline_black"):
            self.canvas.itemconfigure(self.brush_outline_black, state="hidden")
            self.canvas.itemconfigure(self.brush_outline_white, state="hidden")
        self.brush_cursor_point = None

    def zoom_by(self, factor: float) -> None:
        new_zoom = min(4.0, max(0.25, self.zoom * factor))
        if new_zoom == self.zoom:
            return

        center_x = self.canvas.canvasx(self.canvas.winfo_width() / 2)
        center_y = self.canvas.canvasy(self.canvas.winfo_height() / 2)
        center_x_ratio = center_x / self.display_image.width
        center_y_ratio = center_y / self.display_image.height

        self.zoom = new_zoom
        self.set_display_image()
        self.update_canvas_image_size()

        self.canvas.update_idletasks()
        visible_width = max(1, self.canvas.winfo_width())
        visible_height = max(1, self.canvas.winfo_height())
        self.canvas.xview_moveto(
            min(
                1,
                max(
                    0,
                    center_x_ratio
                    - visible_width / (2 * self.display_image.width),
                ),
            )
        )
        self.canvas.yview_moveto(
            min(
                1,
                max(
                    0,
                    center_y_ratio
                    - visible_height / (2 * self.display_image.height),
                ),
            )
        )
        self.zoom_label.configure(text=f"{round(self.zoom * 100)}%")
        self.refresh_brush_cursor()

    def reset_zoom(self) -> None:
        if self.zoom != 1.0:
            self.zoom_by(1 / self.zoom)
        else:
            self.canvas.xview_moveto(0)
            self.canvas.yview_moveto(0)

    def update_canvas_image_size(self) -> None:
        self.canvas.configure(
            scrollregion=(0, 0, self.display_image.width, self.display_image.height)
        )
        self.refresh_preview()

    def paint_to(self, x1: float, y1: float, x2: float, y2: float) -> None:
        try:
            diameter = max(1, int(self.brush_size.get()))
        except (tk.TclError, ValueError):
            diameter = 32
        color = 255 if self.mode.get() == "keep" else 0
        paint_round_brush(
            self.mask,
            (x1 * self.scale_x, y1 * self.scale_y),
            (x2 * self.scale_x, y2 * self.scale_y),
            diameter,
            color,
        )
        self.refresh_preview()

    def refresh_preview(self) -> None:
        preview = self.display_image.copy()
        display_mask = self.mask.resize(
            self.display_image.size, Image.Resampling.NEAREST
        )
        tint = Image.new("RGBA", preview.size, (35, 205, 95, 105))
        tint.putalpha(display_mask.point(lambda value: value * 105 // 255))
        preview.alpha_composite(tint)
        self.photo = ImageTk.PhotoImage(preview)
        self.canvas.itemconfigure(self.image_item, image=self.photo)
        if hasattr(self, "brush_outline_black"):
            self.canvas.tag_raise(self.brush_outline_black)
            self.canvas.tag_raise(self.brush_outline_white)

    def clear_mask(self) -> None:
        self.mask = Image.new("L", self.source.size, 0)
        self.refresh_preview()

    def save_cutout(self) -> None:
        if self.mask.getbbox() is None:
            messagebox.showwarning(
                "Chưa có vùng thân",
                "Hãy tô lên thân chính trước khi tách phôi.",
                parent=self,
            )
            return
        cutout = self.source.convert("RGBA")
        alpha = self.mask.convert("L")
        if cutout.size != alpha.size:
            messagebox.showerror(
                "Không thể tách phôi",
                f"Kích thước mặt nạ {alpha.size} không khớp ảnh nguồn {cutout.size}.",
                parent=self,
            )
            return
        original_alpha = cutout.getchannel("A")
        cutout.putalpha(ImageChops.multiply(original_alpha, alpha))
        self.on_cutout(cutout)

    extract_cutout = save_cutout
