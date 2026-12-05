import os
import json
import math
import threading
from datetime import datetime
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, Ellipse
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

class RoundYellowButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_color = (0,0,0,0)
        self.bind(pos=self.update_canvas, size=self.update_canvas)
    def update_canvas(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(1,0.9,0,1)
            s = min(self.width, self.height)
            Ellipse(pos=(self.x+(self.width-s)/2, self.y+(self.height-s)/2), size=(s,s))

class ShadowCalcApp(App):
    def build(self):
        self.title = 'ShadowCalc'
        self.my_lat, self.my_lon = 60.92, 76.60
        self.gps_fixed = False
        self.manual_override = False
        self.cities = []
        self.city_keys = []
        self.countries = {}
        if platform == 'android':
            try: request_permissions([Permission.ACCESS_FINE_LOCATION, Permission.ACCESS_COARSE_LOCATION])
            except: pass
        root = ScrollView(size_hint=(1,1))
        main_layout = BoxLayout(orientation='vertical', padding=20, spacing=15, size_hint_y=None)
        main_layout.bind(minimum_height=main_layout.setter('height'))
        main_layout.add_widget(Label(text='== АВТО-ЗЕНИТ СОЛНЦА ==', font_size=38, bold=True, color=(1,0.9,0,1), size_hint_y=None, height=45))
        self.lbl_zenith_info = Label(text='Определение зенита...', font_size=34, bold=True, halign='center', size_hint_y=None, height=100)
        main_layout.add_widget(self.lbl_zenith_info)
        Clock.schedule_once(lambda dt: self.update_zenith(), 0.1)
        btn_container = BoxLayout(orientation='vertical', size_hint_y=None, height=180, padding=5)
        self.calc_btn = RoundYellowButton(text='РАСЧЁТ', font_size=42, bold=True, color=(0,0,0,1), halign='center')
        self.calc_btn.bind(on_press=self.on_calc)
        btn_container.add_widget(self.calc_btn)
        main_layout.add_widget(btn_container)
        self.txt_result = Label(text='Расстояние (D): Вычисление...\nВысота (H): Ожидание тени', font_size=36, bold=True, halign='center', size_hint_y=None, height=110)
        main_layout.add_widget(self.txt_result)
        main_layout.add_widget(Label(text='== ДАННЫЕ ИЗМЕРЯЛЬЩИКА ==', font_size=36, bold=True, color=(0.2,0.6,1,1), size_hint_y=None, height=45))
        self.lbl_loc = Label(text='GPS: Поиск...', font_size=32, bold=True, color=(0.2,1,0.2,1), halign='center', size_hint_y=None, height=100)
        main_layout.add_widget(self.lbl_loc)
        self.city_input = TextInput(hint_text='Город (начните вводить название)', multiline=False, font_size=28, size_hint_y=None, height=70)
        self.city_input.bind(text=self.on_city_input)
        main_layout.add_widget(self.city_input)
        self.sugg_box = BoxLayout(orientation='vertical', spacing=4, size_hint_y=None, height=0)
        main_layout.add_widget(self.sugg_box)
        self.lbl_city_hint = Label(text='Загрузка базы городов...', font_size=24, color=(0.8,0.8,0.8,1), size_hint_y=None, height=32)
        main_layout.add_widget(self.lbl_city_hint)
        self.btn_manual = Button(text='Ввести координаты вручную', font_size=28, bold=True, background_color=(0.3,0.3,0.3,1), color=(1,1,1,1), size_hint_y=None, height=60)
        self.btn_manual.bind(on_press=self.toggle_manual)
        main_layout.add_widget(self.btn_manual)
        self.btn_retry = Button(text='Повторить поиск GPS', font_size=28, bold=True, background_color=(0,0.4,0.6,1), color=(1,1,1,1), size_hint_y=None, height=55)
        self.btn_retry.bind(on_press=lambda x: self.retry_gps())
        main_layout.add_widget(self.btn_retry)
        self.manual_box = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=70)
        self.manual_lat = TextInput(text='', hint_text='Широта', multiline=False, font_size=28, input_filter='float', size_hint_x=0.5)
        self.manual_lon = TextInput(text='', hint_text='Долгота', multiline=False, font_size=28, input_filter='float', size_hint_x=0.5)
        self.btn_apply = Button(text='Применить', font_size=24, bold=True, size_hint_x=0.3, background_color=(0,0.5,0,1), color=(1,1,1,1))
        self.btn_apply.bind(on_press=self.apply_manual)
        self.manual_box.add_widget(self.manual_lat)
        self.manual_box.add_widget(self.manual_lon)
        self.manual_box.add_widget(self.btn_apply)
        self.manual_box.opacity = 0
        self.manual_box.disabled = True
        main_layout.add_widget(self.manual_box)
        pole = BoxLayout(orientation='horizontal', spacing=15, size_hint_y=None, height=75)
        self.btn_std = ToggleButton(text='Стандарт (1 м)', state='down', group='pole', font_size=30, bold=True)
        self.btn_custom = ToggleButton(text='Свой шест', state='normal', group='pole', font_size=30, bold=True)
        self.btn_std.bind(on_press=self.toggle_pole)
        self.btn_custom.bind(on_press=self.toggle_pole)
        pole.add_widget(self.btn_std)
        pole.add_widget(self.btn_custom)
        main_layout.add_widget(pole)
        self.h_input = TextInput(text='1.0', multiline=False, disabled=True, font_size=42, input_filter='float', size_hint_y=None, height=85)
        main_layout.add_widget(self.h_input)
        main_layout.add_widget(Label(text='Впиши длину тени от шеста:', font_size=36, bold=True, size_hint_y=None, height=45))
        self.l_input = TextInput(text='', multiline=False, font_size=42, input_filter='float', size_hint_y=None, height=85)
        main_layout.add_widget(self.l_input)
        root.add_widget(main_layout)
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
            btn = Button(text='%s (%s) — %s' % (c[0], c[1], self.country_name(c[2])), font_size=26, bold=True,
                         size_hint_y=None, height=58, background_color=(0.15, 0.35, 0.55, 1), color=(1, 1, 1, 1))
            btn.bind(on_press=lambda inst, c=c: self.select_city(c))
            self.sugg_box.add_widget(btn)
        self.sugg_box.height = 62 * len(indexes)

    def select_city(self, c):
        self.my_lat, self.my_lon = c[3], c[4]
        self.gps_fixed = True
        self.manual_override = True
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
            self.manual_lat.text = str(self.my_lat)
            self.manual_lon.text = str(self.my_lon)
        else:
            self.manual_box.opacity = 0
            self.manual_box.disabled = True

    def apply_manual(self, inst):
        try:
            lat = float(self.manual_lat.text)
            lon = float(self.manual_lon.text)
            if -90<=lat<=90 and -180<=lon<=180:
                self.my_lat = lat
                self.my_lon = lon
                self.gps_fixed = True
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
        self.lbl_loc.text = 'GPS: Поиск...'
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

    def got_fix(self, lat, lon):
        self.my_lat, self.my_lon = lat, lon
        self.gps_fixed = True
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

    def calc(self):
        try:
            if not hasattr(self,'zen_lat'): self.update_zenith()
            D = 111.32*((self.my_lat-self.zen_lat)**2 + (self.my_lon-self.zen_lon)**2)**0.5
            h = float(self.h_input.text or 0)
            L = float(self.l_input.text or 0)
            if h<=0 or L<=0:
                self.txt_result.text = f'Расстояние (D): {D:.1f} км\nВведите тень и нажмите РАСЧЁТ'
                return
            H = D*h/L
            self.calc_btn.text = f'{H:.0f}\nкм'
            self.txt_result.text = f'Расстояние (D): {D:.1f} км\nВысота Солнца (H): {H:.1f} км'
        except:
            self.txt_result.text = 'Ошибка расчёта'

if __name__ == '__main__':
    ShadowCalcApp().run()
