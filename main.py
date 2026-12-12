import os
import json
import math
import logging
import re
import ssl
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from datetime import datetime
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import Color, Ellipse, RoundedRectangle, Line, Rectangle
from kivy.graphics.instructions import InstructionGroup
from kivy.metrics import dp, sp
from kivy.core.window import Window
from kivy.utils import platform
from kivy.clock import Clock

if platform == 'android':
    from jnius import autoclass, cast, PythonJavaClass, java_method
    from android.permissions import request_permissions, Permission

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CITIES_PATH = os.path.join(BASE_DIR, 'cities.json')
COUNTRIES_PATH = os.path.join(BASE_DIR, 'countries.json')

class _GPSListener(PythonJavaClass):
    __javainterfaces__ = ['android/location/LocationListener']
    __javacontext__ = 'app'
    def __init__(self, on_fix):
        super(_GPSListener, self).__init__()
        self.on_fix = on_fix
    @java_method('(Landroid/location/Location;)V')
    def onLocationChanged(self, location):
        lat = location.getLatitude()
        lon = location.getLongitude()
        if self.on_fix:
            Clock.schedule_once(lambda dt: self.on_fix(lat, lon), 0)
    @java_method('(Ljava/lang/String;II)V')
    def onStatusChanged(self, provider, status, extras): pass
    @java_method('(Ljava/lang/String;)V')
    def onProviderEnabled(self, provider): pass
    @java_method('(Ljava/lang/String;)V')
    def onProviderDisabled(self, provider): pass

_gps_listener = None
_android_lm = None

def get_region_name(lat, lon):
    lat = round(lat, 2)
    lon = round(lon, 2)
    if -90 <= lat <= 90 and -180 <= lon <= 180:
        if 23.0 <= lat <= 50.0 and -125.0 <= lon <= -115.0: return "Калифорния (California)"
        elif 25.0 <= lat <= 50.0 and -105.0 <= lon <= -95.0: return "Техас (Texas)"
        elif 25.0 <= lat <= 50.0 and -90.0 <= lon <= -80.0: return "Флорида (Florida)"
        elif 15.0 <= lat <= 25.0 and -105.0 <= lon <= -90.0: return "Мексика (Mexico)"
        elif 7.0 <= lat <= 15.0 and -85.0 <= lon <= -75.0: return "Центральная Америка (Central America)"
        elif -15.0 <= lat <= 7.0 and -85.0 <= lon <= -75.0: return "Колумбия (Colombia)"
        elif -5.0 <= lat <= 5.0 and -80.0 <= lon <= -70.0: return "Эквадор (Ecuador)"
        elif -15.0 <= lat <= 0.0 and -75.0 <= lon <= -65.0: return "Перу (Peru)"
        elif -25.0 <= lat <= -15.0 and -70.0 <= lon <= -60.0: return "Боливия (Bolivia)"
        elif -30.0 <= lat <= -15.0 and -55.0 <= lon <= -40.0: return "Бразилия юг (Southern Brazil)"
        elif -15.0 <= lat <= 5.0 and -60.0 <= lon <= -50.0: return "Бразилия север (Northern Brazil)"
        elif -15.0 <= lat <= 5.0 and -35.0 <= lon <= -10.0: return "Южная Атлантика (South Atlantic)"
        elif -25.0 <= lat <= -15.0 and -10.0 <= lon <= 15.0: return "Ангола (Angola)"
        elif -15.0 <= lat <= 0.0 and 8.0 <= lon <= 20.0: return "Конго (Congo)"
        elif 0.0 <= lat <= 15.0 and -5.0 <= lon <= 10.0: return "Гвинея (Guinea)"
        elif 10.0 <= lat <= 23.0 and 0.0 <= lon <= 15.0: return "Сахель/Чад (Sahel/Chad)"
        elif 10.0 <= lat <= 23.0 and 30.0 <= lon <= 45.0: return "Судан (Sudan)"
        elif 0.0 <= lat <= 15.0 and 35.0 <= lon <= 50.0: return "Эфиопия (Ethiopia)"
        elif 12.0 <= lat <= 25.0 and 42.0 <= lon <= 55.0: return "Йемен (Yemen)"
        elif 10.0 <= lat <= 25.0 and 55.0 <= lon <= 62.0: return "Оман (Oman)"
        elif 5.0 <= lat <= 25.0 and 62.0 <= lon <= 78.0: return "Аравийское море (Arabian Sea)"
        elif 5.0 <= lat <= 15.0 and 75.0 <= lon <= 85.0: return "Индия юг (Southern India)"
        elif 15.0 <= lat <= 25.0 and 72.0 <= lon <= 85.0: return "Индия север (Northern India)"
        elif 8.0 <= lat <= 25.0 and 85.0 <= lon <= 100.0: return "Бангладеш/Мьянма (Bangladesh/Myanmar)"
        elif 0.0 <= lat <= 15.0 and 95.0 <= lon <= 110.0: return "Суматра (Sumatra)"
        elif -10.0 <= lat <= 0.0 and 105.0 <= lon <= 120.0: return "Ява (Java)"
        elif 10.0 <= lat <= 25.0 and 100.0 <= lon <= 110.0: return "Таиланд (Thailand)"
        elif 10.0 <= lat <= 20.0 and 105.0 <= lon <= 115.0: return "Вьетнам (Vietnam)"
        elif 20.0 <= lat <= 30.0 and 110.0 <= lon <= 125.0: return "Южный Китай (Southern China)"
        elif 5.0 <= lat <= 20.0 and 120.0 <= lon <= 130.0: return "Филиппины (Philippines)"
        elif -15.0 <= lat <= -5.0 and 120.0 <= lon <= 145.0: return "Австралия север (Northern Australia)"
        elif -30.0 <= lat <= -15.0 and 145.0 <= lon <= 155.0: return "Австралия восток (Eastern Australia)"
        elif -25.0 <= lat <= -15.0 and 110.0 <= lon <= 120.0: return "Австралия запад (Western Australia)"
        elif -20.0 <= lat <= -5.0 and 45.0 <= lon <= 55.0: return "Мадагаскар (Madagascar)"
        elif -25.0 <= lat <= -20.0 and 35.0 <= lon <= 45.0: return "Мозамбик (Mozambique)"
        elif 35.0 <= lat <= 50.0 and 25.0 <= lon <= 40.0: return "Греция/Турция (Greece/Turkey)"
        elif 40.0 <= lat <= 55.0 and -10.0 <= lon <= 0.0: return "Испания/Португалия (Spain/Portugal)"
        elif 40.0 <= lat <= 50.0 and -5.0 <= lon <= 5.0: return "Франция (France)"
        elif 50.0 <= lat <= 60.0 and -10.0 <= lon <= 5.0: return "Британия (Britain)"
        elif 35.0 <= lat <= 50.0 and -80.0 <= lon <= -70.0: return "Вост. побережье США (US East Coast)"
        elif 30.0 <= lat <= 45.0 and -125.0 <= lon <= -115.0: return "Зап. побережье США (US West Coast)"
        elif -55.0 <= lat <= -35.0 and -75.0 <= lon <= -65.0: return "Патагония/Чили (Patagonia/Chile)"
        elif -55.0 <= lat <= -35.0 and -70.0 <= lon <= -55.0: return "Аргентина (Argentina)"
        elif -30.0 <= lat <= -20.0 and 25.0 <= lon <= 35.0: return "Зимбабве (Zimbabwe)"
        elif -35.0 <= lat <= -20.0 and 15.0 <= lon <= 30.0: return "Намибия (Namibia)"
        elif -35.0 <= lat <= -25.0 and 25.0 <= lon <= 35.0: return "ЮАР (South Africa)"
        elif 55.0 <= lat <= 70.0 and 30.0 <= lon <= 60.0: return "Север Европы/Россия (Northern Europe)"
        elif 45.0 <= lat <= 55.0 and 35.0 <= lon <= 55.0: return "Центральная Россия (Central Russia)"
        elif 45.0 <= lat <= 60.0 and 55.0 <= lon <= 90.0: return "Урал/Зап. Сибирь (Ural/West Siberia)"
        elif 50.0 <= lat <= 75.0 and 70.0 <= lon <= 90.0: return "Нижневартовск/Сибирь (Nizhnevartovsk/Siberia)"
        elif 45.0 <= lat <= 60.0 and 90.0 <= lon <= 120.0: return "Восточная Сибирь (Eastern Siberia)"
        elif 40.0 <= lat <= 55.0 and 120.0 <= lon <= 145.0: return "Дальний Восток (Far East)"
        elif 35.0 <= lat <= 45.0 and 135.0 <= lon <= 145.0: return "Япония (Japan)"
        elif 50.0 <= lat <= 60.0 and -135.0 <= lon <= -125.0: return "Аляска (Alaska)"
        elif 40.0 <= lat <= 60.0 and -140.0 <= lon <= -120.0: return "Канада запад (Western Canada)"
        elif 40.0 <= lat <= 55.0 and -100.0 <= lon <= -80.0: return "Центральная Канада (Central Canada)"
        elif 40.0 <= lat <= 50.0 and -95.0 <= lon <= -85.0: return "Великие равнины США (US Great Plains)"
        elif -30.0 <= lat <= 10.0 and -180.0 <= lon <= -80.0: return "Тихий океан (Pacific Ocean)"
        elif -45.0 <= lat <= 5.0 and -90.0 <= lon <= -35.0: return "Южная Америка (South America)"
        elif -30.0 <= lat <= 10.0 and -40.0 <= lon <= -10.0: return "Атлантический океан (Atlantic Ocean)"
        elif -30.0 <= lat <= 10.0 and -10.0 <= lon <= 40.0: return "Центральная Африка (Central Africa)"
        elif -30.0 <= lat <= 10.0 and 40.0 <= lon <= 110.0: return "Индийский океан (Indian Ocean)"
        elif -30.0 <= lat <= 10.0 and 110.0 <= lon <= 145.0: return "Юго-Восточная Азия (Southeast Asia)"
        elif -30.0 <= lat <= 10.0 and 145.0 <= lon <= 180.0: return "Тихий океан запад (West Pacific)"
        elif 10.0 <= lat <= 55.0 and -80.0 <= lon <= -10.0: return "Атлантика север (North Atlantic)"
        elif 10.0 <= lat <= 30.0 and -10.0 <= lon <= 50.0: return "Северная Африка (North Africa)"
        elif 10.0 <= lat <= 55.0 and 50.0 <= lon <= 100.0: return "Евразия юг (Southern Eurasia)"
        elif 30.0 <= lat <= 55.0 and -10.0 <= lon <= 50.0: return "Европа (Europe)"
        elif 30.0 <= lat <= 55.0 and 100.0 <= lon <= 145.0: return "Китай/Корея (China/Korea)"
        elif 30.0 <= lat <= 55.0 and -135.0 <= lon <= -100.0: return "Северная Америка запад (Western North America)"
        elif 30.0 <= lat <= 55.0 and -100.0 <= lon <= -70.0: return "Северная Америка восток (Eastern North America)"
        elif 55.0 <= lat <= 75.0 and -180.0 <= lon <= 180.0: return "Арктика (Arctic)"
        elif -90.0 <= lat <= -55.0 and -180.0 <= lon <= 180.0: return "Антарктида (Antarctica)"
        elif 53.0 <= lat <= 56.0 and 35.0 <= lon <= 39.0: return "Москва (Moscow)"
        elif 55.0 <= lat <= 65.0 and 60.0 <= lon <= 70.0: return "ХМАО/Сибирь (KhMAO/Siberia)"
        elif 40.0 <= lat <= 55.0 and 60.0 <= lon <= 75.0: return "Узбекистан (Uzbekistan)"
        elif 45.0 <= lat <= 55.0 and 20.0 <= lon <= 30.0: return "Украина (Ukraine)"
        elif 35.0 <= lat <= 50.0 and -120.0 <= lon <= -105.0: return "Запад США (Western USA)"
        elif 10.0 <= lat <= 18.0 and -90.0 <= lon <= -80.0: return "Карибское море (Caribbean Sea)"
        elif 0.0 <= lat <= 10.0 and -90.0 <= lon <= -75.0: return "Экваториальная Америка (Equatorial America)"
        elif 30.0 <= lat <= 38.0 and -15.0 <= lon <= 10.0: return "Средиземноморье (Mediterranean)"
        elif 5.0 <= lat <= 30.0 and 10.0 <= lon <= 30.0: return "Центральная Сахара (Central Sahara)"
        elif 30.0 <= lat <= 40.0 and 30.0 <= lon <= 45.0: return "Ближний Восток (Middle East)"
        elif 15.0 <= lat <= 27.0 and 45.0 <= lon <= 55.0: return "Центральная Аравия (Central Arabia)"
        elif 15.0 <= lat <= 28.0 and 65.0 <= lon <= 75.0: return "Пакистан (Pakistan)"
        elif 30.0 <= lat <= 40.0 and 105.0 <= lon <= 120.0: return "Центральный Китай (Central China)"
    return "Индийский океан (Indian Ocean)"

