import io
import contextlib

from kivy.app import App
from kivy.lang import Builder
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, RoundedRectangle
from kivy.core.window import Window
from kivy.metrics import dp

from parser import parse, ParseError
from interpreter import Interpreter, TachioError

# ---- Tachio brand colors ----
BG = (0x15 / 255, 0x16 / 255, 0x1c / 255, 1)
PANEL = (0x1e / 255, 0x1f / 255, 0x26 / 255, 1)
EDITOR_BG = (0x20 / 255, 0x22 / 255, 0x2b / 255, 1)
CONSOLE_BG = (0x10 / 255, 0x11 / 255, 0x15 / 255, 1)
TEXT = (0.91, 0.91, 0.92, 1)
MUTED = (0.58, 0.58, 0.64, 1)
ACCENT1 = (1, 0x7a / 255, 0x3d / 255, 1)
ACCENT2 = (1, 0x4d / 255, 0x6d / 255, 1)
GREEN = (0x9b / 255, 0xe3 / 255, 0x8a / 255, 1)
ERROR = (1, 0x6a / 255, 0x6a / 255, 1)
BORDER = (0x2c / 255, 0x2e / 255, 0x3a / 255, 1)

SAMPLE_CODE = '''fn fib(n) {
    if n < 2 {
        n
    } else {
        fib(n - 1) + fib(n - 2)
    }
}

print("fib(10) =", fib(10))

let nums = [1, 2, 3, 4, 5]
let total = 0
let i = 0
while i < len(nums) {
    total = total + nums[i]
    i = i + 1
}
print("sum =", total)
'''


class GradientButton(Button):
    """A button with a Tachio-orange gradient-ish background (flat blend)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = (1, 1, 1, 1)
        self.bold = True
        with self.canvas.before:
            Color(*ACCENT1)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size


class TachioRoot(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)
        Window.clearcolor = BG

        # ---- header ----
        header = BoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(56),
            padding=(dp(14), dp(8)),
            spacing=dp(10),
        )
        with header.canvas.before:
            Color(*PANEL)
            self._header_rect = RoundedRectangle(pos=header.pos, size=header.size, radius=[0])
        header.bind(pos=self._update_header_rect, size=self._update_header_rect)

        title = Label(
            text="[b]Tachio[/b]",
            markup=True,
            color=ACCENT1,
            font_size=dp(20),
            halign="left",
            valign="middle",
        )
        title.bind(size=lambda *a: setattr(title, "text_size", title.size))

        run_btn = GradientButton(text="Run", size_hint=(None, 1), width=dp(90))
        run_btn.bind(on_release=self.run_code)

        header.add_widget(title)
        header.add_widget(run_btn)
        self.add_widget(header)

        # ---- editor ----
        editor_label = self._section_label("CODE")
        self.add_widget(editor_label)

        self.editor = TextInput(
            text=SAMPLE_CODE,
            background_color=EDITOR_BG,
            foreground_color=TEXT,
            cursor_color=ACCENT1,
            font_name="RobotoMono-Regular" if self._has_mono() else "Roboto",
            font_size=dp(13),
            padding=(dp(12), dp(10)),
            size_hint=(1, 0.5),
            background_normal="",
            background_active="",
        )
        self.add_widget(self.editor)

        # ---- output ----
        output_label = self._section_label("OUTPUT")
        self.add_widget(output_label)

        output_scroll = ScrollView(size_hint=(1, 0.5))
        with output_scroll.canvas.before:
            Color(*CONSOLE_BG)
            self._console_rect = RoundedRectangle(pos=output_scroll.pos, size=output_scroll.size, radius=[0])
        output_scroll.bind(pos=self._update_console_rect, size=self._update_console_rect)

        self.output = Label(
            text="Ready. Tap Run to execute your code.",
            color=MUTED,
            font_size=dp(13),
            halign="left",
            valign="top",
            padding=(dp(12), dp(10)),
            size_hint_y=None,
            markup=True,
        )
        self.output.bind(
            width=lambda *a: setattr(self.output, "text_size", (self.output.width, None)),
            texture_size=lambda *a: setattr(self.output, "height", max(self.output.texture_size[1], dp(40))),
        )
        output_scroll.add_widget(self.output)
        self.add_widget(output_scroll)

    def _has_mono(self):
        return False

    def _section_label(self, text):
        lbl = Label(
            text=text,
            color=MUTED,
            font_size=dp(11),
            size_hint=(1, None),
            height=dp(22),
            halign="left",
            valign="middle",
            padding=(dp(12), 0),
        )
        lbl.bind(size=lambda *a: setattr(lbl, "text_size", lbl.size))
        return lbl

    def _update_header_rect(self, instance, value):
        self._header_rect.pos = instance.pos
        self._header_rect.size = instance.size

    def _update_console_rect(self, instance, value):
        self._console_rect.pos = instance.pos
        self._console_rect.size = instance.size

    def run_code(self, *args):
        source = self.editor.text
        buf = io.StringIO()
        try:
            interpreter = Interpreter()
            with contextlib.redirect_stdout(buf):
                program = parse(source)
                interpreter.run(program)
            out = buf.getvalue()
            if out:
                self.output.text = self._escape(out)
                self.output.color = GREEN
            else:
                self.output.text = "(no output)"
                self.output.color = MUTED
        except (ParseError, TachioError) as e:
            out = buf.getvalue()
            text = self._escape(out)
            if text:
                text += "\n"
            text += f"[color=#ff6a6a]Error: {self._escape(str(e))}[/color]"
            self.output.text = text
            self.output.color = TEXT
        except Exception as e:
            self.output.text = f"[color=#ff6a6a]Unexpected error: {self._escape(str(e))}[/color]"
            self.output.color = TEXT

    @staticmethod
    def _escape(text):
        return text.replace("&", "&amp;").replace("[", "&bl;").replace("]", "&br;")


class TachioApp(App):
    def build(self):
        self.title = "Tachio"
        return TachioRoot(padding=dp(0), spacing=dp(4))


if __name__ == "__main__":
    TachioApp().run()
