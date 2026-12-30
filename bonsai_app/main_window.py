import sys
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk

from PIL import Image, ImageTk

from bonsai_app.mask_editor import MaskEditor

ROOT_BG = "#f3f5f7"
CONTENT_BG = "#ffffff"
GUIDE_BG = "#eef1f4"
FOOTER_BG = "#e9edf1"
BORDER_COLOR = "#d5dbe1"
TEXT_COLOR = "#2f3a45"
MUTED_TEXT = "#5b6773"
FANPAGE_URL = "https://www.facebook.com/bonsai369"
FANPAGE_COLOR = "#c62828"
GUIDE_MIN_WIDTH = 280
GUIDE_MAX_WIDTH = 360
LOGO_MAX_SIZE = (64, 64)
COMPACT_LOGO_MAX_SIZE = (44, 44)
COMPACT_HEIGHT = 700
REQUIRED_ASSETS = ("icon.ico", "logo.png")
# Xuống dòng chủ động trước URL để dòng chứa URL không bị bẻ gãy.
INVITE_TEXT = f"🌿 Hãy ghé thăm fanpage của chúng tôi!\n👉 {FANPAGE_URL}"


def _project_asset_path(filename: str) -> Path | None:
    """Tìm asset trong bundle PyInstaller (sys._MEIPASS) hoặc cạnh exe/project."""
    candidates: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / filename)
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / filename)
    candidates.append(Path(__file__).resolve().parent.parent / filename)

    seen: set[Path] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        try:
            if candidate.is_file() and candidate.stat().st_size > 0:
                return candidate
        except OSError:
            continue
    return None


class BonsaiApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Bonsai Studio")
        self.root.geometry("1120x820")
        self.root.minsize(900, 640)
        self.asset_paths = self._check_assets()
        self._set_window_icon()
        self.source_path: Path | None = None
        self.cutout_image: Image.Image | None = None
        self.preview: Image.Image | None = None
        self.preview_photo: ImageTk.PhotoImage | None = None
        self.logo_photo: ImageTk.PhotoImage | None = None
        self._logo_image: Image.Image | None = None
        self._compact_layout: bool | None = None
        self._step_pady = 14
        self._invite_pady = 18
        self.mask_editor: MaskEditor | None = None

        self._configure_styles()
        self._build_ui()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def _check_assets(self) -> dict[str, Path | None]:
        assets = {name: _project_asset_path(name) for name in REQUIRED_ASSETS}
        self.missing_assets = [name for name, path in assets.items() if path is None]
        if self.missing_assets:
            stream = sys.stderr or sys.stdout
            if stream is not None:
                try:
                    print(
                        "Bonsai Studio: thiếu asset: "
                        + ", ".join(self.missing_assets),
                        file=stream,
                    )
                except OSError:
                    pass
        return assets

    def _set_window_icon(self) -> None:
        icon_path = self.asset_paths.get("icon.ico")
        if icon_path is None:
            return
        try:
            self.root.iconbitmap(str(icon_path))
        except (OSError, tk.TclError):
            pass

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        family = tkfont.nametofont("TkDefaultFont").actual("family")
        self.ui_font = tkfont.Font(self.root, family=family, size=10)
        self.ui_bold_font = tkfont.Font(
            self.root, family=family, size=10, weight="bold"
        )
        self.guide_font = tkfont.Font(self.root, family=family, size=11)
        self.guide_title_font = tkfont.Font(
            self.root, family=family, size=11, weight="bold"
        )
        self.title_font = tkfont.Font(
            self.root, family=family, size=13, weight="bold"
        )
        self.placeholder_font = tkfont.Font(self.root, family=family, size=12)
        self.status_font = tkfont.Font(self.root, family=family, size=10)
        self.brand_font = tkfont.Font(
            self.root, family=family, size=12, weight="bold"
        )
        self.invite_font = tkfont.Font(
            self.root, family=family, size=9, weight="bold", underline=True
        )

        self.root.configure(background=ROOT_BG)

        style.configure("App.TFrame", background=ROOT_BG)
        style.configure("Action.TFrame", background=ROOT_BG)
        style.configure("Brand.TFrame", background=ROOT_BG)
        style.configure("Footer.TFrame", background=FOOTER_BG)
        style.configure(
            "Content.TFrame",
            background=CONTENT_BG,
            relief="solid",
            borderwidth=1,
            bordercolor=BORDER_COLOR,
            lightcolor=CONTENT_BG,
            darkcolor=CONTENT_BG,
        )
        style.configure(
            "Title.TLabel",
            background=ROOT_BG,
            foreground="#3b4a59",
            font=self.title_font,
        )
        style.configure(
            "Placeholder.TLabel",
            background=CONTENT_BG,
            foreground=MUTED_TEXT,
            font=self.placeholder_font,
            anchor="center",
            justify="center",
        )
        style.configure(
            "Guide.TLabelframe",
            background=GUIDE_BG,
            relief="solid",
            borderwidth=1,
            bordercolor=BORDER_COLOR,
            lightcolor=GUIDE_BG,
            darkcolor=GUIDE_BG,
        )
        style.configure(
            "Guide.TLabelframe.Label",
            background=GUIDE_BG,
            foreground=TEXT_COLOR,
            font=self.guide_title_font,
        )
        style.configure(
            "Guide.TLabel",
            background=GUIDE_BG,
            foreground=TEXT_COLOR,
            font=self.guide_font,
        )
        style.configure(
            "GuideInvite.TLabel",
            background=GUIDE_BG,
            foreground=FANPAGE_COLOR,
            font=self.invite_font,
        )
        style.configure(
            "Brand.TLabel",
            background=ROOT_BG,
            foreground=TEXT_COLOR,
            font=self.brand_font,
        )
        style.configure(
            "Status.TLabel",
            background=FOOTER_BG,
            foreground=MUTED_TEXT,
            font=self.status_font,
        )
        style.configure(
            "StatusHint.TLabel",
            background=FOOTER_BG,
            foreground="#7a8794",
            font=self.status_font,
        )
        style.configure(
            "Toolbar.TButton",
            font=self.ui_font,
            padding=(12, 7),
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
            "Toolbar.TButton",
            background=[("pressed", "#e2e7ec"), ("active", "#eef2f5")],
            bordercolor=[("focus", "#9fb6c9")],
        )
        style.configure(
            "Primary.TButton",
            font=self.ui_bold_font,
            padding=(12, 7),
            background="#e1ebf5",
            foreground=TEXT_COLOR,
            bordercolor="#b9cbdc",
            lightcolor="#eef4fa",
            darkcolor="#cfdeec",
            relief="solid",
            borderwidth=1,
            focuscolor="#8fa9c0",
        )
        style.map(
            "Primary.TButton",
            background=[("pressed", "#cddcec"), ("active", "#d6e5f3")],
            bordercolor=[("focus", "#8fa9c0")],
        )

    def _load_logo(self) -> ImageTk.PhotoImage | None:
        logo_path = self.asset_paths.get("logo.png")
        if logo_path is None:
            return None
        try:
            with Image.open(logo_path) as image:
                self._logo_image = image.convert("RGBA").copy()
        except Exception:
            self._logo_image = None
            return None
        logo = self._logo_image.copy()
        logo.thumbnail(LOGO_MAX_SIZE, Image.Resampling.LANCZOS)
        try:
            self.logo_photo = ImageTk.PhotoImage(logo, master=self.root)
        except tk.TclError:
            return None
        return self.logo_photo

    def _render_logo(self, max_size: tuple[int, int]) -> None:
        if self._logo_image is None or self.logo_label is None:
            return
        logo = self._logo_image.copy()
        logo.thumbnail(max_size, Image.Resampling.LANCZOS)
        try:
            self.logo_photo = ImageTk.PhotoImage(logo, master=self.root)
        except tk.TclError:
            return
        self.logo_label.configure(image=self.logo_photo)

    def _build_brand(self, parent: ttk.Frame) -> None:
        self.logo_label: tk.Label | None = None
        self.brand_name_label: ttk.Label | None = None
        self.logo_photo = self._load_logo()
        if self.logo_photo is not None:
            self.logo_label = tk.Label(
                parent,
                image=self.logo_photo,
                background=ROOT_BG,
                borderwidth=0,
                highlightthickness=0,
            )
            self.logo_label.pack(side="left")
        self.brand_name_label = ttk.Label(
            parent, text="Nhận Demo bonsai miễn phí", style="Brand.TLabel"
        )
        self.brand_name_label.pack(
            side="left", padx=(10 if self.logo_photo is not None else 0, 0)
        )

    def _build_ui(self) -> None:
        root_frame = ttk.Frame(self.root, padding=14, style="App.TFrame")
        root_frame.pack(fill="both", expand=True)
        root_frame.columnconfigure(0, weight=1, minsize=420)
        root_frame.columnconfigure(1, weight=0, minsize=GUIDE_MIN_WIDTH)
        root_frame.rowconfigure(0, weight=0)
        root_frame.rowconfigure(1, weight=0)
        root_frame.rowconfigure(2, weight=1)
        root_frame.rowconfigure(3, weight=0)
        root_frame.bind("<Configure>", self._on_root_resize)
        self.root_frame = root_frame

        action_row = ttk.Frame(root_frame, style="Action.TFrame")
        action_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        self.action_row = action_row
        self.source_button = ttk.Button(
            action_row,
            text="📂 Chọn ảnh",
            command=self.choose_source,
            style="Toolbar.TButton",
        )
        self.source_button.pack(side="left")
        self.extract_button = ttk.Button(
            action_row,
            text="✂ Tách phôi",
            command=self.extract_cutout,
            style="Primary.TButton",
        )
        self.extract_button.pack(side="left", padx=(8, 0))
        self.restart_button = ttk.Button(
            action_row,
            text="↺ Làm lại",
            command=self.restart_mask,
            style="Toolbar.TButton",
        )
        self.restart_button.pack(side="left", padx=(8, 0))
        self.save_button = ttk.Button(
            action_row,
            text="💾 Lưu",
            command=self.save_cutout,
            style="Primary.TButton",
        )
        self.save_button.pack(side="left", padx=(8, 0))

        self.content_frame = ttk.Frame(root_frame, style="Content.TFrame")
        self.content_frame.grid(row=1, column=0, rowspan=2, sticky="nsew")
        self.content_frame.rowconfigure(0, weight=1)
        self.content_frame.columnconfigure(0, weight=1)

        self.placeholder_label = ttk.Label(
            self.content_frame,
            text=(
                "Chọn ảnh phôi để bắt đầu.\n"
                "Nhấn 📂 Chọn ảnh ở thanh công cụ phía trên."
            ),
            style="Placeholder.TLabel",
            anchor="center",
        )
        self.placeholder_label.grid(row=0, column=0, sticky="nsew")

        self.preview_label = tk.Label(
            self.content_frame,
            background=CONTENT_BG,
            borderwidth=0,
            highlightthickness=0,
        )
        self.preview_label.grid(row=0, column=0, sticky="nsew")
        self.preview_label.grid_remove()

        self.brand_frame = ttk.Frame(root_frame, style="Brand.TFrame")
        self.brand_frame.grid(
            row=1, column=1, sticky="ew", padx=(12, 0), pady=(0, 8)
        )
        self._build_brand(self.brand_frame)

        self.guide_frame = ttk.LabelFrame(
            root_frame,
            text="Hướng dẫn",
            padding=(14, 12),
            style="Guide.TLabelframe",
        )
        self.guide_frame.grid(
            row=2, column=1, sticky="nsew", padx=(12, 0)
        )
        self.guide_frame.columnconfigure(0, weight=1)
        self.guide_frame.rowconfigure(4, weight=1)
        guide_steps = (
            "1. 📂 Chọn ảnh phôi cần tách.",
            "2. ✂ Tô vùng phôi muốn giữ bằng cọ “Giữ thân”. "
            "Dùng cọ nhỏ cho vùng cần chính xác; tô vượt thì chọn "
            "“Sửa vùng đã tô” hoặc “Làm lại”.",
            "3. Nhấn “Tách phôi” để xem trước ảnh tách thân.",
            "4. 💾 Lưu ảnh PNG trong suốt.",
        )
        self.guide_labels: list[ttk.Label] = []
        for index, step in enumerate(guide_steps):
            step_label = ttk.Label(
                self.guide_frame,
                text=step,
                style="Guide.TLabel",
                anchor="w",
                justify="left",
                wraplength=190,
            )
            step_label.grid(
                row=index,
                column=0,
                sticky="ew",
                pady=(0 if index == 0 else self._step_pady, 0),
            )
            self.guide_labels.append(step_label)
        self.guide_invite_label = ttk.Label(
            self.guide_frame,
            text=INVITE_TEXT,
            style="GuideInvite.TLabel",
            anchor="center",
            justify="center",
            cursor="hand2",
            wraplength=0,
        )
        self.guide_invite_label.grid(
            row=4, column=0, sticky="sew", pady=(self._invite_pady, 0)
        )
        self.guide_invite_label.bind("<Button-1>", self._open_fanpage)
        self.guide_frame.bind("<Configure>", self._on_guide_resize)

        footer = ttk.Frame(root_frame, style="Footer.TFrame", padding=(10, 6))
        footer.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        footer.columnconfigure(0, weight=1)
        self.footer_frame = footer
        self.status_var = tk.StringVar(value="Sẵn sàng")
        self.status_label = ttk.Label(
            footer,
            textvariable=self.status_var,
            style="Status.TLabel",
            anchor="w",
            justify="left",
        )
        self.status_label.grid(row=0, column=0, sticky="ew")
        ttk.Label(
            footer,
            text="PNG trong suốt • Xử lý cục bộ",
            style="StatusHint.TLabel",
        ).grid(row=0, column=1, sticky="e", padx=(12, 0))

    def _on_root_resize(self, event: tk.Event) -> None:
        guide_width = min(
            GUIDE_MAX_WIDTH, max(GUIDE_MIN_WIDTH, int(event.width * 0.22))
        )
        self.root_frame.columnconfigure(1, minsize=guide_width)
        root_height = self.root.winfo_height()
        height = min(event.height, root_height) if root_height > 1 else event.height
        if height > 1:
            self._apply_layout_density(height < COMPACT_HEIGHT)

    def _apply_layout_density(self, compact: bool) -> None:
        if self._compact_layout == compact:
            return
        self._compact_layout = compact
        if compact:
            self.root_frame.configure(padding=10)
            self.action_row.grid_configure(pady=(0, 6))
            self.brand_frame.grid_configure(pady=(0, 4))
            self.guide_frame.configure(padding=(10, 8))
            self.footer_frame.grid_configure(pady=(6, 0))
            self.footer_frame.configure(padding=(10, 4))
            self._step_pady = 6
            self._invite_pady = 8
            logo_size = COMPACT_LOGO_MAX_SIZE
        else:
            self.root_frame.configure(padding=14)
            self.action_row.grid_configure(pady=(0, 10))
            self.brand_frame.grid_configure(pady=(0, 8))
            self.guide_frame.configure(padding=(14, 12))
            self.footer_frame.grid_configure(pady=(10, 0))
            self.footer_frame.configure(padding=(10, 6))
            self._step_pady = 14
            self._invite_pady = 18
            logo_size = LOGO_MAX_SIZE
        for index, label in enumerate(self.guide_labels):
            label.grid_configure(pady=(0 if index == 0 else self._step_pady, 0))
        self.guide_invite_label.grid_configure(pady=(self._invite_pady, 0))
        self._render_logo(logo_size)

    def _on_guide_resize(self, event: tk.Event) -> None:
        wrap = max(150, event.width - 32)
        for label in self.guide_labels:
            label.configure(wraplength=wrap)
        # Lời mời không wrap để URL luôn nằm trọn trên một dòng.
        self.guide_invite_label.configure(wraplength=0)

    def _open_fanpage(self, event: tk.Event | None = None) -> str:
        webbrowser.open(FANPAGE_URL)
        return "break"

    def choose_source(self) -> None:
        selected = filedialog.askopenfilename(
            parent=self.root,
            title="Chọn ảnh phôi",
            filetypes=[
                ("Ảnh", "*.png *.jpg *.jpeg *.webp *.bmp"),
                ("Tất cả tệp", "*.*"),
            ],
        )
        if not selected:
            return
        source = Path(selected)
        try:
            with Image.open(source) as image:
                image.verify()
        except (OSError, ValueError) as exc:
            messagebox.showerror("Ảnh không hợp lệ", str(exc), parent=self.root)
            return
        self.source_path = source
        self._reset_cutout()
        self._set_editor(source)
        self.status_var.set("Đã chọn ảnh phôi. Hãy tô thân chính rồi bấm Tách phôi.")

    def _reset_cutout(self) -> None:
        self.cutout_image = None
        self.preview = None
        self.preview_photo = None
        self.preview_label.configure(image="")
        self.preview_label.grid_remove()

    def _close_editor(self) -> None:
        if self.mask_editor is not None:
            editor = self.mask_editor
            self.mask_editor = None
            if editor.winfo_exists():
                editor.destroy()

    def _set_editor(self, source: Path) -> None:
        self._close_editor()
        self.placeholder_label.grid_remove()
        self.preview_label.grid_remove()
        self.mask_editor = MaskEditor(
            self.content_frame,
            source,
            self.on_cutout,
        )
        self.mask_editor.grid(row=0, column=0, sticky="nsew")

    def extract_cutout(self) -> None:
        if self.mask_editor is None:
            if self.cutout_image is not None:
                self.status_var.set("Đã tách thân chính. Có thể lưu ảnh PNG.")
                return
            messagebox.showinfo(
                "Thiếu ảnh", "Hãy chọn ảnh phôi trước.", parent=self.root
            )
            return
        self.mask_editor.save_cutout()

    def restart_mask(self) -> None:
        if self.source_path is None:
            messagebox.showinfo(
                "Thiếu ảnh", "Hãy chọn ảnh phôi trước.", parent=self.root
            )
            return
        self._reset_cutout()
        if self.mask_editor is not None and self.mask_editor.winfo_exists():
            self.placeholder_label.grid_remove()
            self.preview_label.grid_remove()
            self.mask_editor.grid()
            self.mask_editor.clear_mask()
        else:
            self._set_editor(self.source_path)
        self.status_var.set(
            "Đã làm lại vùng tô. Hãy tô thân chính rồi bấm Tách phôi."
        )

    @staticmethod
    def _make_preview(
        cutout: Image.Image, max_size: tuple[int, int] = (900, 650)
    ) -> Image.Image:
        preview = cutout.copy()
        if preview.mode != "RGBA":
            preview = preview.convert("RGBA")
        preview.thumbnail(max_size, Image.Resampling.LANCZOS)
        background = Image.new("RGBA", preview.size, (255, 255, 255, 255))
        background.alpha_composite(preview)
        return background.convert("RGB")

    def on_cutout(self, cutout: Image.Image) -> None:
        self.cutout_image = cutout.copy()
        if self.cutout_image.mode != "RGBA":
            self.cutout_image = self.cutout_image.convert("RGBA")
        self.preview = self._make_preview(self.cutout_image)
        self.preview_photo = ImageTk.PhotoImage(self.preview)
        self._close_editor()
        self.placeholder_label.grid_remove()
        self.preview_label.configure(image=self.preview_photo)
        self.preview_label.grid()
        self.status_var.set("Đã tách thân chính. Có thể lưu ảnh PNG.")

    def save_cutout(self) -> None:
        if self.cutout_image is None:
            messagebox.showerror(
                "Chưa có ảnh",
                "Chưa có ảnh tách thân. Hãy tách thân chính trước khi lưu.",
                parent=self.root,
            )
            return
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Lưu ảnh tách thân",
            defaultextension=".png",
            filetypes=[("PNG", "*.png")],
        )
        if not path:
            return
        try:
            self.cutout_image.convert("RGBA").save(path, "PNG")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Không thể lưu ảnh", str(exc), parent=self.root)
            return
        self.status_var.set("Đã lưu ảnh.")

    def close(self) -> None:
        self.root.destroy()