BG = (0.047, 0.055, 0.071, 1)
CARD = (0.086, 0.102, 0.125, 1)
CARD2 = (0.118, 0.137, 0.169, 1)
CARD_ZENITH = (0.067, 0.096, 0.153, 1)
CARD_RESULT = (0.141, 0.114, 0.045, 1)
CARD_DATA = (0.059, 0.110, 0.082, 1)
FRAME = (0.0, 0.812, 1.0, 1)
ACCENT = (1.0, 0.84, 0.04, 1)
TEXT = (0.95, 0.96, 0.98, 1)
MUTED = (0.55, 0.60, 0.68, 1)
GREEN = (0.22, 0.78, 0.36, 1)
BLUE = (0.24, 0.55, 1.0, 1)
RED = (1.0, 0.30, 0.26, 1)


class LeftLabel(Label):
    def __init__(self, **kwargs):
        kwargs.setdefault('halign', 'left')
        kwargs.setdefault('valign', 'middle')
        kwargs.setdefault('size_hint_y', None)
        super().__init__(**kwargs)
        self.bind(width=self._sync_text_size)
        self._sync_text_size(self, self.width)

    def _sync_text_size(self, inst, width):
        self.text_size = (width, None)


class WrapLabel(Label):
    def __init__(self, **kwargs):
        kwargs.setdefault('halign', 'left')
        kwargs.setdefault('valign', 'middle')
        kwargs.setdefault('size_hint_y', None)
        super().__init__(**kwargs)
        self.bind(width=self._sync_layout, texture_size=self._sync_layout)
        self._sync_layout()

    def _sync_layout(self, *args):
        if self.width <= 0:
            return
        self.text_size = (self.width, None)
        self.height = max(dp(20), self.texture_size[1] + dp(4))


class FixedWrapLabel(Label):
    """Многострочный текст с постоянной высотой: блок не прыгает при смене текста."""

    def __init__(self, fixed_height=None, **kwargs):
        kwargs.setdefault('halign', 'left')
        kwargs.setdefault('valign', 'middle')
        kwargs.setdefault('size_hint_y', None)
        self._fixed_height = fixed_height if fixed_height is not None else dp(42)
        super().__init__(**kwargs)
        self.bind(width=self._sync_layout)
        self._sync_layout()

    def _sync_layout(self, *args):
        if self.width <= 0:
            return
        self.text_size = (self.width, None)
        self.height = self._fixed_height


class SectionTitle(LeftLabel):
    def __init__(self, **kwargs):
        kwargs.setdefault('font_size', sp(12))
        kwargs.setdefault('bold', True)
        kwargs.setdefault('color', MUTED)
        kwargs.setdefault('height', dp(18))
        super().__init__(**kwargs)


