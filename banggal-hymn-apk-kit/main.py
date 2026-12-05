import os
import re
import json
import threading

from android import activity

from kivy.app import App
from kivy.clock import mainthread, Clock
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button

from jnius import autoclass, detach


# ------------------------------------------------
# 1. 한글 폰트 등록 (일반 + 굵은 글씨 실제 구분 적용)
# main.py 와 같은 폴더에 NanumGothic.ttf, NanumGothicBold.ttf 권장
# ------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def find_first_font(candidates):
    for path in candidates:
        full = path if os.path.isabs(path) else os.path.join(BASE_DIR, path)
        if os.path.exists(full):
            return full
    return None


REGULAR_FONT_PATH = find_first_font([
    "NanumGothic.ttf",
    "NanumGothic-Regular.ttf",
    "Pretendard-Regular.ttf",
    "NotoSansKR-Regular.otf",
    "/system/fonts/NotoSansCJK-Regular.ttc",
    "/system/fonts/NanumGothic.ttf",
])

BOLD_FONT_PATH = find_first_font([
    "NanumGothicBold.ttf",
    "NanumGothic-Bold.ttf",
    "NanumGothicExtraBold.ttf",
    "Pretendard-Bold.ttf",
    "NotoSansKR-Bold.otf",
    "/system/fonts/NotoSansCJK-Bold.ttc",
    "/system/fonts/NanumGothicBold.ttf",
    "/system/fonts/SamsungKorean-Bold.ttf",
])

if not BOLD_FONT_PATH:
    BOLD_FONT_PATH = REGULAR_FONT_PATH

HAS_DISTINCT_BOLD = bool(
    REGULAR_FONT_PATH
    and BOLD_FONT_PATH
    and BOLD_FONT_PATH != REGULAR_FONT_PATH
)

FONT_REGULAR = "Roboto"
FONT_BOLD = "Roboto"

if REGULAR_FONT_PATH:
    LabelBase.register(
        name="Roboto",
        fn_regular=REGULAR_FONT_PATH,
        fn_bold=BOLD_FONT_PATH
    )
    LabelBase.register(
        name="HymnRegular",
        fn_regular=REGULAR_FONT_PATH,
        fn_bold=BOLD_FONT_PATH
    )
    LabelBase.register(
        name="HymnBold",
        fn_regular=BOLD_FONT_PATH,
        fn_bold=BOLD_FONT_PATH
    )
    FONT_REGULAR = "HymnRegular"
    FONT_BOLD = "HymnBold"

# 키보드가 입력창을 가리지 않게
Window.softinput_mode = "below_target"


# Android SAF / Intent 관련 클래스
PythonActivity = autoclass("org.kivy.android.PythonActivity")
Intent = autoclass("android.content.Intent")
Uri = autoclass("android.net.Uri")
DocumentsContract = autoclass("android.provider.DocumentsContract")
Document = autoclass("android.provider.DocumentsContract$Document")

MIME_PPS = "application/vnd.ms-powerpoint"
MIME_PPSX = (
    "application/vnd.openxmlformats-officedocument."
    "presentationml.slideshow"
)


# ------------------------------------------------
# 2. 테마 및 가독성(글자 크기) 프리셋
# ------------------------------------------------
DEFAULT_SETTINGS = {
    "folder_uri": None,
    "font_scale": "large",
    "bold_mode": True,
    "theme": "dark",
    "auto_launch": True,
    "show_keypad": True,
    "recent_hymns": [],
}

FONT_SCALES = {
    "normal": {
        "label": "보통",
        "title": 24,
        "subtitle": 15,
        "input": 21,
        "button": 17,
        "item_num": 21,
        "item_title": 20,
        "status": 16,
        "row_h": 64,
        "input_h": 58,
        "keypad": 22,
    },
    "large": {
        "label": "크게",
        "title": 30,
        "subtitle": 18,
        "input": 25,
        "button": 20,
        "item_num": 25,
        "item_title": 24,
        "status": 18,
        "row_h": 76,
        "input_h": 66,
        "keypad": 26,
    },
    "xlarge": {
        "label": "아주 크게",
        "title": 36,
        "subtitle": 21,
        "input": 29,
        "button": 23,
        "item_num": 29,
        "item_title": 28,
        "status": 21,
        "row_h": 90,
        "input_h": 76,
        "keypad": 30,
    },
}

THEMES = {
    "dark": {
        "label": "다크 네이비",
        "bg": (0.059, 0.090, 0.165, 1),
        "surface": (0.118, 0.161, 0.231, 1),
        "surface_alt": (0.165, 0.216, 0.302, 1),
        "surface_down": (0.212, 0.275, 0.380, 1),
        "border": (0.243, 0.306, 0.408, 1),
        "text": (0.973, 0.980, 0.988, 1),
        "muted": (0.655, 0.722, 0.816, 1),
        "accent": (0.231, 0.510, 0.965, 1),
        "accent_down": (0.145, 0.388, 0.922, 1),
        "accent_text": (1, 1, 1, 1),
        "input_bg": (0.075, 0.110, 0.188, 1),
        "input_text": (1, 1, 1, 1),
        "hint_text": (0.580, 0.655, 0.765, 1),
        "badge_bg": (0.145, 0.255, 0.435, 1),
        "badge_text": (0.640, 0.810, 1.0, 1),
        "success": (0.204, 0.827, 0.600, 1),
    },
    "light": {
        "label": "주간 라이트",
        "bg": (0.957, 0.969, 0.984, 1),
        "surface": (1, 1, 1, 1),
        "surface_alt": (0.925, 0.945, 0.973, 1),
        "surface_down": (0.855, 0.890, 0.940, 1),
        "border": (0.812, 0.851, 0.902, 1),
        "text": (0.059, 0.090, 0.165, 1),
        "muted": (0.373, 0.439, 0.533, 1),
        "accent": (0.145, 0.388, 0.922, 1),
        "accent_down": (0.114, 0.306, 0.847, 1),
        "accent_text": (1, 1, 1, 1),
        "input_bg": (1, 1, 1, 1),
        "input_text": (0.059, 0.090, 0.165, 1),
        "hint_text": (0.502, 0.569, 0.659, 1),
        "badge_bg": (0.863, 0.914, 0.996, 1),
        "badge_text": (0.114, 0.306, 0.847, 1),
        "success": (0.055, 0.624, 0.427, 1),
    },
    "contrast": {
        "label": "고대비 큰글씨",
        "bg": (0.0, 0.0, 0.0, 1),
        "surface": (0.094, 0.094, 0.110, 1),
        "surface_alt": (0.165, 0.165, 0.192, 1),
        "surface_down": (0.240, 0.240, 0.275, 1),
        "border": (0.480, 0.480, 0.520, 1),
        "text": (1, 1, 1, 1),
        "muted": (0.860, 0.860, 0.900, 1),
        "accent": (0.980, 0.800, 0.082, 1),
        "accent_down": (0.875, 0.690, 0.020, 1),
        "accent_text": (0.0, 0.0, 0.0, 1),
        "input_bg": (0.04, 0.04, 0.05, 1),
        "input_text": (1, 1, 1, 1),
        "hint_text": (0.68, 0.68, 0.72, 1),
        "badge_bg": (0.220, 0.190, 0.040, 1),
        "badge_text": (0.992, 0.878, 0.278, 1),
        "success": (0.290, 0.871, 0.502, 1),
    },
}


