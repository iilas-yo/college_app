from kivy.lang import Builder
from kivy.uix.widget import Widget
from kivy.properties import StringProperty
from kivymd.uix.card import MDCard
from kivy.storage.jsonstore import JsonStore
from kivy.utils import platform
from os.path import join

from kivymd.app import MDApp
from kivymd.uix.list import MDListItem
from kivymd.uix.screen import MDScreen
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.screenmanager import MDScreenManager
from kivy.uix.screenmanager import NoTransition
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogIcon,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer,
)

import requests
from enum import StrEnum
from datetime import date

class Errors(StrEnum):
    ERROR_TOKEN = "Токен не найден"
    ERROR_INTERNET = "Проблема с подключением к серверу."

class MainMenuScreen(MDScreen):
    pass

class BuildMenu(MDScreen):
    pass

class GroupMenu(MDScreen):
    pass

class DaysMenu(MDScreen):
    pass

class CustomListItem(MDListItem):
    icon = StringProperty()
    text = StringProperty()

class MDCardNoRipple(MDCard):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.allow_hover = False

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            return True
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if self.collide_point(*touch.pos):
            return True
        return super().on_touch_up(touch)

class MyCard(MDCardNoRipple):
    style = StringProperty('filled')
    lesson = StringProperty()
    time = StringProperty()
    teacher = StringProperty()
    room = StringProperty()