class ScreenFrame(Widget):
    """Тонкая ярко-голубая рамка по краю окна приложения."""

    def __init__(self, **kwargs):
        kwargs.setdefault('size_hint', (1, 1))
        super().__init__(**kwargs)
        with self.canvas:
            Color(*FRAME)
            self._line = Line(width=dp(1.5))
        self.bind(pos=self._redraw, size=self._redraw)
        self._redraw()

    def _redraw(self, *args):
        w = dp(1.5)
        self._line.rectangle = (
            self.x + w / 2.0,
            self.y + w / 2.0,
            max(0, self.width - w),
            max(0, self.height - w),
        )


class LongShadowTitle(Widget):
    """Заголовок ShadowCalc с длинной светлой тенью позади букв."""

    LAYERS = 50
    STEP_X = dp(0.8)
    STEP_Y = dp(0.48)
    SHADOW_COLOR = (0.72, 0.93, 1.0, 0.08)

    def __init__(self, **kwargs):
        kwargs.setdefault('size_hint_y', None)
        kwargs.setdefault('height', dp(44))
        super().__init__(**kwargs)
        self._copies = []
        for i in range(self.LAYERS, 0, -1):
            lbl = Label(
                text='Shadow', markup=False, bold=True, font_size=sp(28),
                color=self.SHADOW_COLOR, halign='left', valign='middle',
                size_hint=(None, None),
            )
            self._copies.append((i, lbl))
            self.add_widget(lbl)
        self._main = Label(
            text='[color=eff3fa]Shadow[/color][color=ffd60a]Calc[/color]',
            markup=True, bold=True, font_size=sp(28),
            halign='left', valign='middle', size_hint=(None, None),
        )
        self.add_widget(self._main)
        self.bind(pos=self._layout, size=self._layout)
        self._layout()

    def _layout(self, *args):
        if self.width <= 0:
            return
        w, h = self.width, self.height
        for i, lbl in self._copies:
            lbl.text_size = (w, h)
            lbl.size = (w, h)
            lbl.pos = (self.x + i * self.STEP_X, self.y + i * self.STEP_Y)
        self._main.text_size = (w, h)
        self._main.size = (w, h)
        self._main.pos = self.pos


class Card(BoxLayout):
    def __init__(self, bg=CARD, **kwargs):
        self._bg = bg
        kwargs.setdefault('orientation', 'vertical')
        kwargs.setdefault('padding', dp(14))
        kwargs.setdefault('spacing', dp(10))
        kwargs.setdefault('size_hint_y', None)
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, minimum_height=self._sync_height)
        self._sync_height()
        self._redraw()

    def _sync_height(self, *args):
        self.height = self.minimum_height

    def _redraw(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self._bg)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(16)])


class ExpandableSection(BoxLayout):
    """Сворачиваемый раздел справки: заголовок-кнопка + скрываемое тело."""
    def __init__(self, title, body, **kwargs):
        super().__init__(orientation='vertical', spacing=dp(6), size_hint_y=None, **kwargs)
        self._open = False
        self._title = title
        self.header = RoundedButton(text='%s  (показать)' % title, bg=CARD2, fg=TEXT, font_size=sp(15))
        self.header.bind(on_press=self._toggle)
        self.add_widget(self.header)
        self._clip = BoxLayout(orientation='vertical', size_hint_y=None, height=0, opacity=0)
        self.body = WrapLabel(text=body, font_size=sp(14), color=TEXT)
        self._clip.add_widget(self.body)
        self.add_widget(self._clip)
        self._sync_height()

    def _toggle(self, *args):
        self._open = not self._open
        self.header.text = '%s  (%s)' % (self._title, 'скрыть' if self._open else 'показать')
        if self._open:
            self._clip.height = self.body.height
            self._clip.opacity = 1
        else:
            self._clip.height = 0
            self._clip.opacity = 0
        Clock.schedule_once(self._sync_height, -0.01)
        Clock.schedule_once(self._notify_parent_height, -0.01)

    def _sync_height(self, *args):
        self.height = self.minimum_height
        self.size_hint_y = None

    def _notify_parent_height(self, *args):
        p = self.parent
        while p is not None:
            if hasattr(p, '_sync_self_height'):
                p._sync_self_height()
            try:
                p.height = p.minimum_height
            except Exception:
                pass
            p = p.parent

    def _sync_height(self, *args):
        self.height = self.minimum_height


class RoundedButton(Button):
    def __init__(self, bg=CARD2, fg=TEXT, radius=None, **kwargs):
        self._bg = bg
        self._radius = radius if radius is not None else dp(12)
        kwargs.setdefault('background_normal', '')
        kwargs.setdefault('background_color', (0, 0, 0, 0))
        kwargs.setdefault('color', fg)
        kwargs.setdefault('font_size', sp(15))
        kwargs.setdefault('bold', True)
        kwargs.setdefault('size_hint_y', None)
        kwargs.setdefault('height', dp(46))
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, state=self._redraw, disabled=self._redraw)
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        col = self._bg
        if self.disabled:
            col = (col[0] * 0.45, col[1] * 0.45, col[2] * 0.45, 1)
        elif self.state == 'down':
            col = (col[0] * 0.78, col[1] * 0.78, col[2] * 0.78, 1)
        with self.canvas.before:
            Color(*col)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])


class SegToggle(ToggleButton):
    def __init__(self, **kwargs):
        kwargs.setdefault('background_normal', '')
        kwargs.setdefault('background_color', (0, 0, 0, 0))
        kwargs.setdefault('font_size', sp(14))
        kwargs.setdefault('bold', True)
        kwargs.setdefault('size_hint_y', None)
        kwargs.setdefault('height', dp(46))
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, state=self._redraw)
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        on = self.state == 'down'
        with self.canvas.before:
            Color(*(ACCENT if on else CARD2))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])
        self.color = (0, 0, 0, 1) if on else TEXT


class RoundedInput(TextInput):
    def __init__(self, **kwargs):
        kwargs.setdefault('multiline', False)
        kwargs.setdefault('font_size', sp(16))
        kwargs.setdefault('background_normal', '')
        kwargs.setdefault('background_active', '')
        kwargs.setdefault('background_disabled_normal', '')
        kwargs.setdefault('background_color', (0, 0, 0, 0))
        kwargs.setdefault('foreground_color', TEXT)
        kwargs.setdefault('disabled_foreground_color', (0.78, 0.82, 0.88, 1))
        kwargs.setdefault('cursor_color', ACCENT)
        kwargs.setdefault('hint_text_color', MUTED)
        kwargs.setdefault('padding', [dp(12), dp(12), dp(12), dp(12)])
        kwargs.setdefault('size_hint_y', None)
        kwargs.setdefault('height', dp(52))
        super().__init__(**kwargs)
        # Свой фон рисуем отдельной группой ПЕРЕД инструкциями style.kv.
        # Нельзя чистить canvas.before целиком: там лежит Color для текста
        # и курсора. Из-за этого текст пропадал, пока поле в фокусе.
        self._bg_group = InstructionGroup()
        self.canvas.before.insert(0, self._bg_group)
        self.bind(pos=self._redraw, size=self._redraw, focus=self._redraw, disabled=self._redraw)
        self._redraw()

    def _redraw(self, *args):
        self._bg_group.clear()
        self._bg_group.add(Color(*CARD2))
        self._bg_group.add(RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)]))
        if self.focus:
            self._bg_group.add(Color(*ACCENT))
            self._bg_group.add(Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(12)), width=dp(1.2)))