# ------------------------------------------------
# 3. 세련된 Kivy 커스텀 위젯
# ------------------------------------------------
class RoundedCard(BoxLayout):
    """둥근 모서리와 1dp 테두리를 가진 카드 컨테이너"""

    def __init__(
        self,
        bg_color=(0.15, 0.18, 0.24, 1),
        border_color=None,
        radius=16,
        **kwargs
    ):
        super().__init__(**kwargs)
        self._bg_color = bg_color
        self._border_color = border_color
        self._radius = dp(radius)

        with self.canvas.before:
            self._bg_instruction = Color(*self._bg_color)
            self._rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[self._radius]
            )
            if self._border_color:
                self._bd_instruction = Color(*self._border_color)
                self._line = Line(
                    rounded_rectangle=(
                        self.x, self.y, self.width, self.height, self._radius
                    ),
                    width=dp(1)
                )
            else:
                self._bd_instruction = None
                self._line = None

        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

    def _sync_canvas(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        if self._line is not None:
            self._line.rounded_rectangle = (
                self.x, self.y, self.width, self.height, self._radius
            )


class StyledButton(Button):
    """모서리가 둥글고 눌림 효과가 있는 커스텀 버튼"""

    def __init__(
        self,
        bg_color=(0.23, 0.51, 0.96, 1),
        down_color=(0.15, 0.39, 0.92, 1),
        border_color=None,
        radius=12,
        **kwargs
    ):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        super().__init__(**kwargs)

        self._bg_normal = bg_color
        self._bg_down = down_color
        self._border_color = border_color
        self._radius = dp(radius)

        with self.canvas.before:
            self._color_instr = Color(*self._bg_normal)
            self._rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[self._radius]
            )
            if self._border_color:
                self._bd_instr = Color(*self._border_color)
                self._line = Line(
                    rounded_rectangle=(
                        self.x, self.y, self.width, self.height, self._radius
                    ),
                    width=dp(1)
                )
            else:
                self._bd_instr = None
                self._line = None

        self.bind(pos=self._sync, size=self._sync, state=self._sync_state)

    def _sync(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        if self._line is not None:
            self._line.rounded_rectangle = (
                self.x, self.y, self.width, self.height, self._radius
            )

    def _sync_state(self, *args):
        self._color_instr.rgba = (
            self._bg_down if self.state == "down" else self._bg_normal
        )


class HymnRowButton(ButtonBehavior, BoxLayout):
    """터치 영역이 넓고 번호/제목이 또렷하게 보이는 찬송가 목록 카드"""

    def __init__(
        self,
        hymn_num,
        hymn_title,
        ext_label,
        theme,
        scale,
        bold_mode,
        on_pick,
        **kwargs
    ):
        super().__init__(
            orientation="horizontal",
            padding=[dp(14), dp(10), dp(16), dp(10)],
            spacing=dp(14),
            size_hint_y=None,
            height=dp(scale["row_h"]),
            **kwargs
        )

        self._theme = theme
        self._radius = dp(14)
        self._on_pick = on_pick

        with self.canvas.before:
            self._bg_instr = Color(*theme["surface"])
            self._rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[self._radius]
            )
            self._bd_instr = Color(*theme["border"])
            self._line = Line(
                rounded_rectangle=(
                    self.x, self.y, self.width, self.height, self._radius
                ),
                width=dp(1)
            )

        self.bind(pos=self._sync, size=self._sync, state=self._sync_state)

        font_name = FONT_BOLD if bold_mode else FONT_REGULAR

        # 번호 배지 박스
        num_box = RoundedCard(
            bg_color=theme["badge_bg"],
            radius=10,
            size_hint_x=None,
            width=dp(96 if scale["item_num"] < 26 else 112),
            padding=[dp(8), dp(4)],
        )
        num_label = Label(
            text=hymn_num,
            font_size=dp(scale["item_num"]),
            font_name=FONT_BOLD,
            bold=True,
            color=theme["badge_text"],
            halign="center",
            valign="middle",
        )
        num_label.bind(
            size=lambda inst, sz: setattr(inst, "text_size", sz)
        )
        num_box.add_widget(num_label)
        self.add_widget(num_box)

        # 찬송가 제목
        title_label = Label(
            text=hymn_title,
            font_size=dp(scale["item_title"]),
            font_name=font_name,
            bold=bold_mode,
            color=theme["text"],
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right",
        )
        title_label.bind(
            size=lambda inst, sz: setattr(inst, "text_size", (sz[0], None))
        )
        self.add_widget(title_label)

        # 우측 확장자 + 실행 표시
        action_label = Label(
            text="%s  ▶" % ext_label,
            font_size=dp(scale["subtitle"]),
            font_name=FONT_BOLD if bold_mode else FONT_REGULAR,
            bold=bold_mode,
            color=theme["accent"],
            size_hint_x=None,
            width=dp(90),
            halign="right",
            valign="middle",
        )
        action_label.bind(
            size=lambda inst, sz: setattr(inst, "text_size", sz)
        )
        self.add_widget(action_label)

    def _sync(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._line.rounded_rectangle = (
            self.x, self.y, self.width, self.height, self._radius
        )

    def _sync_state(self, *args):
        self._bg_instr.rgba = (
            self._theme["surface_down"]
            if self.state == "down"
            else self._theme["surface"]
        )

    def on_release(self):
        if self._on_pick:
            self._on_pick()


def wrapped_label(halign="center", valign="middle", **kwargs):
    lb = Label(halign=halign, valign=valign, **kwargs)
    lb.bind(size=lambda inst, size: setattr(inst, "text_size", size))
    return lb


def split_hymn_name(filename):
    stem, ext = os.path.splitext(filename)
    ext_clean = ext.lstrip(".").upper() or "PPS"
    m = re.match(r"^\s*(\d+)\s*(.*)$", stem)
    if m:
        num = m.group(1)
        title = m.group(2).strip() or stem
        return num, title, ext_clean
    return "찬양", stem, ext_clean


# ------------------------------------------------
# 4. 메인 애플리케이션 (가로/세로 자동 회전 지원)
# ------------------------------------------------
class HymnSearchApp(App):

    PICK_FOLDER_REQUEST = 1001

    def build(self):
        self.title = "방갈교회 찬송가"
        self.index = None
        self.busy = False
        self._search_trigger = None
        self._resize_trigger = None
        self._last_is_portrait = Window.height > Window.width

        self.settings = self.load_settings()
        self.folder_uri = self.settings.get("folder_uri")

        if self.folder_uri and not self.permission_alive(self.folder_uri):
            self.folder_uri = None
            self.settings["folder_uri"] = None
            self.save_settings()

        self.root_container = BoxLayout(orientation="vertical")
        self.render_ui()

        Window.bind(size=self.on_window_resize)
        activity.bind(on_activity_result=self.on_activity_result)

        # 저장된 폴더가 있으면 앱 시작 시 백그라운드에서 목록 미리 읽기
        if self.folder_uri:
            threading.Thread(
                target=self.preload_worker,
                daemon=True
            ).start()

        return self.root_container

    def on_window_resize(self, window, size):
        is_portrait = size[1] > size[0]
        if is_portrait != self._last_is_portrait:
            self._last_is_portrait = is_portrait
            if self._resize_trigger is not None:
                self._resize_trigger.cancel()
            self._resize_trigger = Clock.schedule_once(
                lambda dt: self.render_ui(),
                0.06
            )

    # --------------------------------
    # 설정 저장/불러오기
    # --------------------------------

    def settings_path(self):
        return os.path.join(self.user_data_dir, "settings.json")

    def load_settings(self):
        merged = dict(DEFAULT_SETTINGS)
        try:
            path = self.settings_path()
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        merged.update(data)
        except Exception:
            pass

        if merged.get("font_scale") not in FONT_SCALES:
            merged["font_scale"] = "large"
        if merged.get("theme") not in THEMES:
            merged["theme"] = "dark"
        if not isinstance(merged.get("recent_hymns"), list):
            merged["recent_hymns"] = []
        return merged

    def save_settings(self):
        try:
            with open(self.settings_path(), "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def get_theme(self):
        return THEMES.get(self.settings.get("theme", "dark"), THEMES["dark"])

    def get_scale(self):
        return FONT_SCALES.get(
            self.settings.get("font_scale", "large"),
            FONT_SCALES["large"]
        )

    def is_bold(self):
        return bool(self.settings.get("bold_mode", True))

    def permission_alive(self, uri_string):
        try:
            resolver = PythonActivity.mActivity.getContentResolver()
            perms = resolver.getPersistedUriPermissions()
            for i in range(perms.size()):
                p = perms.get(i)
                if (
                    p.getUri().toString() == uri_string
                    and p.isReadPermission()
                ):
                    return True
            return False
        except Exception:
            return True

    # --------------------------------
    # UI 전체 렌더링 (가로/세로 회전 자동 대응)
    # --------------------------------

    def render_ui(self, preserve_query=None):
        current_query = (
            preserve_query
            if preserve_query is not None
            else (self.entry.text if hasattr(self, "entry") else "")
        )

        theme = self.get_theme()
        scale = self.get_scale()
        bold = self.is_bold()
        font_main = FONT_BOLD if bold else FONT_REGULAR
        is_portrait = Window.height > Window.width
        self._last_is_portrait = is_portrait

        Window.clearcolor = theme["bg"]
        self.root_container.clear_widgets()

        main_box = BoxLayout(
            orientation="vertical",
            padding=[
                dp(14 if is_portrait else 22),
                dp(14 if is_portrait else 18),
                dp(14 if is_portrait else 22),
                dp(14 if is_portrait else 18),
            ],
            spacing=dp(12 if is_portrait else 14),
        )

        # ---- 상단 헤더 바 (세로 모드에서는 2줄, 가로 모드에서는 1줄) ----
        header_h = (
            dp(124 if scale["title"] < 34 else 136)
            if is_portrait
            else dp(76 if scale["title"] < 34 else 86)
        )
        header = RoundedCard(
            bg_color=theme["surface"],
            border_color=theme["border"],
            radius=16,
            orientation="vertical" if is_portrait else "horizontal",
            padding=[dp(16), dp(10), dp(14), dp(10)],
            spacing=dp(10),
            size_hint_y=None,
            height=header_h,
        )

        title_col = BoxLayout(orientation="vertical", spacing=dp(2))
        title_lb = Label(
            text="방갈교회 찬송가",
            font_size=dp(scale["title"] - (2 if is_portrait else 0)),
            font_name=FONT_BOLD,
            bold=True,
            color=theme["text"],
            halign="left",
            valign="middle",
        )
        title_lb.bind(size=lambda i, s: setattr(i, "text_size", s))

        self.header_sub = Label(
            text=self.get_status_summary(),
            font_size=dp(scale["subtitle"]),
            font_name=font_main,
            bold=bold,
            color=theme["muted"],
            halign="left",
            valign="middle",
        )
        self.header_sub.bind(size=lambda i, s: setattr(i, "text_size", s))
        title_col.add_widget(title_lb)
        title_col.add_widget(self.header_sub)
        header.add_widget(title_col)

        # 빠른 가독성 조절 바
        quick_controls = BoxLayout(
            orientation="horizontal",
            spacing=dp(6 if is_portrait else 8),
            size_hint_x=1 if is_portrait else None,
            size_hint_y=None if is_portrait else 1,
            height=dp(44) if is_portrait else dp(48),
            width=dp(440) if not is_portrait else dp(100),
            padding=[0, dp(2), 0, dp(2)],
        )

        for key, short_lbl in [
            ("normal", "보통"),
            ("large", "크게"),
            ("xlarge", "특대"),
        ]:
            active = self.settings.get("font_scale") == key
            btn = StyledButton(
                text=short_lbl,
                font_size=dp(16 if is_portrait else 17),
                font_name=FONT_BOLD if (active or bold) else FONT_REGULAR,
                bold=(active or bold),
                color=theme["accent_text"] if active else theme["text"],
                bg_color=theme["accent"] if active else theme["surface_alt"],
                down_color=theme["accent_down"] if active else theme["surface_down"],
                border_color=None if active else theme["border"],
                radius=10,
                size_hint_x=1 if is_portrait else None,
                width=dp(72),
            )
            btn.bind(on_release=lambda _, k=key: self.set_font_scale(k))
            quick_controls.add_widget(btn)

        bold_active = self.is_bold()
        bold_btn = StyledButton(
            text="굵게" if bold_active else "보통굵기",
            font_size=dp(16 if is_portrait else 17),
            font_name=FONT_BOLD if bold_active else FONT_REGULAR,
            bold=bold_active,
            color=theme["accent_text"] if bold_active else theme["text"],
            bg_color=theme["accent"] if bold_active else theme["surface_alt"],
            down_color=theme["accent_down"] if bold_active else theme["surface_down"],
            border_color=None if bold_active else theme["border"],
            radius=10,
            size_hint_x=1.2 if is_portrait else None,
            width=dp(90),
        )
        bold_btn.bind(on_release=lambda *_: self.toggle_bold_mode())
        quick_controls.add_widget(bold_btn)

        settings_btn = StyledButton(
            text="설정" if is_portrait else "화면·폴더 설정",
            font_size=dp(16 if is_portrait else 17),
            font_name=FONT_BOLD if bold else FONT_REGULAR,
            bold=bold,
            color=theme["text"],
            bg_color=theme["surface_alt"],
            down_color=theme["surface_down"],
            border_color=theme["border"],
            radius=10,
            size_hint_x=1.2 if is_portrait else 1,
        )
        settings_btn.bind(on_release=self.open_settings_modal)
        quick_controls.add_widget(settings_btn)

        header.add_widget(quick_controls)
        main_box.add_widget(header)

        # ---- 검색 입력 카드 ----
        search_card = RoundedCard(
            bg_color=theme["surface"],
            border_color=theme["border"],
            radius=16,
            orientation="vertical" if is_portrait else "horizontal",
            padding=[dp(12), dp(10), dp(12), dp(10)],
            spacing=dp(10),
            size_hint_y=None,
            height=(
                dp(scale["input_h"] + 76)
                if is_portrait
                else dp(scale["input_h"] + 24)
            ),
        )

        input_wrap = RoundedCard(
            bg_color=theme["input_bg"],
            border_color=theme["border"],
            radius=12,
            orientation="horizontal",
            padding=[dp(12), dp(4), dp(8), dp(4)],
        )

        self.entry = TextInput(
            text=current_query,
            multiline=False,
            font_size=dp(scale["input"]),
            font_name=font_main,
            hint_text="번호(예: 23) 또는 제목 입력",
            foreground_color=theme["input_text"],
            hint_text_color=theme["hint_text"],
            cursor_color=theme["accent"],
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            padding=[dp(4), dp((scale["input_h"] - scale["input"]) * 0.38)],
        )
        self.entry.bind(on_text_validate=self.search_hymn)
        self.entry.bind(text=self.on_query_change)
        input_wrap.add_widget(self.entry)

        clear_btn = StyledButton(
            text="지우기",
            font_size=dp(16),
            font_name=FONT_BOLD if bold else FONT_REGULAR,
            bold=bold,
            color=theme["muted"],
            bg_color=theme["surface_alt"],
            down_color=theme["surface_down"],
            radius=8,
            size_hint_x=None,
            width=dp(74),
        )
        clear_btn.bind(on_release=self.clear_query)
        input_wrap.add_widget(clear_btn)
        search_card.add_widget(input_wrap)

        keypad_on = bool(self.settings.get("show_keypad", True))
        btn_group = BoxLayout(
            orientation="horizontal",
            spacing=dp(10),
            size_hint_x=1 if is_portrait else None,
            size_hint_y=None if is_portrait else 1,
            height=dp(48) if is_portrait else dp(56),
            width=dp(236) if not is_portrait else dp(100),
        )

        keypad_btn = StyledButton(
            text="숫자패드" if not keypad_on else "패드닫기",
            font_size=dp(scale["button"] - 2),
            font_name=FONT_BOLD if bold else FONT_REGULAR,
            bold=bold,
            color=theme["text"],
            bg_color=theme["surface_alt"],
            down_color=theme["surface_down"],
            border_color=theme["border"],
            radius=12,
            size_hint_x=1 if is_portrait else None,
            width=dp(106),
        )
        keypad_btn.bind(on_release=lambda *_: self.toggle_keypad())
        btn_group.add_widget(keypad_btn)

        run_btn = StyledButton(
            text="실행",
            font_size=dp(scale["button"] + 2),
            font_name=FONT_BOLD,
            bold=True,
            color=theme["accent_text"],
            bg_color=theme["accent"],
            down_color=theme["accent_down"],
            radius=12,
            size_hint_x=1.4 if is_portrait else None,
            width=dp(120),
        )
        run_btn.bind(on_release=self.search_hymn)
        btn_group.add_widget(run_btn)

        search_card.add_widget(btn_group)
        main_box.add_widget(search_card)

        # ---- 본문 영역 (가로: 좌우 분할, 세로: 상하 분할) ----
        body_row = BoxLayout(
            orientation="vertical" if is_portrait else "horizontal",
            spacing=dp(12 if is_portrait else 14),
        )

        list_panel = BoxLayout(orientation="vertical", spacing=dp(8))

        status_bar = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(32),
            padding=[dp(4), 0, dp(4), 0],
        )
        self.list_heading = Label(
            text="최근 실행 및 찬송가 목록",
            font_size=dp(scale["status"]),
            font_name=FONT_BOLD if bold else FONT_REGULAR,
            bold=bold,
            color=theme["text"],
            halign="left",
            valign="middle",
        )
        self.list_heading.bind(size=lambda i, s: setattr(i, "text_size", s))
        status_bar.add_widget(self.list_heading)

        self.status = Label(
            text=self.folder_status(),
            font_size=dp(scale["status"] - 1),
            font_name=font_main,
            bold=bold,
            color=theme["muted"],
            halign="right",
            valign="middle",
        )
        self.status.bind(size=lambda i, s: setattr(i, "text_size", s))
        status_bar.add_widget(self.status)
        list_panel.add_widget(status_bar)

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(6))
        self.results_grid = GridLayout(
            cols=1,
            spacing=dp(10),
            size_hint_y=None,
            padding=[0, dp(2), dp(6), dp(8)],
        )
        self.results_grid.bind(
            minimum_height=self.results_grid.setter("height")
        )
        scroll.add_widget(self.results_grid)
        list_panel.add_widget(scroll)

        body_row.add_widget(list_panel)

        if keypad_on:
            body_row.add_widget(
                self.build_keypad_card(theme, scale, bold, is_portrait)
            )

        main_box.add_widget(body_row)
        self.root_container.add_widget(main_box)

        self.refresh_visible_list(current_query)

    def build_keypad_card(self, theme, scale, bold, is_portrait):
        card = RoundedCard(
            bg_color=theme["surface"],
            border_color=theme["border"],
            radius=16,
            orientation="vertical",
            padding=dp(12 if is_portrait else 14),
            spacing=dp(8 if is_portrait else 10),
            size_hint_x=1 if is_portrait else None,
            size_hint_y=None if is_portrait else 1,
            width=dp(290) if not is_portrait else dp(100),
            height=dp(230) if is_portrait else dp(100),
        )

        if not is_portrait:
            cap = Label(
                text="빠른 번호 입력",
                font_size=dp(scale["subtitle"] + 1),
                font_name=FONT_BOLD if bold else FONT_REGULAR,
                bold=bold,
                color=theme["muted"],
                size_hint_y=None,
                height=dp(28),
                halign="center",
                valign="middle",
            )
            cap.bind(size=lambda i, s: setattr(i, "text_size", s))
            card.add_widget(cap)

        if is_portrait:
            grid = GridLayout(cols=6, spacing=dp(6))
            keys = [
                "1", "2", "3", "4", "5", "지움",
                "6", "7", "8", "9", "0", "전체",
            ]
        else:
            grid = GridLayout(cols=3, spacing=dp(8))
            keys = [
                "1", "2", "3",
                "4", "5", "6",
                "7", "8", "9",
                "지움", "0", "전체",
            ]

        for k in keys:
            is_action = k in ("지움", "전체")
            btn = StyledButton(
                text=k,
                font_size=dp(scale["keypad"] if not is_action else scale["button"] - 1),
                font_name=FONT_BOLD if bold else FONT_REGULAR,
                bold=bold,
                color=theme["muted"] if is_action else theme["text"],
                bg_color=theme["surface_alt"],
                down_color=theme["surface_down"],
                border_color=theme["border"],
                radius=12,
            )
            if k == "지움":
                btn.bind(on_release=lambda *_: self.keypad_backspace())
            elif k == "전체":
                btn.bind(on_release=self.clear_query)
            else:
                btn.bind(on_release=lambda _, d=k: self.keypad_append(d))
            grid.add_widget(btn)

        card.add_widget(grid)

        go_btn = StyledButton(
            text="바로 실행 ▶",
            font_size=dp(scale["button"] + 1),
            font_name=FONT_BOLD,
            bold=True,
            color=theme["accent_text"],
            bg_color=theme["accent"],
            down_color=theme["accent_down"],
            radius=12,
            size_hint_y=None,
            height=dp(50 if is_portrait else 58),
        )
        go_btn.bind(on_release=self.search_hymn)
        card.add_widget(go_btn)
        return card

    # --------------------------------
    # 빠른 옵션 조절 핸들러
    # --------------------------------

    def set_font_scale(self, scale_key):
        self.settings["font_scale"] = scale_key
        self.save_settings()
        self.render_ui()

    def toggle_bold_mode(self):
        self.settings["bold_mode"] = not self.is_bold()
        self.save_settings()
        self.render_ui()

    def set_theme(self, theme_key):
        self.settings["theme"] = theme_key
        self.save_settings()
        self.render_ui()

    def toggle_auto_launch(self):
        self.settings["auto_launch"] = not bool(self.settings.get("auto_launch", True))
        self.save_settings()

    def toggle_keypad(self):
        self.settings["show_keypad"] = not bool(self.settings.get("show_keypad", True))
        self.save_settings()
        self.render_ui()

    def keypad_append(self, digit):
        self.entry.text = (self.entry.text or "") + digit

    def keypad_backspace(self):
        if self.entry.text:
            self.entry.text = self.entry.text[:-1]

    def clear_query(self, *args):
        self.entry.text = ""
        self.refresh_visible_list("")

    def get_status_summary(self):
        if not self.folder_uri:
            return "찬송가 폴더가 아직 설정되지 않았습니다"
        if self.index is None:
            return "폴더 연결됨 · 목록 불러오는 중"
        return "폴더 연결됨 · 총 %d곡 준비됨" % len(self.index)

    def folder_status(self):
        if not self.folder_uri:
            return "설정에서 폴더를 선택하세요"
        if self.index is not None:
            return "총 %d곡" % len(self.index)
        return "폴더 설정됨"

    # --------------------------------
    # 화면·글자·폴더 설정 창 (ModalView)
    # --------------------------------

    def open_settings_modal(self, *args):
        theme = self.get_theme()
        scale = self.get_scale()
        bold = self.is_bold()
        is_portrait = Window.height > Window.width

        modal = ModalView(
            size_hint=(0.92 if is_portrait else 0.84, None),
            height=dp(550),
            background="",
            background_color=(0, 0, 0, 0.65),
        )

        card = RoundedCard(
            bg_color=theme["surface"],
            border_color=theme["border"],
            radius=20,
            orientation="vertical",
            padding=dp(20),
            spacing=dp(14),
        )

        top_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44))
        modal_title = Label(
            text="화면 가독성 및 폴더 설정",
            font_size=dp(scale["title"] - 4),
            font_name=FONT_BOLD,
            bold=True,
            color=theme["text"],
            halign="left",
            valign="middle",
        )
        modal_title.bind(size=lambda i, s: setattr(i, "text_size", s))
        top_row.add_widget(modal_title)

        close_btn = StyledButton(
            text="닫기",
            font_size=dp(17),
            font_name=FONT_BOLD,
            bold=True,
            color=theme["text"],
            bg_color=theme["surface_alt"],
            down_color=theme["surface_down"],
            border_color=theme["border"],
            radius=10,
            size_hint_x=None,
            width=dp(84),
        )
        close_btn.bind(on_release=lambda *_: modal.dismiss())
        top_row.add_widget(close_btn)
        card.add_widget(top_row)

        card.add_widget(self._setting_section_label("배경 및 고대비 테마", theme, scale, bold))
        theme_row = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(52))
        for t_key in ("dark", "light", "contrast"):
            t_info = THEMES[t_key]
            active = self.settings.get("theme") == t_key
            btn = StyledButton(
                text=t_info["label"],
                font_size=dp(17),
                font_name=FONT_BOLD if active else FONT_REGULAR,
                bold=active,
                color=theme["accent_text"] if active else theme["text"],
                bg_color=theme["accent"] if active else theme["surface_alt"],
                down_color=theme["accent_down"] if active else theme["surface_down"],
                border_color=None if active else theme["border"],
                radius=12,
            )
            btn.bind(on_release=lambda _, k=t_key: (modal.dismiss(), self.set_theme(k)))
            theme_row.add_widget(btn)
        card.add_widget(theme_row)

        card.add_widget(self._setting_section_label("글자 크기 및 굵기", theme, scale, bold))
        font_row = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(52))
        for s_key in ("normal", "large", "xlarge"):
            s_info = FONT_SCALES[s_key]
            active = self.settings.get("font_scale") == s_key
            btn = StyledButton(
                text=s_info["label"],
                font_size=dp(17),
                font_name=FONT_BOLD if active else FONT_REGULAR,
                bold=active,
                color=theme["accent_text"] if active else theme["text"],
                bg_color=theme["accent"] if active else theme["surface_alt"],
                down_color=theme["accent_down"] if active else theme["surface_down"],
                border_color=None if active else theme["border"],
                radius=12,
            )
            btn.bind(on_release=lambda _, k=s_key: (modal.dismiss(), self.set_font_scale(k)))
            font_row.add_widget(btn)

        bold_on = self.is_bold()
        bold_toggle = StyledButton(
            text="굵게: ON" if bold_on else "굵게: OFF",
            font_size=dp(17),
            font_name=FONT_BOLD if bold_on else FONT_REGULAR,
            bold=bold_on,
            color=theme["accent_text"] if bold_on else theme["text"],
            bg_color=theme["accent"] if bold_on else theme["surface_alt"],
            down_color=theme["accent_down"] if bold_on else theme["surface_down"],
            border_color=None if bold_on else theme["border"],
            radius=12,
        )
        bold_toggle.bind(on_release=lambda *_: (modal.dismiss(), self.toggle_bold_mode()))
        font_row.add_widget(bold_toggle)
        card.add_widget(font_row)

        auto_on = bool(self.settings.get("auto_launch", True))
        auto_btn = StyledButton(
            text="실행 버튼: 1순위 바로 열기 (켜짐)" if auto_on else "실행 버튼: 검색 목록만 보기 (꺼짐)",
            font_size=dp(17),
            font_name=FONT_BOLD if bold else FONT_REGULAR,
            bold=bold,
            color=theme["text"],
            bg_color=theme["surface_alt"],
            down_color=theme["surface_down"],
            border_color=theme["border"],
            radius=12,
            size_hint_y=None,
            height=dp(52),
        )
        auto_btn.bind(on_release=lambda *_: (self.toggle_auto_launch(), modal.dismiss(), self.open_settings_modal()))
        card.add_widget(auto_btn)

        card.add_widget(self._setting_section_label("찬송가 폴더 관리", theme, scale, bold))
        folder_row = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(56))

        pick_btn = StyledButton(
            text="찬송가 폴더 설정",
            font_size=dp(18),
            font_name=FONT_BOLD,
            bold=True,
            color=theme["accent_text"],
            bg_color=theme["accent"],
            down_color=theme["accent_down"],
            radius=12,
        )
        pick_btn.bind(on_release=lambda *_: (modal.dismiss(), self.pick_folder()))
        folder_row.add_widget(pick_btn)

        refresh_btn = StyledButton(
            text="목록 새로고침",
            font_size=dp(18),
            font_name=FONT_BOLD if bold else FONT_REGULAR,
            bold=bold,
            color=theme["text"],
            bg_color=theme["surface_alt"],
            down_color=theme["surface_down"],
            border_color=theme["border"],
            radius=12,
        )
        refresh_btn.bind(on_release=lambda *_: (modal.dismiss(), self.refresh_index()))
        folder_row.add_widget(refresh_btn)
        card.add_widget(folder_row)

        font_hint = (
            "굵은 한글 폰트 적용됨"
            if HAS_DISTINCT_BOLD
            else "팁: NanumGothicBold.ttf 를 같은 폴더에 넣으면 글자가 더욱 선명하게 굵어집니다."
        )
        hint_lb = wrapped_label(
            text=font_hint,
            font_size=dp(14),
            font_name=FONT_REGULAR,
            color=theme["muted"],
            size_hint_y=None,
            height=dp(32),
        )
        card.add_widget(hint_lb)

        modal.add_widget(card)
        modal.open()

    def _setting_section_label(self, text, theme, scale, bold):
        lb = Label(
            text=text,
            font_size=dp(15),
            font_name=FONT_BOLD if bold else FONT_REGULAR,
            bold=bold,
            color=theme["muted"],
            size_hint_y=None,
            height=dp(24),
            halign="left",
            valign="middle",
        )
        lb.bind(size=lambda i, s: setattr(i, "text_size", s))
        return lb

    # --------------------------------
    # 폴더 선택 및 백그라운드 프리로드
    # --------------------------------

    def pick_folder(self, *args):
        intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        intent.addFlags(Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
        PythonActivity.mActivity.startActivityForResult(
            intent,
            self.PICK_FOLDER_REQUEST
        )

    @mainthread
    def on_activity_result(self, request_code, result_code, intent):
        if request_code != self.PICK_FOLDER_REQUEST:
            return
        if intent is None or result_code != -1:
            return
        uri = intent.getData()
        if uri is None:
            return

        try:
            resolver = PythonActivity.mActivity.getContentResolver()
            resolver.takePersistableUriPermission(
                uri,
                Intent.FLAG_GRANT_READ_URI_PERMISSION
            )
            self.folder_uri = str(uri.toString())
            self.settings["folder_uri"] = self.folder_uri
            self.save_settings()
            self.index = None
            self.status.text = "폴더 설정됨 · 목록 읽는 중..."
            self.header_sub.text = self.get_status_summary()

            threading.Thread(target=self.preload_worker, daemon=True).start()
        except Exception as e:
            self.show_message("오류", str(e))

    def refresh_index(self, *args):
        if not self.folder_uri:
            self.show_message("폴더 설정", "먼저 [찬송가 폴더 설정]을 눌러 폴더를 선택하세요.")
            return
        self.index = None
        self.status.text = "목록 새로고침 중..."
        self.header_sub.text = self.get_status_summary()
        threading.Thread(target=self.preload_worker, daemon=True).start()

    def preload_worker(self):
        loaded = None
        error = None
        try:
            if self.folder_uri:
                loaded = self.build_index(self.folder_uri)
        except Exception as e:
            error = str(e)
        finally:
            detach()
        self.preload_done(loaded, error)

    @mainthread
    def preload_done(self, loaded, error):
        if error:
            self.status.text = "목록 읽기 오류"
            return
        if loaded is not None:
            self.index = loaded
            self.header_sub.text = self.get_status_summary()
            self.status.text = "총 %d곡" % len(self.index)
            self.refresh_visible_list(self.entry.text)

    # --------------------------------
    # 실시간 필터링 및 검색 실행
    # --------------------------------

    def on_query_change(self, instance, value):
        if self._search_trigger is not None:
            self._search_trigger.cancel()
        self._search_trigger = Clock.schedule_once(
            lambda dt: self.refresh_visible_list(value),
            0.08
        )

    def refresh_visible_list(self, query):
        theme = self.get_theme()
        scale = self.get_scale()
        bold = self.is_bold()

        self.results_grid.clear_widgets()
        q = (query or "").strip()

        if not self.folder_uri:
            self.list_heading.text = "시작 안내"
            empty = wrapped_label(
                text="우측 상단 [설정] → [찬송가 폴더 설정]을 눌러\n찬송가(.pps / .ppsx) 폴더를 선택해 주세요.",
                font_size=dp(scale["item_title"]),
                font_name=FONT_BOLD if bold else FONT_REGULAR,
                bold=bold,
                color=theme["muted"],
                size_hint_y=None,
                height=dp(150),
            )
            self.results_grid.add_widget(empty)
            return

        if not q:
            recents = self.settings.get("recent_hymns", [])
            if recents:
                self.list_heading.text = "최근 실행한 찬송가 (%d곡)" % len(recents)
                for item in recents:
                    name, uri_str = item[0], item[1]
                    num, title, ext = split_hymn_name(name)
                    self.results_grid.add_widget(
                        HymnRowButton(
                            hymn_num=num,
                            hymn_title=title,
                            ext_label=ext,
                            theme=theme,
                            scale=scale,
                            bold_mode=bold,
                            on_pick=lambda n=name, u=uri_str: self.open_file(n, u),
                        )
                    )
                return

            if self.index:
                preview = self.index[:25]
                self.list_heading.text = "전체 찬송가 (상위 %d곡 표시)" % len(preview)
                for name, uri_str in preview:
                    num, title, ext = split_hymn_name(name)
                    self.results_grid.add_widget(
                        HymnRowButton(
                            hymn_num=num,
                            hymn_title=title,
                            ext_label=ext,
                            theme=theme,
                            scale=scale,
                            bold_mode=bold,
                            on_pick=lambda n=name, u=uri_str: self.open_file(n, u),
                        )
                    )
                return

            self.list_heading.text = "찬송가 목록 준비 중"
            loading_lb = wrapped_label(
                text="찬송가 파일 목록을 불러오고 있습니다...",
                font_size=dp(scale["item_title"]),
                font_name=FONT_BOLD if bold else FONT_REGULAR,
                bold=bold,
                color=theme["muted"],
                size_hint_y=None,
                height=dp(120),
            )
            self.results_grid.add_widget(loading_lb)
            return

        if self.index is None:
            self.list_heading.text = "목록 읽는 중..."
            return

        matches = self.rank(self.index, q)
        if not matches:
            self.list_heading.text = "검색 결과 (0건)"
            no_res = wrapped_label(
                text="'%s' 에 해당하는 찬송가를 찾지 못했습니다." % q,
                font_size=dp(scale["item_title"]),
                font_name=FONT_BOLD if bold else FONT_REGULAR,
                bold=bold,
                color=theme["muted"],
                size_hint_y=None,
                height=dp(130),
            )
            self.results_grid.add_widget(no_res)
            return

        shown = matches[:30]
        self.list_heading.text = "검색 결과 (%d건)" % len(matches)
        for name, uri_str in shown:
            num, title, ext = split_hymn_name(name)
            self.results_grid.add_widget(
                HymnRowButton(
                    hymn_num=num,
                    hymn_title=title,
                    ext_label=ext,
                    theme=theme,
                    scale=scale,
                    bold_mode=bold,
                    on_pick=lambda n=name, u=uri_str: self.open_file(n, u),
                )
            )

    def search_hymn(self, *args):
        if self.busy:
            return

        query = self.entry.text.strip()
        if not query:
            self.show_message("입력 안내", "찬송가 번호 또는 제목을 입력하세요.")
            return

        if not self.folder_uri:
            self.show_message(
                "폴더 설정 필요",
                "먼저 상단 [설정] → [찬송가 폴더 설정]을 눌러\n찬송가 폴더를 선택하세요."
            )
            return

        if self.index is not None:
            results = self.rank(self.index, query)
            self.search_done(results, None)
            return

        self.busy = True
        self.status.text = "찬송가 검색 중..."
        threading.Thread(
            target=self.search_worker,
            args=(query,),
            daemon=True
        ).start()

    def search_worker(self, query):
        results = []
        error = None
        try:
            if self.index is None:
                self.index = self.build_index(self.folder_uri)
            results = self.rank(self.index, query)
        except Exception as e:
            error = str(e)
        finally:
            detach()
        self.search_done(results, error)

    @mainthread
    def search_done(self, results, error):
        self.busy = False

        if error:
            self.status.text = "검색 오류"
            self.show_message("검색 오류", error)
            return

        self.header_sub.text = self.get_status_summary()
        self.refresh_visible_list(self.entry.text)

        if not results:
            self.status.text = "검색 결과 없음"
            self.show_message("검색 결과", "해당 찬송가를 찾을 수 없습니다.")
            return

        name, uri_string = results[0]
        if self.settings.get("auto_launch", True):
            if len(results) > 1:
                self.status.text = "실행: %s (외 %d건)" % (name, len(results) - 1)
            else:
                self.status.text = "실행: " + name
            self.open_file(name, uri_string)
        else:
            self.status.text = "%d건 검색됨 · 목록에서 터치하여 실행" % len(results)

    # --------------------------------
    # 검색어 비교 및 정렬
    # --------------------------------

    def normalize(self, text):
        return "".join(text.lower().split())

    def match_score(self, name, query):
        stem = os.path.splitext(name)[0]
        q = self.normalize(query)

        if q.isdigit():
            num = int(q)
            m = re.match(r"\s*(\d+)", stem)
            if m and int(m.group(1)) == num:
                return 0
            if any(int(n) == num for n in re.findall(r"\d+", stem)):
                return 1
            return None

        s = self.normalize(stem)
        if s == q:
            return 0
        if s.startswith(q):
            return 1
        if q in s:
            return 2
        return None

    def rank(self, index, query):
        scored = []
        for name, uri_string in index:
            score = self.match_score(name, query)
            if score is not None:
                scored.append((score, name, uri_string))
        scored.sort(key=lambda t: (t[0], t[1]))
        return [(name, uri) for _, name, uri in scored]

    # --------------------------------
    # 폴더 전체 목록 읽기
    # --------------------------------

    def build_index(self, tree_uri_string):
        index = []
        tree_uri = Uri.parse(tree_uri_string)
        resolver = PythonActivity.mActivity.getContentResolver()
        root_doc_id = DocumentsContract.getTreeDocumentId(tree_uri)
        children_uri = DocumentsContract.buildChildDocumentsUriUsingTree(
            tree_uri,
            root_doc_id
        )
        self.walk_documents(resolver, tree_uri, children_uri, index)
        index.sort(key=lambda t: t[0])
        return index

    def walk_documents(self, resolver, tree_uri, children_uri, index, depth=0):
        if depth > 20:
            return

        projection = [
            Document.COLUMN_DOCUMENT_ID,
            Document.COLUMN_DISPLAY_NAME,
            Document.COLUMN_MIME_TYPE
        ]
        cursor = resolver.query(children_uri, projection, None, None, None)
        if cursor is None:
            return

        try:
            id_col = cursor.getColumnIndex(Document.COLUMN_DOCUMENT_ID)
            name_col = cursor.getColumnIndex(Document.COLUMN_DISPLAY_NAME)
            mime_col = cursor.getColumnIndex(Document.COLUMN_MIME_TYPE)

            while cursor.moveToNext():
                doc_id = cursor.getString(id_col)
                name = cursor.getString(name_col)
                mime = cursor.getString(mime_col)

                if not name:
                    continue

                if mime == Document.MIME_TYPE_DIR:
                    child_uri = DocumentsContract.buildChildDocumentsUriUsingTree(
                        tree_uri,
                        doc_id
                    )
                    self.walk_documents(
                        resolver,
                        tree_uri,
                        child_uri,
                        index,
                        depth + 1
                    )
                    continue

                lower_name = name.lower()
                if not (
                    lower_name.endswith(".pps")
                    or lower_name.endswith(".ppsx")
                ):
                    continue

                document_uri = DocumentsContract.buildDocumentUriUsingTree(
                    tree_uri,
                    doc_id
                )
                index.append((name, str(document_uri.toString())))
        finally:
            cursor.close()

    # --------------------------------
    # 파일 실행 및 최근 목록 기록
    # --------------------------------

    def record_recent(self, name, uri_string):
        recents = self.settings.get("recent_hymns", [])
        filtered = [item for item in recents if item[0] != name]
        filtered.insert(0, [name, uri_string])
        self.settings["recent_hymns"] = filtered[:8]
        self.save_settings()

    def open_file(self, name, uri_string):
        try:
            uri = Uri.parse(uri_string)
            mime = MIME_PPSX if name.lower().endswith(".ppsx") else MIME_PPS

            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(uri, mime)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

            self.record_recent(name, uri_string)
            self.status.text = "실행: " + name

            PythonActivity.mActivity.startActivity(intent)
        except Exception as e:
            self.show_message(
                "실행 오류",
                "찬송가 파일을 열 수 없습니다.\n"
                "(PPS를 열 수 있는 앱이 설치되어 있는지 확인하세요)\n\n"
                + str(e)
            )

    # --------------------------------
    # 메시지 창 (테마/큰 글씨 적용)
    # --------------------------------

    def show_message(self, title, message):
        theme = self.get_theme()
        scale = self.get_scale()
        bold = self.is_bold()

        modal = ModalView(
            size_hint=(0.84, None),
            height=dp(300),
            background="",
            background_color=(0, 0, 0, 0.65),
        )

        card = RoundedCard(
            bg_color=theme["surface"],
            border_color=theme["border"],
            radius=18,
            orientation="vertical",
            padding=dp(22),
            spacing=dp(16),
        )

        title_lb = Label(
            text=title,
            font_size=dp(scale["title"] - 4),
            font_name=FONT_BOLD,
            bold=True,
            color=theme["text"],
            size_hint_y=None,
            height=dp(38),
            halign="center",
            valign="middle",
        )
        title_lb.bind(size=lambda i, s: setattr(i, "text_size", s))
        card.add_widget(title_lb)

        msg_lb = wrapped_label(
            text=message,
            font_size=dp(scale["item_title"] - 2),
            font_name=FONT_BOLD if bold else FONT_REGULAR,
            bold=bold,
            color=theme["muted"],
        )
        card.add_widget(msg_lb)

        ok_btn = StyledButton(
            text="확인",
            font_size=dp(scale["button"] + 1),
            font_name=FONT_BOLD,
            bold=True,
            color=theme["accent_text"],
            bg_color=theme["accent"],
            down_color=theme["accent_down"],
            radius=12,
            size_hint_y=None,
            height=dp(54),
        )
        ok_btn.bind(on_release=lambda *_: modal.dismiss())
        card.add_widget(ok_btn)

        modal.add_widget(card)
        modal.open()


if __name__ == "__main__":
    HymnSearchApp().run()