class MainApp(MDApp):
    days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
    buildings_list = []
    groups_list = []

    current_buildings = ''
    current_groups = ''
    current_weekday = ''
    current_theme = ''

    BASE_URL = "https://api.mgkeit.space/api/v1"
    JSON_TOKEN = JsonStore("userdata.json")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.APP_DIR = MDApp.get_running_app().user_data_dir
        self.APP_JSON = JsonStore(join(self.APP_DIR, "data.json"))

        self.open_dialog = True
        
        self.token = self.get_saved_token()

        self.get_data()

    def build(self):
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.theme_style_switch_animation = True
        self.theme_cls.theme_style_switch_animation_duration = 0.3

        Builder.load_file("interface.kv")

        self.screen_manager = MDScreenManager()
        
        self.main_screen = MainMenuScreen()
        self.main_screen.md_bg_color = self.convert_rgba(30, 30, 47)
        self.screen_manager.add_widget(self.main_screen)

        self.build_screen = BuildMenu()
        self.build_screen.md_bg_color = self.main_screen.md_bg_color 
        self.screen_manager.add_widget(self.build_screen)

        self.group_screen = GroupMenu()
        self.group_screen.md_bg_color = self.main_screen.md_bg_color 
        self.screen_manager.add_widget(self.group_screen)

        self.days_screen = DaysMenu()
        self.days_screen.md_bg_color = self.main_screen.md_bg_color 
        self.screen_manager.add_widget(self.days_screen)

        self.rv_groups = self.group_screen.ids.rv_groups
        self.rv_build = self.build_screen.ids.rv_build
        self.rv_days = self.days_screen.ids.rv_days

        self.main_screen.ids.replacements_card.line_color = self.convert_rgba(255, 165, 0, 1)
        
        return self.screen_manager

    def on_start(self):
        self.load_lessons()

        self.theme_cls.theme_style = self.current_theme
        self.change_theme_style()
    
    def load_replacements(self):
        self.main_screen.ids.replacements_card.opacity = 0
        self.main_screen.ids.replacements_card.clear_widgets()
        replacements = self.get_replacements(self.current_groups)

        if replacements is not [] or replacements is not None:
            self.replacements_data = replacements.get("data", [])

            if self.replacements_data != []:
                self.main_screen.ids.replacements_card.opacity = 1
                for replacement in self.replacements_data:
                    self.main_screen.ids.replacements_card.add_widget(MyCard(
                        style="outlined",
                        lesson=f"Замены на {date.today()}",
                        time=f"Урок: {replacement.get('lessons', '')}",
                        teacher=f"Преподаватель: {replacement.get('teacher_to', '')}",
                        room=f"Аудитория: {replacement.get('room_schedule', '')}",
                    )) 

    def load_timetable(self):
        self.main_screen.ids.day_card.clear_widgets()
        timetable = self.get_timetable(self.current_groups)

        if timetable is not None:
            timetable_data = timetable.get("data", [])
            lessons_added = False
            day_id = self.current_weekday

            for day in timetable_data:
                if day_id == day.get('day_name', ''):
                    for current_day in day.get('units', []):
                        lessons_added = True
                        self.main_screen.ids.day_card.add_widget(MyCard(
                            lesson=f"{current_day['display_number']}: {current_day['subject']}",
                            time=f"{current_day['start']} - {current_day['end']}",
                            teacher=f"{current_day['teacher']}",
                            room=f"{current_day['room']}",
                        ))
                       
            if not lessons_added:
                self.main_screen.ids.day_card.add_widget(MyCard(
                    lesson="Занятий нет",
                    time=" ",
                    teacher=" ", 
                    room=" ",
                ))

    def load_lessons(self):
        self.load_replacements()
        self.load_timetable()

    def back_to_main(self):
        self.screen_manager.current = "main_screen"

    def load_screen(self, screen_name=""):
        self.screen_manager.transition = NoTransition()
        self.screen_manager.current = screen_name
        self.set_list(screen_name)

    def set_list(self, name):
        match name:
            case "build_screen":
                self.rv_build.data = []
                if self.buildings_list is not None:
                    for name_build in self.buildings_list:
                        self.add_item(self.rv_build, 'build', name_build)
            case "group_screen":
                self.rv_groups.data = []
                if self.groups_list is not None:
                    for name_group in self.groups_list:
                        self.add_item(self.rv_groups, 'group', name_group)
            case "days_screen":
                self.rv_days.data = []
                for day in self.days:
                    self.add_item(self.rv_days, 'days', day)

    def add_item(self, rv = any, name="", name_list=""):
        rv.data.append(
            {
                "viewclass": "CustomListItem",
                "text": name_list,
                "on_press": lambda l=name_list: self.tap_on_list(name, l),
                "radius" : 10
            } 
        )
    
    def tap_on_list(self, name, instance):
        self.back_to_main()
        match name:
            case "build":
                self.current_buildings = instance
                self.load_group(self.current_buildings)
                self.main_screen.ids.groups.text = self.current_groups
                self.main_screen.ids.building.text = self.current_buildings
            case "group":
                self.current_groups = instance
                self.main_screen.ids.groups.text = instance
            case "days":
                self.current_weekday = instance
                self.main_screen.ids.days.text = instance
        self.load_lessons()

    def change_theme_style(self):
        new_theme = "Light" if self.theme_cls.theme_style == "Dark" else "Dark"

        self.current_theme = self.theme_cls.theme_style = new_theme

        self.main_screen.ids.icon_theme.icon = self.in_theme("white-balance-sunny", "weather-night")
        self.main_screen.md_bg_color = self.in_theme(self.convert_rgba(30, 30, 47), self.convert_rgba(236, 241, 244, .85))

        for spr in [self.build_screen, self.group_screen, self.days_screen]:
            spr.md_bg_color = self.main_screen.md_bg_color
            spr.ids.icon_theme.icon = self.main_screen.ids.icon_theme.icon


    def in_theme(self, dark, light):
        return dark if self.theme_cls.theme_style == "Dark" else light
    
    def convert_rgba(self, r = 0, g = 0, b = 0, a = 1):
        return (r / 255, g / 255, b / 255, a) 
    
    def show_alert_dialog(self, txt = ""):    
        self.alert_dialog = MDDialog(
            MDDialogIcon(icon="refresh"),
            MDDialogHeadlineText(text="Ошибка!"),
            MDDialogSupportingText(text=txt),
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="Обновить"),
                    style="text",
                    on_release=lambda d: self.reset_dialog(d, self.alert_dialog),
                ),
                spacing="8dp",
            ),
        )
        self.alert_dialog.open()
        self.open_dialog = False

    def reset_dialog(self, instance_button, dialog):
        if not self.screen_manager.current == "main_screen":
            self.back_to_main()

        dialog.dismiss()
        self.get_data()
        self.load_lessons()
    
    def save_data(self):
        self.APP_JSON.put("backup", group=self.current_groups, buildings=self.current_buildings, theme=self.current_theme)

    def on_pause(self):
        if platform == 'android':
            self.save_data()
        return super().on_pause()

    def load_group(self, build = ""):
        self.groups_list = self.get_groups(building=build)
        if self.groups_list != None:
            if self.current_groups not in self.groups_list:
                self.current_groups = self.groups_list[0]

    def get_data(self):
        index = date.today().weekday()
        if index >= len(self.days):
            index = index - 1

        self.current_weekday = self.days[index]

        self.buildings_list = self.get_buildings()

        if self.buildings_list is not None:
            if "неизвестно" in self.buildings_list:
                self.buildings_list.remove("неизвестно")

        if self.APP_JSON.exists("backup"):
            self.current_buildings = self.APP_JSON.get("backup")["buildings"]
        else:
            if self.buildings_list != None:
                self.current_buildings = self.buildings_list[0]
            else:
                self.current_buildings = ''
        
        self.load_group(self.current_buildings)

        if self.APP_JSON.exists("backup"):
            self.current_groups = self.APP_JSON.get("backup")["group"]
        else:
            if self.groups_list != None:
                self.current_groups = self.groups_list[0]
            else:
                self.current_groups = ''
        
        if self.APP_JSON.exists("backup"):
            self.current_theme = self.APP_JSON.get("backup")["theme"]
            self.current_theme = (
                "Dark" if self.current_theme == "Light" else "Light"
            )
        else:
            self.current_theme = 'Dark'

    def get_saved_token(self):
        if self.JSON_TOKEN.exists("auth"):
            token = self.JSON_TOKEN.get("auth")['token']
            return token
        else:
            return None

    def get_buildings(self):
        headers = {
            "Authorization": f"Bearer {self.token}",
        }

        try:
            resp = requests.post(f"{self.BASE_URL}/buildings", headers=headers)
            data = resp.json()
            return data['buildings']
        except requests.exceptions.RequestException:
            if self.open_dialog:
                self.show_alert_dialog("Нет интернета или сервер недоступен")
            return None
        

    def get_replacements(self, group):
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        today_str = date.today().strftime("%Y-%m-%d")

        payload = {
            "date": today_str,
            "group": group,
        }

        try:
            resp = requests.post(f"{self.BASE_URL}/replacements", headers=headers, json=payload)
            return resp.json()
        except requests.exceptions.RequestException:
            if self.open_dialog:
                self.show_alert_dialog("Нет интернета или сервер недоступен")
            return None
        
    def get_timetable(self, group):
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        payload = {
            "group": group
        }
        try:
            resp = requests.post(f"{self.BASE_URL}/timetable", headers=headers, json=payload)
            return resp.json()
        except requests.exceptions.RequestException:
            if self.open_dialog:
                self.show_alert_dialog("Нет интернета или сервер недоступен")
            return None
        
    def get_groups(self, building=""):
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        payload = {
            "building": building,
        }

        try:
            resp = requests.post(f"{self.BASE_URL}/groups", headers=headers, json=payload)
            data = resp.json()
            return data.get("groups")
        except requests.exceptions.RequestException:
            if self.open_dialog:
                self.show_alert_dialog("Нет интернета или сервер недоступен")
            return None

if __name__ == "__main__":
    MainApp().run()