class RoundYellowButton(Button):
    def __init__(self, **kwargs):
        kwargs.setdefault('background_normal', '')
        kwargs.setdefault('background_color', (0, 0, 0, 0))
        kwargs.setdefault('color', (0, 0, 0, 1))
        kwargs.setdefault('font_size', sp(21))
        kwargs.setdefault('bold', True)
        kwargs.setdefault('halign', 'center')
        kwargs.setdefault('valign', 'middle')
        kwargs.setdefault('size_hint', (None, None))
        kwargs.setdefault('size', (dp(150), dp(150)))
        super().__init__(**kwargs)
        self.bind(pos=self.update_canvas, size=self.update_canvas, state=self.update_canvas)
        self.update_canvas()

    def update_canvas(self, *args):
        self.canvas.before.clear()
        s = min(self.width, self.height)
        if s <= dp(4):
            return
        cx = self.x + (self.width - s) / 2
        cy = self.y + (self.height - s) / 2
        down = getattr(self, 'state', 'normal') == 'down'
        with self.canvas.before:
            Color(0, 0, 0, 0.35)
            Ellipse(pos=(cx, cy - dp(4)), size=(s, s))
            Color(*(ACCENT if not down else (0.88, 0.72, 0.0, 1)))
            Ellipse(pos=(cx, cy), size=(s, s))
            Color(1, 1, 1, 0.28)
            Line(circle=(cx + s / 2, cy + s / 2, s / 2 - dp(2)), width=dp(1.5))
        self.text_size = (self.width - dp(18), self.height)

class ShadowCalcApp(App):
    def _setup_logging(self):
        try:
            path = os.path.join(self.user_data_dir, 'shadowcalc.log')
            handler = logging.FileHandler(path, mode='a', encoding='utf-8')
            handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
            logging.getLogger('kivy').addHandler(handler)
            self._log_handler = handler
        except Exception:
            pass

    def _install_crash_hook(self):
        def hook(exc_type, exc_value, exc_tb):
            try:
                path = os.path.join(self.user_data_dir, 'crash.log')
                with open(path, 'a', encoding='utf-8') as f:
                    f.write('\n--- %s ---\n' % datetime.now().isoformat())
                    traceback.print_exception(exc_type, exc_value, exc_tb, file=f)
            except Exception:
                pass
            sys.__excepthook__(exc_type, exc_value, exc_tb)
        sys.excepthook = hook

    def build(self):
        self.title = 'ShadowCalc'
        self._setup_logging()
        self._install_crash_hook()
        Window.clearcolor = BG
        self.my_lat, self.my_lon = 60.92, 76.60
        self.gps_fixed = False
        self.manual_override = False
        self.cities = []
        self.city_keys = []
        self.countries = {}
        self._update_busy = False
        self._pending_apk_uri = None
        self._pending_apk_version = ''
        if platform == 'android':
            try: request_permissions([Permission.ACCESS_FINE_LOCATION, Permission.ACCESS_COARSE_LOCATION])
            except: pass

        root = FloatLayout(size_hint=(1, 1))
        self.root = root
        scroll = ScrollView(size_hint=(1, 1), bar_width=dp(2), bar_color=(1, 1, 1, 0.15))
        page = BoxLayout(orientation='vertical', padding=[dp(16), dp(18), dp(16), dp(24)], spacing=dp(12), size_hint_y=None)
        page.bind(minimum_height=page.setter('height'))

        header = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(2))
        header.bind(minimum_height=header.setter('height'))
        header.add_widget(LongShadowTitle())
        header.add_widget(LeftLabel(text='Высота Солнца над плоской Землёй', font_size=sp(13), color=MUTED, height=dp(20)))
        page.add_widget(header)

        zen = Card(bg=CARD_ZENITH)
        zen.add_widget(SectionTitle(text='ЗЕНИТ СОЛНЦА'))
        self.lbl_zenith_info = WrapLabel(text='Определение зенита...', font_size=sp(17), bold=True, color=TEXT)
        zen.add_widget(self.lbl_zenith_info)
        page.add_widget(zen)
        Clock.schedule_once(lambda dt: self.update_zenith(), 0.1)

        res = Card(bg=CARD_RESULT)
        res.add_widget(SectionTitle(text='РЕЗУЛЬТАТ'))
        anchor = AnchorLayout(anchor_x='center', anchor_y='center', size_hint_y=None, height=dp(150))
        self.calc_btn = RoundYellowButton(text='РАСЧЁТ')
        self.calc_btn.bind(on_press=self.on_calc)
        anchor.add_widget(self.calc_btn)
        res.add_widget(anchor)
        self.txt_result = WrapLabel(text='Расстояние до места - зенита солнца (D): —\nВысота (H): ожидание тени', markup=True, font_size=sp(16), bold=True, color=TEXT)
        res.add_widget(self.txt_result)
        page.add_widget(res)

        data = Card(bg=CARD_DATA)
        data.add_widget(SectionTitle(text='ДАННЫЕ ИЗМЕРИТЕЛЯ'))
        self.lbl_loc = FixedWrapLabel(text='GPS: ожидание сигнала', font_size=sp(15), bold=True, color=GREEN, fixed_height=dp(42))
        data.add_widget(self.lbl_loc)

        self.city_input = RoundedInput(hint_text='Город — начните вводить название')
        self.city_input.bind(text=self.on_city_input)
        data.add_widget(self.city_input)

        self.sugg_box = BoxLayout(orientation='vertical', spacing=dp(6), size_hint_y=None, height=0)
        data.add_widget(self.sugg_box)

        self.lbl_city_hint = LeftLabel(text='Загрузка базы городов...', font_size=sp(12), color=MUTED, height=dp(18))
        data.add_widget(self.lbl_city_hint)

        row = BoxLayout(orientation='horizontal', spacing=dp(8), size_hint_y=None, height=dp(46))
        self.btn_manual = RoundedButton(text='Вручную', bg=CARD2, fg=TEXT, font_size=sp(14))
        self.btn_manual.bind(on_press=self.toggle_manual)
        self.btn_retry = RoundedButton(text='Поиск GPS', bg=(0.10, 0.30, 0.48, 1), fg=TEXT, font_size=sp(14))
        self.btn_retry.bind(on_press=lambda x: self.retry_gps())
        row.add_widget(self.btn_manual)
        row.add_widget(self.btn_retry)
        data.add_widget(row)

        self.manual_box = BoxLayout(orientation='vertical', spacing=dp(8), size_hint_y=None, height=0, opacity=0, disabled=True)
        mrow = BoxLayout(orientation='horizontal', spacing=dp(8), size_hint_y=None, height=dp(52))
        self.manual_lat = RoundedInput(hint_text='Широта', input_filter='float')
        self.manual_lon = RoundedInput(hint_text='Долгота', input_filter='float')
        mrow.add_widget(self.manual_lat)
        mrow.add_widget(self.manual_lon)
        self.btn_apply = RoundedButton(text='Применить координаты', bg=(0.10, 0.42, 0.22, 1), fg=TEXT, font_size=sp(14))
        self.btn_apply.bind(on_press=self.apply_manual)
        self.manual_box.add_widget(mrow)
        self.manual_box.add_widget(self.btn_apply)
        data.add_widget(self.manual_box)

        pole = BoxLayout(orientation='horizontal', spacing=dp(8), size_hint_y=None, height=dp(46))
        self.btn_std = SegToggle(text='Шест 1 м', state='down', group='pole')
        self.btn_custom = SegToggle(text='Свой шест', state='normal', group='pole')
        self.btn_std.bind(on_press=self.toggle_pole)
        self.btn_custom.bind(on_press=self.toggle_pole)
        pole.add_widget(self.btn_std)
        pole.add_widget(self.btn_custom)
        data.add_widget(pole)

        data.add_widget(LeftLabel(text='Высота шеста, м', font_size=sp(13), color=MUTED, height=dp(18)))
        self.h_input = RoundedInput(text='1.0', disabled=True, font_size=sp(20), input_filter='float', hint_text='например 1.5')
        data.add_widget(self.h_input)

        data.add_widget(LeftLabel(text='Длина тени, м', font_size=sp(13), color=MUTED, height=dp(18)))
        self.l_input = RoundedInput(hint_text='длина тени, м', font_size=sp(14), input_filter='float')
        data.add_widget(self.l_input)
        page.add_widget(data)

        upd = Card(bg=CARD2)
        upd.add_widget(SectionTitle(text='ОБНОВЛЕНИЕ'))
        self.btn_update = RoundedButton(text='Проверить обновление', bg=(0.20, 0.55, 0.85, 1), fg=(1, 1, 1, 1), font_size=sp(15))
        self.btn_update.bind(on_press=self.open_update)
        upd.add_widget(self.btn_update)
        self.lbl_update_status = WrapLabel(text='Обновление скачивается и устанавливается автоматически', font_size=sp(12), color=MUTED)
        upd.add_widget(self.lbl_update_status)
        self.btn_rollback = RoundedButton(text='Откатить на %s' % self._prev_version(), bg=(0.30, 0.22, 0.10, 1), fg=TEXT, font_size=sp(14))
        self.btn_rollback.bind(on_press=self.open_rollback)
        upd.add_widget(self.btn_rollback)
        upd.add_widget(LeftLabel(text='Версия: %s  ·  архив на GitHub' % self.app_version(), font_size=sp(12), color=MUTED, height=dp(18)))
        page.add_widget(upd)

        help_card = Card(bg=CARD2)
        help_card.add_widget(SectionTitle(text='СПРАВКА'))
        self.btn_help_how = RoundedButton(text='Как это работает', bg=(0.20, 0.45, 0.65, 1), fg=(1, 1, 1, 1), font_size=sp(14))
        self.btn_help_how.bind(on_press=lambda x: self.open_help('how'))
        help_card.add_widget(self.btn_help_how)
        self.btn_help_usage = RoundedButton(text='Как пользоваться программой', bg=(0.20, 0.45, 0.65, 1), fg=(1, 1, 1, 1), font_size=sp(14))
        self.btn_help_usage.bind(on_press=lambda x: self.open_help('usage'))
        help_card.add_widget(self.btn_help_usage)
        self.btn_help_new = RoundedButton(text='Что нового', bg=(0.20, 0.45, 0.65, 1), fg=(1, 1, 1, 1), font_size=sp(14))
        self.btn_help_new.bind(on_press=lambda x: self.open_help('new'))
        help_card.add_widget(self.btn_help_new)
        self.btn_feedback = RoundedButton(text='Ваши предложения', bg=(0.45, 0.35, 0.15, 1), fg=(1, 1, 1, 1), font_size=sp(14))
        self.btn_feedback.bind(on_press=self.open_feedback)
        help_card.add_widget(self.btn_feedback)
        page.add_widget(help_card)

        scroll.add_widget(page)

        root.add_widget(scroll)
        root.add_widget(ScreenFrame())
        Clock.schedule_once(lambda dt: self.start_gps(), 0.5)
        Clock.schedule_once(lambda dt: self.load_cities(), 0.2)
        return root

    def load_cities(self):
        def worker():
            cities, keys, countries = [], [], {}
            try:
                with open(CITIES_PATH, 'r', encoding='utf-8') as f:
                    cities = json.load(f)
                for c in cities:
                    keys.append((str(c[0]).lower(), str(c[1]).lower(), str(c[6]).lower()))
            except Exception:
                cities, keys = [], []
            try:
                with open(COUNTRIES_PATH, 'r', encoding='utf-8') as f:
                    countries = json.load(f)
            except Exception:
                countries = {}
            def apply(dt):
                self.cities = cities
                self.city_keys = keys
                self.countries = countries
                if cities:
                    self.lbl_city_hint.text = 'Городов в базе: %d' % len(cities)
                    if self.gps_fixed and not self.manual_override:
                        c = self.nearest_city(self.my_lat, self.my_lon)
                        if c:
                            self.lbl_loc.text = 'GPS: %s (%s), %s\n(%.4f°, %.4f°)' % (
                                c[0], c[1], self.country_name(c[2]), self.my_lat, self.my_lon)
                else:
                    self.lbl_city_hint.text = 'База городов не найдена'
            Clock.schedule_once(apply, 0)
        threading.Thread(target=worker, daemon=True).start()

    def country_name(self, code):
        return self.countries.get(code, code)

    def clear_suggestions(self):
        self.sugg_box.clear_widgets()
        self.sugg_box.height = 0

    def on_city_input(self, inst, text):
        q = (text or '').strip().lower()
        self.clear_suggestions()
        if len(q) < 2 or not self.cities:
            return
        starts, contains = [], []
        keys = self.city_keys
        for i in range(len(keys)):
            k = keys[i]
            if k[0].startswith(q) or k[1].startswith(q) or k[2].startswith(q):
                starts.append(i)
                if len(starts) >= 8:
                    break
            elif len(contains) < 8 and (q in k[0] or q in k[1] or q in k[2]):
                contains.append(i)
        self.show_suggestions(starts if starts else contains)

    def show_suggestions(self, indexes):
        self.sugg_box.clear_widgets()
        for i in indexes:
            c = self.cities[i]
            btn = RoundedButton(text='%s (%s) — %s' % (c[0], c[1], self.country_name(c[2])),
                                bg=(0.12, 0.18, 0.28, 1), fg=TEXT, font_size=sp(13), bold=False,
                                height=dp(44))
            btn.bind(on_press=lambda inst, c=c: self.select_city(c))
            self.sugg_box.add_widget(btn)
        self.sugg_box.height = dp(50) * len(indexes)

    def select_city(self, c):
        self.my_lat, self.my_lon = c[3], c[4]
        self.gps_fixed = True
        self.manual_override = True
        self.btn_retry.text = 'Поиск GPS'
        self.lbl_loc.text = 'Город: %s (%s), %s\n(%.4f°, %.4f°)' % (c[0], c[1], self.country_name(c[2]), c[3], c[4])
        self.lbl_loc.color = (1, 0.8, 0, 1)
        self.city_input.text = ''
        self.clear_suggestions()
        self.calc()

    def nearest_city(self, lat, lon):
        best, best_d = None, None
        if not self.cities:
            return None
        coslat = math.cos(math.radians(lat))
        for c in self.cities:
            dlat = c[3] - lat
            dlon = (c[4] - lon) * coslat
            d = dlat * dlat + dlon * dlon
            if best_d is None or d < best_d:
                best_d, best = d, c
        return best

    def toggle_pole(self, inst):
        if self.btn_custom.state == 'down':
            self.h_input.disabled = False
            self.h_input.text = ''
        else:
            self.h_input.text = '1.0'
            self.h_input.disabled = True

    def toggle_manual(self, inst):
        if self.manual_box.opacity == 0:
            self.manual_box.opacity = 1
            self.manual_box.disabled = False
            self.manual_box.height = dp(106)
            self.manual_lat.text = str(self.my_lat)
            self.manual_lon.text = str(self.my_lon)
        else:
            self.manual_box.opacity = 0
            self.manual_box.disabled = True
            self.manual_box.height = 0

    def apply_manual(self, inst):
        try:
            lat = float(self.manual_lat.text)
            lon = float(self.manual_lon.text)
            if -90<=lat<=90 and -180<=lon<=180:
                self.my_lat = lat
                self.my_lon = lon
                self.gps_fixed = True
                self.btn_retry.text = 'Поиск GPS'
                c = self.nearest_city(lat, lon)
                if c:
                    self.lbl_loc.text = 'Ввод: %s (%s), %s\n(%.4f°, %.4f°)' % (c[0], c[1], self.country_name(c[2]), lat, lon)
                else:
                    self.lbl_loc.text = 'GPS: Ручной ввод\n(%.4f°, %.4f°)' % (lat, lon)
                self.lbl_loc.color = (1,0.8,0,1)
                self.calc()
        except: pass

    def start_gps(self):
        if platform!='android' or self.gps_fixed: return
        global _gps_listener, _android_lm
        self.lbl_loc.text = 'GPS: ожидание сигнала'
        self.lbl_loc.color = GREEN
        self.btn_retry.text = 'Поиск...'
        try:
            Context = autoclass('android.content.Context')
            Looper = autoclass('android.os.Looper')
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            lm = PythonActivity.mActivity.getSystemService(Context.LOCATION_SERVICE)
            _android_lm = cast('android.location.LocationManager', lm)
            last = _android_lm.getLastKnownLocation('gps')
            if last is None: last = _android_lm.getLastKnownLocation('network')
            if last and (last.getLatitude()!=0 or last.getLongitude()!=0):
                self.got_fix(last.getLatitude(), last.getLongitude())
                return
            if _gps_listener is None:
                _gps_listener = _GPSListener(self.got_fix)
            _android_lm.requestLocationUpdates('gps', 2000, 0, _gps_listener, Looper.getMainLooper())
        except:
            self.lbl_loc.text = 'GPS: Ошибка'
            self.lbl_loc.color = (1,0.3,0.3,1)
            self.btn_retry.text = 'Поиск GPS'

    def got_fix(self, lat, lon):
        self.my_lat, self.my_lon = lat, lon
        self.gps_fixed = True
        self.btn_retry.text = 'Поиск GPS'
        c = self.nearest_city(lat, lon)
        if c:
            self.lbl_loc.text = 'GPS: %s (%s), %s\n(%.4f°, %.4f°)' % (c[0], c[1], self.country_name(c[2]), lat, lon)
        else:
            self.lbl_loc.text = 'GPS: Получены\n(%.4f°, %.4f°)' % (lat, lon)
        self.lbl_loc.color = (0.2,1,0.2,1)
        self.calc()

    def retry_gps(self):
        global _android_lm, _gps_listener
        self.gps_fixed = False
        self.lbl_loc.text = 'GPS: ожидание сигнала'
        self.lbl_loc.color = GREEN
        self.btn_retry.text = 'Поиск...'
        if platform=='android' and _android_lm and _gps_listener:
            try: _android_lm.removeUpdates(_gps_listener)
            except: pass
        Clock.schedule_once(lambda dt: self.start_gps(), 0.3)

    def update_zenith(self):
        from datetime import timezone
        n = datetime.now(timezone.utc)
        day = n.timetuple().tm_yday
        zl = 23.45 * math.sin(math.radians(360/365*(284+day)))
        zh = 15.0*(12.0 - (n.hour + n.minute/60.0))
        if zh>180: zh-=360
        elif zh<-180: zh+=360
        self.zen_lat, self.zen_lon = zl, zh
        self.lbl_zenith_info.text = f'Зенит над: {get_region_name(zl,zh)}\n({zl:.2f}°, {zh:.2f}°)'

    def on_calc(self, inst):
        self.update_zenith()
        self.calc()

    ROLLBACK_PACKAGE = 'org.test.shadowcalc19'
    ROLLBACK_URL = 'https://github.com/YanLeonov/shadowcalc-builder/releases/download/archive/shadowcalc19-0.1.19-arm64-v8a-debug.apk'
    UPDATE_API = 'https://api.github.com/repos/YanLeonov/shadowcalc-builder/releases/latest'
    UPDATE_PAGE = 'https://github.com/YanLeonov/shadowcalc-builder/releases/latest'

    def app_version(self):
        try:
            if platform == 'android':
                from jnius import autoclass
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                pm = PythonActivity.mActivity.getPackageManager()
                info = pm.getPackageInfo(PythonActivity.mActivity.getPackageName(), 0)
                return str(info.versionName)
        except Exception:
            pass
        return '0.1.19'

    def _prev_version(self):
        """Версия на единицу меньше установленной (для отката)."""
        try:
            cur = self.app_version()
            parts = cur.split('.')
            if len(parts) == 3:
                last = int(parts[2])
                if last > 0:
                    parts[2] = str(last - 1)
                    return '.'.join(parts)
        except Exception:
            pass
        return '0.1.19'

    def _rollback_package(self):
        ver = self._prev_version()
        num = ''.join([p for p in ver.split('.') if p.isdigit()])
        return 'org.test.shadowcalc%s' % num

    def _rollback_url(self):
        ver = self._prev_version()
        num = ''.join([p for p in ver.split('.') if p.isdigit()])
        return 'https://github.com/YanLeonov/shadowcalc-builder/releases/download/archive/shadowcalc%s-0.1.%s-arm64-v8a-debug.apk' % (num, num)

    def _open_url(self, url):
        try:
            if platform == 'android':
                from jnius import autoclass
                Intent = autoclass('android.content.Intent')
                Uri = autoclass('android.net.Uri')
                intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                mActivity = autoclass('org.kivy.android.PythonActivity').mActivity
                mActivity.startActivity(intent)
            else:
                webbrowser.open(url)
        except Exception:
            self.lbl_city_hint.text = 'Не удалось открыть ссылку: %s' % url

    def _update_status(self, text):
        Clock.schedule_once(lambda dt: setattr(self.lbl_update_status, 'text', text), 0)

    def _set_update_button(self, text, disabled=False):
        def apply(dt):
            self.btn_update.text = text
            self.btn_update.disabled = disabled
        Clock.schedule_once(apply, 0)

    @staticmethod
    def _version_key(text):
        parts = [int(p) for p in re.findall(r'\d+', str(text))[:3]]
        while len(parts) < 3:
            parts.append(0)
        return tuple(parts)

    def _fetch_latest_release(self):
        req = urllib.request.Request(self.UPDATE_API, headers={
            'User-Agent': 'ShadowCalc',
            'Accept': 'application/vnd.github+json',
        })
        cafile = os.path.join(BASE_DIR, 'cacert.pem')
        context = ssl.create_default_context(cafile=cafile) if os.path.exists(cafile) else None
        with urllib.request.urlopen(req, timeout=25, context=context) as resp:
            return json.loads(resp.read().decode('utf-8'))

    @staticmethod
    def _pick_apk(data):
        best = ('', '')
        for asset in data.get('assets') or []:
            name = asset.get('name') or ''
            if not name.lower().endswith('.apk'):
                continue
            match = re.search(r'(\d+\.\d+\.\d+)', name)
            version = match.group(1) if match else ''
            url = asset.get('browser_download_url') or ''
            if not url:
                continue
            if not best[1] or ShadowCalcApp._version_key(version) > ShadowCalcApp._version_key(best[0]):
                best = (version, url)
        return best

    def _can_install(self):
        try:
            from jnius import autoclass
            BuildVersion = autoclass('android.os.Build$VERSION')
            if int(BuildVersion.SDK_INT) < 26:
                return True
            activity = autoclass('org.kivy.android.PythonActivity').mActivity
            return bool(activity.getPackageManager().canRequestPackageInstalls())
        except Exception:
            return True

    def _open_install_settings(self):
        try:
            from jnius import autoclass
            activity = autoclass('org.kivy.android.PythonActivity').mActivity
            Intent = autoclass('android.content.Intent')
            Settings = autoclass('android.provider.Settings')
            Uri = autoclass('android.net.Uri')
            intent = Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES)
            intent.setData(Uri.parse('package:' + activity.getPackageName()))
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            activity.startActivity(intent)
        except Exception:
            pass

    def _enqueue_apk(self, url, version):
        from jnius import autoclass
        activity = autoclass('org.kivy.android.PythonActivity').mActivity
        Context = autoclass('android.content.Context')
        DownloadManager = autoclass('android.app.DownloadManager')
        Request = autoclass('android.app.DownloadManager$Request')
        Uri = autoclass('android.net.Uri')
        Environment = autoclass('android.os.Environment')
        dm = activity.getSystemService(Context.DOWNLOAD_SERVICE)
        filename = 'shadowcalc-%s.apk' % version
        dest_dir = activity.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS)
        if dest_dir is not None:
            File = autoclass('java.io.File')
            old = File(dest_dir, filename)
            if old.exists():
                old.delete()
        request = Request(Uri.parse(url))
        request.setTitle('ShadowCalc %s' % version)
        request.setDescription('Загрузка обновления ShadowCalc')
        request.setMimeType('application/vnd.android.package-archive')
        request.setNotificationVisibility(Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
        request.setAllowedOverMetered(True)
        request.setAllowedOverRoaming(False)
        request.setDestinationInExternalFilesDir(activity, Environment.DIRECTORY_DOWNLOADS, filename)
        return dm.enqueue(request)

    def _wait_download(self, download_id):
        from jnius import autoclass
        activity = autoclass('org.kivy.android.PythonActivity').mActivity
        Context = autoclass('android.content.Context')
        DownloadManager = autoclass('android.app.DownloadManager')
        Query = autoclass('android.app.DownloadManager$Query')
        dm = activity.getSystemService(Context.DOWNLOAD_SERVICE)
        deadline = time.time() + 900
        last_text = ''
        while time.time() < deadline:
            cursor = dm.query(Query().setFilterById(download_id))
            try:
                if cursor is None or not cursor.moveToFirst():
                    return None
                status = int(cursor.getInt(cursor.getColumnIndex(DownloadManager.COLUMN_STATUS)))
                if status == DownloadManager.STATUS_SUCCESSFUL:
                    return dm.getUriForDownloadedFile(download_id)
                if status == DownloadManager.STATUS_FAILED:
                    reason = int(cursor.getInt(cursor.getColumnIndex(DownloadManager.COLUMN_REASON)))
                    logging.error('update download failed, reason=%s', reason)
                    return None
                done = int(cursor.getLong(cursor.getColumnIndex(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR)))
                total = int(cursor.getLong(cursor.getColumnIndex(DownloadManager.COLUMN_TOTAL_SIZE_BYTES)))
                text = 'Скачиваю... %d%%' % (done * 100 // total if total > 0 else 0)
                if text != last_text:
                    last_text = text
                    self._update_status(text)
            finally:
                if cursor is not None:
                    cursor.close()
            time.sleep(1)
        return None

    def _start_installer(self, uri):
        from jnius import autoclass
        activity = autoclass('org.kivy.android.PythonActivity').mActivity
        Intent = autoclass('android.content.Intent')
        intent = Intent(Intent.ACTION_VIEW)
        intent.setDataAndType(uri, 'application/vnd.android.package-archive')
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        activity.startActivity(intent)

    def _launch_installer(self):
        version = self._pending_apk_version
        if not self._can_install():
            self._update_status('Разрешите установку из ShadowCalc, потом нажмите «Установить %s»' % version)
            self._set_update_button('Установить %s' % version, False)
            self._open_install_settings()
            self._update_busy = False
            return
        try:
            self._start_installer(self._pending_apk_uri)
            self._update_status('Запускаю установщик %s' % version)
            self._set_update_button('Установить %s' % version, False)
        except Exception as exc:
            logging.exception('installer start failed')
            self._update_status('Не удалось открыть установщик: %s' % exc)
            self._set_update_button('Установить %s' % version, False)
        self._update_busy = False

    def _update_worker(self):
        try:
            data = self._fetch_latest_release()
            version, url = self._pick_apk(data)
            current = self.app_version()
            if not url:
                self._update_status('В последнем релизе не найден APK')
                self._set_update_button('Проверить обновление', False)
                return
            if version and self._version_key(version) <= self._version_key(current):
                self._update_status('У вас последняя версия: %s' % current)
                self._set_update_button('Проверить обновление', False)
                return
            self._update_status('Скачиваю ShadowCalc %s...' % version)
            download_id = self._enqueue_apk(url, version)
            uri = self._wait_download(download_id)
            if uri is None:
                self._update_status('Не удалось скачать обновление')
                self._set_update_button('Проверить обновление', False)
                return
            self._pending_apk_uri = uri
            self._pending_apk_version = version
            self._launch_installer()
        except Exception as exc:
            logging.exception('update failed')
            self._update_status('Не удалось проверить обновление. Проверьте интернет и повторите.')
            self._set_update_button('Проверить обновление', False)
        finally:
            self._update_busy = False

    def open_update(self, inst):
        """Проверить обновление: скачать APK и открыть системный установщик."""
        if platform != 'android':
            self._open_url(self.UPDATE_PAGE)
            return
        if self._pending_apk_uri is not None:
            if self._update_busy:
                return
            self._update_busy = True
            self._launch_installer()
            return
        if self._update_busy:
            return
        self._update_busy = True
        self._set_update_button('Проверка...', True)
        self._update_status('Проверяю новую версию...')
        threading.Thread(target=self._update_worker, daemon=True).start()

    def open_rollback(self, inst):
        """Откат: установить прежнюю версию (на 1 меньше) без браузера — скачать и открыть установщик."""
        if platform == 'android':
            try:
                from jnius import autoclass
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                Intent = autoclass('android.content.Intent')
                intent = Intent()
                intent.setClassName(self._rollback_package(), 'org.kivy.android.PythonActivity')
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                PythonActivity.mActivity.startActivity(intent)
                return
            except Exception:
                pass
        if self._update_busy:
            return
        self._update_busy = True
        self._set_update_button('Откат: скачиваю...', True)
        self._update_status('Скачиваю прежнюю версию %s...' % self._prev_version())
        threading.Thread(target=self._rollback_worker, daemon=True).start()

    def _download_apk_http(self, url, filename):
        """Прямая загрузка APK через urllib (надёжнее DownloadManager).

        Возвращает путь к файлу на Android (content:// или file://) или None."""
        try:
            if platform == 'android':
                from jnius import autoclass
                activity = autoclass('org.kivy.android.PythonActivity').mActivity
                Environment = autoclass('android.os.Environment')
                File = autoclass('java.io.File')
                Uri = autoclass('android.net.Uri')
                dest_dir = activity.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS)
                if dest_dir is None:
                    dest_dir = File(activity.getFilesDir(), 'downloads')
                    dest_dir.mkdirs()
                out = File(dest_dir, filename)
                req = urllib.request.Request(url, headers={'User-Agent': 'ShadowCalc'})
                with urllib.request.urlopen(req, timeout=120) as resp:
                    with open(out.getAbsolutePath(), 'wb') as f:
                        total = 0
                        while True:
                            chunk = resp.read(65536)
                            if not chunk:
                                break
                            f.write(chunk)
                            total += len(chunk)
                            self._update_status('Скачиваю... %d КБ' % (total // 1024))
                if out.exists() and out.length() > 1000000:
                    return Uri.fromFile(out).toString()
            else:
                import tempfile, os as _os
                local = _os.path.join(tempfile.gettempdir(), filename)
                req = urllib.request.Request(url, headers={'User-Agent': 'ShadowCalc'})
                with urllib.request.urlopen(req, timeout=120) as resp:
                    with open(local, 'wb') as f:
                        while True:
                            chunk = resp.read(65536)
                            if not chunk:
                                break
                            f.write(chunk)
                return local
        except Exception:
            logging.exception('http download failed')
        return None

    def _rollback_worker(self):
        try:
            version = self._prev_version()
            url = self._rollback_url()
            uri = self._download_apk_http(url, 'shadowcalc-%s.apk' % version)
            if uri is None:
                self._update_status('Не удалось скачать прежнюю версию')
                self._set_update_button('Проверить обновление', False)
                return
            self._pending_apk_uri = uri
            self._pending_apk_version = version
            self._launch_installer()
        except Exception:
            logging.exception('rollback failed')
            self._update_status('Не удалось выполнить откат')
            self._set_update_button('Проверить обновление', False)
        finally:
            self._update_busy = False

    def open_feedback(self, inst):
        """Открыть отдельный экран «Ваши предложения» с полем ввода."""
        overlay = FloatLayout(size_hint=(1, 1))
        bg = BoxLayout(size_hint=(1, 1), orientation='vertical', padding=dp(16))

        def _paint_bg(widget, *args):
            widget.canvas.before.clear()
            with widget.canvas.before:
                Color(*BG)
                Rectangle(pos=widget.pos, size=widget.size)

        bg.bind(pos=_paint_bg, size=_paint_bg)
        _paint_bg(bg)
        top = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(56), spacing=dp(10))
        btn_back = RoundedButton(text='← Назад', bg=(0.25, 0.3, 0.4, 1), fg=(1, 1, 1, 1), font_size=sp(15))
        btn_back.bind(on_press=lambda x: self.close_help(overlay))
        top.add_widget(btn_back)
        top.add_widget(SectionTitle(text='ВАШИ ПРЕДЛОЖЕНИЯ'))
        bg.add_widget(top)
        self.fb_input = RoundedInput(hint_text='Напишите вопрос или предложение', font_size=sp(16), multiline=True)
        self.fb_input.size_hint_y = 0.6
        bg.add_widget(self.fb_input)
        btn_send = RoundedButton(text='Отправить на почту', bg=(0.10, 0.55, 0.30, 1), fg=(1, 1, 1, 1), font_size=sp(16))
        btn_send.bind(on_press=self.send_feedback)
        bg.add_widget(btn_send)
        self.lbl_fb_status = WrapLabel(text='Сообщение уйдёт на почту разработчика', font_size=sp(13), color=MUTED)
        bg.add_widget(self.lbl_fb_status)
        overlay.add_widget(bg)
        self.root.add_widget(overlay)
        self._feedback_overlay = overlay

    def send_feedback(self, inst):
        """Отправить предложение на почту через mailto-Intent."""
        text = (self.fb_input.text or '').strip()
        if not text:
            self.lbl_fb_status.text = 'Сначала напишите сообщение'
            return
        try:
            from urllib.parse import quote
            subject = quote('Предложение ShadowCalc %s' % self.app_version())
            body = quote(text + '\n\n(версия приложения: %s)' % self.app_version())
            url = 'mailto:pikasso88@gmail.com?subject=%s&body=%s' % (subject, body)
            if platform == 'android':
                from jnius import autoclass
                Intent = autoclass('android.content.Intent')
                Uri = autoclass('android.net.Uri')
                intent = Intent(Intent.ACTION_SENDTO, Uri.parse(url))
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                mActivity = autoclass('org.kivy.android.PythonActivity').mActivity
                mActivity.startActivity(intent)
            else:
                webbrowser.open(url)
            self.lbl_fb_status.text = 'Открыт почтовый клиент — нажмите «Отправить»'
        except Exception:
            self.lbl_fb_status.text = 'Не удалось открыть почтовый клиент'

    def _load_whatsnew(self, body_label):
        """Автоматически заполнить «Что нового» из списка релизов GitHub."""
        def worker():
            lines = []
            try:
                req = urllib.request.Request(
                    'https://api.github.com/repos/YanLeonov/shadowcalc-builder/releases?per_page=20',
                    headers={'User-Agent': 'ShadowCalc'})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
                for rel in data:
                    tag = rel.get('tag_name') or ''
                    name = rel.get('name') or tag
                    if tag == 'archive':
                        continue
                    lines.append('• ' + name)
            except Exception:
                lines = ['Не удалось загрузить список изменений.\nПроверьте интернет.']
            text = 'ЧТО НОВОГО\n\n' + '\n'.join(lines)
            Clock.schedule_once(lambda dt: setattr(body_label, 'text', text), 0)

        threading.Thread(target=worker, daemon=True).start()

    def open_help(self, key):
        """Открыть отдельный экран справки (как это работает / пользование / что нового)."""
        texts = {
            'how': (
                'ПРИНЦИП ЗАМЕРА\n\n'
                'Замер основан на прямых углах на ровной поверхности.\n'
                'Шест стоит вертикально — он образует прямой угол с землёй.\n'
                'Солнечный луч касается вершины шеста и конца его тени, '
                'поэтому шест, его тень и этот луч образуют прямоугольный '
                'треугольник.\n'
                'По отношению высоты шеста к длине тени вычисляется угол '
                'Солнца над горизонтом, а по координатам точки, где Солнце '
                'сейчас в зените, — положение зенита.\n\n'
                'МЕТРОВЫЙ ШЕСТ\n'
                'Удобно брать ровно 1 метр над поверхностью — тогда '
                'отношение длины тени к 1 прямо показывает тангенс угла '
                'Солнца, и считать проще.'
            ),
            'usage': (
                'КАК ПОЛЬЗОВАТЬСЯ ПРОГРАММОЙ\n\n'
                '1. Включите GPS (или выберите город вручную).\n'
                '2. Дождитесь, когда программа определит координаты.\n'
                '3. Поставьте метровый шест вертикально на ровную поверхность.\n'
                '4. Замерьте длину его тени от Солнца (лучше всего около полудня).\n'
                '5. Впишите длину тени в метрах в поле «Длина тени».\n'
                '6. Нажмите жёлтую кнопку «РАСЧЁТ».\n'
                '7. Получите расстояние до зенита и высоту Солнца.\n'
                '8. Сохраните скрин результата.'
            ),
            'new': (
                'ЧТО НОВОГО\n\n'
                'Загружаю список изменений...'
            ),
        }
        text = texts.get(key, '')
        if not text:
            return
        body_label = WrapLabel(text=text, font_size=sp(15), color=TEXT)
        if key == 'new':
            self._load_whatsnew(body_label)
        overlay = FloatLayout(size_hint=(1, 1))
        bg = BoxLayout(size_hint=(1, 1), orientation='vertical', padding=dp(16))

        def _paint_bg(widget, *args):
            widget.canvas.before.clear()
            with widget.canvas.before:
                Color(*BG)
                Rectangle(pos=widget.pos, size=widget.size)

        bg.bind(pos=_paint_bg, size=_paint_bg)
        _paint_bg(bg)
        top = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(56), spacing=dp(10))
        btn_back = RoundedButton(text='← Назад', bg=(0.25, 0.3, 0.4, 1), fg=(1, 1, 1, 1), font_size=sp(15))
        btn_back.bind(on_press=lambda x: self.close_help(overlay))
        top.add_widget(btn_back)
        top.add_widget(SectionTitle(text='СПРАВКА'))
        bg.add_widget(top)
        scroll = ScrollView(size_hint=(1, 1), bar_width=dp(3), bar_color=(1, 1, 1, 0.15))
        body_box = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None, padding=dp(6))
        body_box.bind(minimum_height=body_box.setter('height'))
        body_box.add_widget(body_label)
        scroll.add_widget(body_box)
        bg.add_widget(scroll)
        overlay.add_widget(bg)
        self.root.add_widget(overlay)

    def close_help(self, overlay):
        """Закрыть экран справки."""
        try:
            self.root.remove_widget(overlay)
        except Exception:
            pass

    def calc(self):
        try:
            if not hasattr(self,'zen_lat'): self.update_zenith()
            D = 111.32*((self.my_lat-self.zen_lat)**2 + (self.my_lon-self.zen_lon)**2)**0.5
            h = float(self.h_input.text or 0)
            L = float(self.l_input.text or 0)
            if h<=0 or L<=0:
                self.txt_result.text = f'Расстояние до места - зенита солнца (D): {D:.1f} км\nПосле замера тени впиши её ниже потом жми [color=ffd60a]РАСЧЁТ[/color]'
                return
            H = D*h/L
            self.calc_btn.text = f'{H:.0f}\nкм'
            self.txt_result.text = f'Расстояние до места - зенита солнца (D): {D:.1f} км\nВысота Солнца (H): {H:.1f} км'
        except:
            self.txt_result.text = 'Ошибка расчёта'

if __name__ == '__main__':
    ShadowCalcApp().run()
