import os
import sqlite3
from datetime import datetime, date, timedelta

from kivy.config import Config
# Настройка окна для удобного тестирования на десктопе (на Android игнорируется)
Config.set('graphics', 'width', '1024')
Config.set('graphics', 'height', '768')

from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty, NumericProperty, BooleanProperty
from kivy.storage.jsonstore import JsonStore
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.core.text import Label as CoreLabel

from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDRaisedButton, MDFlatButton, MDIconButton
from kivymd.uix.card import MDCard
from kivymd.uix.dialog import MDDialog
from kivymd.uix.label import MDLabel
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.bottomnavigation import MDBottomNavigationItem

# ==============================================================================
# KV-РАЗМЕТКА ИНТЕРФЕЙСА (АДАПТИВНАЯ ПОД ПЛАНШЕТЫ И СМАРТФОНЫ)
# ==============================================================================
KV = '''
<CheckItemCard>:
    orientation: "horizontal"
    size_hint_y: None
    height: dp(64)
    padding: dp(10)
    spacing: dp(8)
    radius: [10]
    md_bg_color: app.theme_cls.bg_dark

    MDBoxLayout:
        orientation: "vertical"
        size_hint_x: 0.75
        MDLabel:
            text: root.title_text
            font_style: "Subtitle2"
            bold: True
            shorten: True
            shorten_from: "right"
        MDLabel:
            text: root.subtitle_text
            font_style: "Caption"
            theme_text_color: "Secondary"

    MDLabel:
        text: root.total_text
        font_style: "Subtitle1"
        bold: True
        halign: "right"
        size_hint_x: 0.20

    MDIconButton:
        icon: "delete-outline"
        theme_text_color: "Error"
        on_release: app.remove_cart_item(root.item_index)


<TeaStockCard>:
    orientation: "horizontal"
    size_hint_y: None
    height: dp(72)
    padding: dp(12)
    spacing: dp(8)
    radius: [12]
    elevation: 1

    MDBoxLayout:
        orientation: "vertical"
        MDLabel:
            text: root.tea_name
            font_style: "Subtitle1"
            bold: True
        MDLabel:
            text: root.prices_text
            font_style: "Caption"
            theme_text_color: "Secondary"

    MDBoxLayout:
        orientation: "horizontal"
        adaptive_width: True
        spacing: dp(4)
        MDIconButton:
            icon: "pencil"
            theme_text_color: "Primary"
            on_release: app.edit_tea_form(root.tea_id)
        MDIconButton:
            icon: "delete"
            theme_text_color: "Error"
            on_release: app.confirm_delete_tea(root.tea_id, root.tea_name)


<HistoryCheckCard>:
    orientation: "vertical"
    size_hint_y: None
    height: self.minimum_height
    padding: dp(12)
    spacing: dp(4)
    radius: [10]
    elevation: 1

    MDBoxLayout:
        size_hint_y: None
        height: dp(24)
        MDLabel:
            text: root.header_text
            font_style: "Subtitle2"
            bold: True
        MDLabel:
            text: root.profit_text
            font_style: "Caption"
            theme_text_color: "Custom"
            text_color: 0.1, 0.6, 0.2, 1
            halign: "right"

    MDLabel:
        text: root.items_text
        font_style: "Caption"
        theme_text_color: "Secondary"
        size_hint_y: None
        height: self.texture_size[1]


<OperationCard>:
    orientation: "horizontal"
    size_hint_y: None
    height: dp(56)
    padding: dp(10)
    radius: [8]
    elevation: 1

    MDBoxLayout:
        orientation: "vertical"
        MDLabel:
            text: root.op_title
            font_style: "Body2"
            bold: True
        MDLabel:
            text: root.op_subtitle
            font_style: "Caption"
            theme_text_color: "Secondary"

    MDLabel:
        text: root.op_amount
        font_style: "Subtitle1"
        bold: True
        halign: "right"
        theme_text_color: "Custom"
        text_color: root.amount_color


MDBoxLayout:
    orientation: "vertical"

    # ВЕРХНЯЯ ПАНЕЛЬ (ШАПКА) С ПЕРЕКЛЮЧАТЕЛЕМ РОЛЕЙ
    MDBoxLayout:
        size_hint_y: None
        height: dp(60)
        padding: [dp(16), dp(8)]
        spacing: dp(12)
        md_bg_color: app.theme_cls.primary_color

        MDLabel:
            text: "🍵 Чайная касса"
            font_style: "H6"
            bold: True
            theme_text_color: "Custom"
            text_color: 1, 1, 1, 1

        # Переключатель ролей Кассир / Босс
        MDBoxLayout:
            adaptive_width: True
            spacing: dp(6)
            padding: dp(4)
            radius: [8]
            md_bg_color: 0, 0, 0, 0.2

            MDRaisedButton:
                id: btn_role_cashier
                text: "Кассир"
                md_bg_color: (1, 1, 1, 1) if app.current_role == "cashier" else (0, 0, 0, 0)
                text_color: app.theme_cls.primary_color if app.current_role == "cashier" else (1, 1, 1, 1)
                elevation: 0
                on_release: app.switch_role("cashier")

            MDRaisedButton:
                id: btn_role_boss
                text: "Босс"
                md_bg_color: (1, 1, 1, 1) if app.current_role == "boss" else (0, 0, 0, 0)
                text_color: app.theme_cls.primary_color if app.current_role == "boss" else (1, 1, 1, 1)
                elevation: 0
                on_release: app.switch_role("boss")

    # ОСНОВНАЯ НАВИГАЦИЯ ПО ВКЛАДКАМ
    MDBottomNavigation:
        id: bottom_nav
        panel_color: app.theme_cls.bg_light
        selected_color_background: app.theme_cls.primary_light
        text_color_active: app.theme_cls.primary_color

        # ======================================================================
        # ВКЛАДКА 1: КАССА (КАССИР)
        # ======================================================================
        MDBottomNavigationItem:
            id: tab_pos
            name: "pos"
            text: "Касса"
            icon: "cash-register"
            on_tab_release: app.refresh_pos_screen()

            ScrollView:
                MDBoxLayout:
                    orientation: "vertical"
                    padding: dp(12)
                    spacing: dp(12)
                    size_hint_y: None
                    height: self.minimum_height

                    # Адаптивная сетка: на широком экране 2 колонки, на узком 1
                    MDGridLayout:
                        cols: 2 if root.width > dp(750) else 1
                        spacing: dp(12)
                        size_hint_y: None
                        height: self.minimum_height

                        # ЛЕВАЯ КОЛОНКА: КОНСТРУКТОР ПОЗИЦИИ
                        MDCard:
                            orientation: "vertical"
                            padding: dp(14)
                            spacing: dp(10)
                            radius: [12]
                            size_hint_y: None
                            height: self.minimum_height

                            MDLabel:
                                text: "Новая позиция"
                                font_style: "H6"
                                size_hint_y: None
                                height: dp(28)

                            # Выбор типа продажи
                            MDBoxLayout:
                                size_hint_y: None
                                height: dp(42)
                                spacing: dp(8)
                                MDRaisedButton:
                                    id: btn_type_brew
                                    text: "Пролив (+150 ₽)"
                                    size_hint_x: 0.5
                                    md_bg_color: app.theme_cls.primary_color if app.sale_type == "brew" else (0.7, 0.7, 0.7, 1)
                                    on_release: app.set_sale_type("brew")
                                MDRaisedButton:
                                    id: btn_type_weight
                                    text: "С собой (развес)"
                                    size_hint_x: 0.5
                                    md_bg_color: app.theme_cls.primary_color if app.sale_type == "weight" else (0.7, 0.7, 0.7, 1)
                                    on_release: app.set_sale_type("weight")

                            # Выбор сорта чая
                            MDRaisedButton:
                                id: btn_select_tea
                                text: "Выберите сорт чая..."
                                size_hint_x: 1
                                height: dp(46)
                                md_bg_color: 0.2, 0.5, 0.4, 1
                                on_release: app.open_tea_menu()

                            # Ввод граммов
                            MDTextField:
                                id: input_grams
                                hint_text: "Вес (граммов)"
                                input_filter: "float"
                                text: "10"
                                mode: "rectangle"
                                on_text: app.recalculate_live_preview()

                            # Блок скидки (быстрые кнопки + ручной ввод)
                            MDLabel:
                                text: "Скидка на чай (%):"
                                font_style: "Caption"
                                size_hint_y: None
                                height: dp(20)

                            MDBoxLayout:
                                size_hint_y: None
                                height: dp(36)
                                spacing: dp(4)
                                MDRaisedButton:
                                    text: "0%"
                                    size_hint_x: 1
                                    padding: 0
                                    on_release: app.set_discount_preset(0)
                                MDRaisedButton:
                                    text: "5%"
                                    size_hint_x: 1
                                    padding: 0
                                    on_release: app.set_discount_preset(5)
                                MDRaisedButton:
                                    text: "10%"
                                    size_hint_x: 1
                                    padding: 0
                                    on_release: app.set_discount_preset(10)
                                MDRaisedButton:
                                    text: "15%"
                                    size_hint_x: 1
                                    padding: 0
                                    on_release: app.set_discount_preset(15)
                                MDRaisedButton:
                                    text: "20%"
                                    size_hint_x: 1
                                    padding: 0
                                    on_release: app.set_discount_preset(20)
                                MDRaisedButton:
                                    text: "25%"
                                    size_hint_x: 1
                                    padding: 0
                                    on_release: app.set_discount_preset(25)

                            MDTextField:
                                id: input_discount
                                hint_text: "Своя скидка (%)"
                                input_filter: "float"
                                text: "0"
                                mode: "rectangle"
                                on_text: app.recalculate_live_preview()

                            # Живой расчет позиции
                            MDCard:
                                md_bg_color: 0.92, 0.96, 0.93, 1
                                padding: dp(10)
                                radius: [8]
                                size_hint_y: None
                                height: dp(54)
                                MDLabel:
                                    id: lbl_live_calc
                                    text: "Выберите сорт чая для расчёта"
                                    font_style: "Body2"
                                    bold: True
                                    theme_text_color: "Custom"
                                    text_color: 0.1, 0.35, 0.2, 1

                            MDRaisedButton:
                                text: "ДОБАВИТЬ В ЧЕК"
                                size_hint_x: 1
                                height: dp(48)
                                md_bg_color: 0.15, 0.55, 0.3, 1
                                on_release: app.add_to_cart()

                        # ПРАВАЯ КОЛОНКА: ТЕКУЩИЙ ЧЕК И ОПЛАТА
                        MDCard:
                            orientation: "vertical"
                            padding: dp(14)
                            spacing: dp(10)
                            radius: [12]
                            size_hint_y: None
                            height: self.minimum_height

                            MDLabel:
                                text: "Текущий чек"
                                font_style: "H6"
                                size_hint_y: None
                                height: dp(28)

                            MDBoxLayout:
                                id: cart_list_box
                                orientation: "vertical"
                                spacing: dp(6)
                                size_hint_y: None
                                height: self.minimum_height

                            MDLabel:
                                id: lbl_cart_total
                                text: "ИТОГО: 0.00 ₽"
                                font_style: "H5"
                                bold: True
                                halign: "right"
                                size_hint_y: None
                                height: dp(40)

                            # Выбор способа оплаты
                            MDBoxLayout:
                                size_hint_y: None
                                height: dp(42)
                                spacing: dp(8)
                                MDRaisedButton:
                                    text: "Наличные"
                                    size_hint_x: 0.5
                                    md_bg_color: app.theme_cls.primary_color if app.pay_method == "cash" else (0.7, 0.7, 0.7, 1)
                                    on_release: app.set_pay_method("cash")
                                MDRaisedButton:
                                    text: "Карта"
                                    size_hint_x: 0.5
                                    md_bg_color: app.theme_cls.primary_color if app.pay_method == "card" else (0.7, 0.7, 0.7, 1)
                                    on_release: app.set_pay_method("card")

                            MDBoxLayout:
                                size_hint_y: None
                                height: dp(48)
                                spacing: dp(8)
                                MDRaisedButton:
                                    text: "ЗАКРЫТЬ ЧЕК"
                                    size_hint_x: 0.65
                                    md_bg_color: 0.1, 0.6, 0.25, 1
                                    on_release: app.close_check()
                                MDFlatButton:
                                    text: "Очистить"
                                    size_hint_x: 0.35
                                    theme_text_color: "Error"
                                    on_release: app.clear_cart()

                    # НИЖНИЙ БЛОК: ЧЕКИ ЗА СЕГОДНЯ
                    MDLabel:
                        text: "Чеки за сегодня"
                        font_style: "H6"
                        size_hint_y: None
                        height: dp(32)

                    MDBoxLayout:
                        id: today_checks_box
                        orientation: "vertical"
                        spacing: dp(8)
                        size_hint_y: None
                        height: self.minimum_height

        # ======================================================================
        # ВКЛАДКА 2: СОРТА ЧАЯ (КАССИР)
        # ======================================================================
        MDBottomNavigationItem:
            id: tab_teas
            name: "teas"
            text: "Сорта чая"
            icon: "leaf"
            on_tab_release: app.refresh_teas_screen()

            ScrollView:
                MDBoxLayout:
                    orientation: "vertical"
                    padding: dp(12)
                    spacing: dp(12)
                    size_hint_y: None
                    height: self.minimum_height

                    MDCard:
                        orientation: "vertical"
                        padding: dp(14)
                        spacing: dp(10)
                        radius: [12]
                        size_hint_y: None
                        height: self.minimum_height

                        MDLabel:
                            id: lbl_tea_form_title
                            text: "Добавить новый сорт"
                            font_style: "H6"
                            size_hint_y: None
                            height: dp(28)

                        MDTextField:
                            id: tea_name_input
                            hint_text: "Название сорта (например: Да Хун Пао)"
                            mode: "rectangle"

                        MDGridLayout:
                            cols: 3 if root.width > dp(600) else 1
                            spacing: dp(8)
                            size_hint_y: None
                            height: self.minimum_height

                            MDTextField:
                                id: tea_cost_input
                                hint_text: "Закупка (₽/г)"
                                input_filter: "float"
                                mode: "rectangle"

                            MDTextField:
                                id: tea_price_input
                                hint_text: "Продажа (₽/г)"
                                input_filter: "float"
                                mode: "rectangle"

                            MDTextField:
                                id: tea_stock_input
                                hint_text: "Остаток (г)"
                                input_filter: "float"
                                mode: "rectangle"

                        MDBoxLayout:
                            size_hint_y: None
                            height: dp(46)
                            spacing: dp(8)
                            MDRaisedButton:
                                text: "СОХРАНИТЬ СОРТ"
                                size_hint_x: 0.7
                                md_bg_color: 0.15, 0.55, 0.3, 1
                                on_release: app.save_tea()
                            MDFlatButton:
                                text: "Сбросить форму"
                                size_hint_x: 0.3
                                on_release: app.reset_tea_form()

                    MDLabel:
                        text: "Склад чая"
                        font_style: "H6"
                        size_hint_y: None
                        height: dp(32)

                    MDBoxLayout:
                        id: teas_list_box
                        orientation: "vertical"
                        spacing: dp(8)
                        size_hint_y: None
                        height: self.minimum_height

        # ======================================================================
        # ВКЛАДКА 3: ДЕНЬГИ (БОСС)
        # ======================================================================
        MDBottomNavigationItem:
            id: tab_money
            name: "money"
            text: "Деньги"
            icon: "cash-multiple"
            on_tab_release: app.refresh_money_screen()

            ScrollView:
                MDBoxLayout:
                    orientation: "vertical"
                    padding: dp(12)
                    spacing: dp(12)
                    size_hint_y: None
                    height: self.minimum_height

                    # 4 карточки баланса
                    MDGridLayout:
                        cols: 4 if root.width > dp(750) else 2
                        spacing: dp(10)
                        size_hint_y: None
                        height: self.minimum_height

                        MDCard:
                            orientation: "vertical"
                            padding: dp(12)
                            radius: [10]
                            size_hint_y: None
                            height: dp(84)
                            MDLabel:
                                text: "Наличные в кассе"
                                font_style: "Caption"
                            MDLabel:
                                id: lbl_money_cash
                                text: "0 ₽"
                                font_style: "H6"
                                bold: True

                        MDCard:
                            orientation: "vertical"
                            padding: dp(12)
                            radius: [10]
                            size_hint_y: None
                            height: dp(84)
                            MDLabel:
                                text: "Безнал (карта)"
                                font_style: "Caption"
                            MDLabel:
                                id: lbl_money_card
                                text: "0 ₽"
                                font_style: "H6"
                                bold: True

                        MDCard:
                            orientation: "vertical"
                            padding: dp(12)
                            radius: [10]
                            size_hint_y: None
                            height: dp(84)
                            MDLabel:
                                text: "Всего средств"
                                font_style: "Caption"
                            MDLabel:
                                id: lbl_money_total
                                text: "0 ₽"
                                font_style: "H6"
                                bold: True
                                theme_text_color: "Primary"

                        MDCard:
                            orientation: "vertical"
                            padding: dp(12)
                            radius: [10]
                            size_hint_y: None
                            height: dp(84)
                            MDLabel:
                                text: "Выручка сегодня"
                                font_style: "Caption"
                            MDLabel:
                                id: lbl_money_today_rev
                                text: "0 ₽"
                                font_style: "H6"
                                bold: True
                                theme_text_color: "Custom"
                                text_color: 0.1, 0.6, 0.2, 1

                    # Форма внесения / инкассации
                    MDCard:
                        orientation: "vertical"
                        padding: dp(14)
                        spacing: dp(10)
                        radius: [12]
                        size_hint_y: None
                        height: self.minimum_height

                        MDLabel:
                            text: "Кассовая операция (наличные)"
                            font_style: "H6"
                            size_hint_y: None
                            height: dp(28)

                        MDBoxLayout:
                            size_hint_y: None
                            height: dp(42)
                            spacing: dp(8)
                            MDRaisedButton:
                                text: "Внесение (+)"
                                size_hint_x: 0.5
                                md_bg_color: (0.1, 0.6, 0.25, 1) if app.cash_op_type == "deposit" else (0.7, 0.7, 0.7, 1)
                                on_release: app.set_cash_op_type("deposit")
                            MDRaisedButton:
                                text: "Инкассация (-)"
                                size_hint_x: 0.5
                                md_bg_color: (0.8, 0.2, 0.2, 1) if app.cash_op_type == "collection" else (0.7, 0.7, 0.7, 1)
                                on_release: app.set_cash_op_type("collection")

                        MDTextField:
                            id: input_op_amount
                            hint_text: "Сумма (₽)"
                            input_filter: "float"
                            mode: "rectangle"

                        MDTextField:
                            id: input_op_comment
                            hint_text: "Комментарий (например: размен / забор выручки)"
                            mode: "rectangle"

                        MDRaisedButton:
                            text: "ПРОВЕСТИ ОПЕРАЦИЮ"
                            size_hint_x: 1
                            height: dp(46)
                            on_release: app.execute_cash_operation()

                    MDLabel:
                        text: "Последние 20 операций"
                        font_style: "H6"
                        size_hint_y: None
                        height: dp(32)

                    MDBoxLayout:
                        id: cash_ops_list_box
                        orientation: "vertical"
                        spacing: dp(6)
                        size_hint_y: None
                        height: self.minimum_height

        # ======================================================================
        # ВКЛАДКА 4: ОТЧЁТЫ (БОСС)
        # ======================================================================
        MDBottomNavigationItem:
            id: tab_reports
            name: "reports"
            text: "Отчёты"
            icon: "chart-box"
            on_tab_release: app.refresh_reports_screen()

            ScrollView:
                MDBoxLayout:
                    orientation: "vertical"
                    padding: dp(12)
                    spacing: dp(12)
                    size_hint_y: None
                    height: self.minimum_height

                    MDLabel:
                        text: "Общая статистика за всё время"
                        font_style: "H6"
                        size_hint_y: None
                        height: dp(28)

                    MDGridLayout:
                        cols: 4 if root.width > dp(750) else 2
                        spacing: dp(10)
                        size_hint_y: None
                        height: self.minimum_height

                        MDCard:
                            orientation: "vertical"
                            padding: dp(12)
                            radius: [10]
                            size_hint_y: None
                            height: dp(80)
                            MDLabel:
                                text: "Выручка"
                                font_style: "Caption"
                            MDLabel:
                                id: lbl_rep_rev
                                text: "0 ₽"
                                font_style: "H6"
                                bold: True

                        MDCard:
                            orientation: "vertical"
                            padding: dp(12)
                            radius: [10]
                            size_hint_y: None
                            height: dp(80)
                            MDLabel:
                                text: "Себестоимость"
                                font_style: "Caption"
                            MDLabel:
                                id: lbl_rep_cost
                                text: "0 ₽"
                                font_style: "H6"
                                bold: True

                        MDCard:
                            orientation: "vertical"
                            padding: dp(12)
                            radius: [10]
                            size_hint_y: None
                            height: dp(80)
                            MDLabel:
                                text: "Чистая прибыль"
                                font_style: "Caption"
                            MDLabel:
                                id: lbl_rep_profit
                                text: "0 ₽"
                                font_style: "H6"
                                bold: True
                                theme_text_color: "Custom"
                                text_color: 0.1, 0.6, 0.2, 1

                        MDCard:
                            orientation: "vertical"
                            padding: dp(12)
                            radius: [10]
                            size_hint_y: None
                            height: dp(80)
                            MDLabel:
                                text: "Количество чеков"
                                font_style: "Caption"
                            MDLabel:
                                id: lbl_rep_checks
                                text: "0"
                                font_style: "H6"
                                bold: True

                    # Разбивка по типам
                    MDCard:
                        orientation: "vertical"
                        padding: dp(14)
                        spacing: dp(6)
                        radius: [12]
                        size_hint_y: None
                        height: self.minimum_height
                        MDLabel:
                            text: "Разбивка по типам продаж"
                            font_style: "Subtitle1"
                            bold: True
                            size_hint_y: None
                            height: dp(26)
                        MDLabel:
                            id: lbl_rep_types
                            text: "Загрузка..."
                            size_hint_y: None
                            height: self.texture_size[1]

                    # Топ-5 сортов по прибыли
                    MDCard:
                        orientation: "vertical"
                        padding: dp(14)
                        spacing: dp(6)
                        radius: [12]
                        size_hint_y: None
                        height: self.minimum_height
                        MDLabel:
                            text: "Топ-5 сортов по прибыли"
                            font_style: "Subtitle1"
                            bold: True
                            size_hint_y: None
                            height: dp(26)
                        MDLabel:
                            id: lbl_rep_top5
                            text: "Загрузка..."
                            size_hint_y: None
                            height: self.texture_size[1]

                    # Остатки с пометкой мало
                    MDCard:
                        orientation: "vertical"
                        padding: dp(14)
                        spacing: dp(6)
                        radius: [12]
                        size_hint_y: None
                        height: self.minimum_height
                        MDLabel:
                            text: "Контроль остатков (порог < 50 г)"
                            font_style: "Subtitle1"
                            bold: True
                            size_hint_y: None
                            height: dp(26)
                        MDLabel:
                            id: lbl_rep_stocks
                            text: "Загрузка..."
                            markup: True
                            size_hint_y: None
                            height: self.texture_size[1]

        # ======================================================================
        # ВКЛАДКА 5: БОСС (ДАШБОРД РУКОВОДИТЕЛЯ)
        # ======================================================================
        MDBottomNavigationItem:
            id: tab_boss
            name: "boss"
            text: "Босс"
            icon: "crown"
            on_tab_release: app.refresh_boss_screen()

            ScrollView:
                MDBoxLayout:
                    orientation: "vertical"
                    padding: dp(12)
                    spacing: dp(12)
                    size_hint_y: None
                    height: self.minimum_height

                    # Главная карточка выручки за сегодня
                    MDCard:
                        orientation: "vertical"
                        padding: dp(16)
                        spacing: dp(8)
                        radius: [14]
                        md_bg_color: 0.12, 0.38, 0.26, 1
                        size_hint_y: None
                        height: self.minimum_height

                        MDLabel:
                            text: "ВЫРУЧКА ЗА СЕГОДНЯ"
                            font_style: "Caption"
                            theme_text_color: "Custom"
                            text_color: 0.8, 0.95, 0.85, 1
                            size_hint_y: None
                            height: dp(20)

                        MDLabel:
                            id: lbl_boss_today_rev
                            text: "0.00 ₽"
                            font_style: "H4"
                            bold: True
                            theme_text_color: "Custom"
                            text_color: 1, 1, 1, 1
                            size_hint_y: None
                            height: dp(42)

                        MDLabel:
                            id: lbl_boss_today_metrics
                            text: "Прибыль: 0 ₽ | Чеков: 0 | Ср. чек: 0 ₽ | Маржа: 0%"
                            font_style: "Body2"
                            theme_text_color: "Custom"
                            text_color: 0.9, 1, 0.9, 1
                            size_hint_y: None
                            height: dp(24)

                    # График выручки за 7 дней (kivy.graphics)
                    MDCard:
                        orientation: "vertical"
                        padding: dp(14)
                        spacing: dp(8)
                        radius: [12]
                        size_hint_y: None
                        height: dp(230)

                        MDLabel:
                            text: "Динамика выручки за 7 дней"
                            font_style: "Subtitle1"
                            bold: True
                            size_hint_y: None
                            height: dp(24)

                        RevenueChartWidget:
                            id: boss_chart_widget

                    # Две карточки: Что приносит деньги и Топ сортов
                    MDGridLayout:
                        cols: 2 if root.width > dp(750) else 1
                        spacing: dp(10)
                        size_hint_y: None
                        height: self.minimum_height

                        MDCard:
                            orientation: "vertical"
                            padding: dp(12)
                            spacing: dp(6)
                            radius: [12]
                            size_hint_y: None
                            height: self.minimum_height
                            MDLabel:
                                text: "Что приносит деньги"
                                font_style: "Subtitle1"
                                bold: True
                                size_hint_y: None
                                height: dp(24)
                            MDLabel:
                                id: lbl_boss_types
                                text: "..."
                                size_hint_y: None
                                height: self.texture_size[1]

                        MDCard:
                            orientation: "vertical"
                            padding: dp(12)
                            spacing: dp(6)
                            radius: [12]
                            size_hint_y: None
                            height: self.minimum_height
                            MDLabel:
                                text: "Топ сортов по прибыли"
                                font_style: "Subtitle1"
                                bold: True
                                size_hint_y: None
                                height: dp(24)
                            MDLabel:
                                id: lbl_boss_top_teas
                                text: "..."
                                size_hint_y: None
                                height: self.texture_size[1]

                    # Остатки с цветными статусами
                    MDCard:
                        orientation: "vertical"
                        padding: dp(12)
                        spacing: dp(6)
                        radius: [12]
                        size_hint_y: None
                        height: self.minimum_height
                        MDLabel:
                            text: "Статус остатков на складе"
                            font_style: "Subtitle1"
                            bold: True
                            size_hint_y: None
                            height: dp(24)
                        MDLabel:
                            id: lbl_boss_stock_statuses
                            text: "..."
                            markup: True
                            size_hint_y: None
                            height: self.texture_size[1]

                    # История закупочных цен
                    MDCard:
                        orientation: "vertical"
                        padding: dp(12)
                        spacing: dp(6)
                        radius: [12]
                        size_hint_y: None
                        height: self.minimum_height
                        MDLabel:
                            text: "История изменения закупочных цен"
                            font_style: "Subtitle1"
                            bold: True
                            size_hint_y: None
                            height: dp(24)
                        MDLabel:
                            id: lbl_boss_price_history
                            text: "..."
                            markup: True
                            size_hint_y: None
                            height: self.texture_size[1]

                    # Сводка денег в кассе
                    MDCard:
                        orientation: "vertical"
                        padding: dp(12)
                        spacing: dp(6)
                        radius: [12]
                        size_hint_y: None
                        height: self.minimum_height
                        MDLabel:
                            text: "Деньги в кассе"
                            font_style: "Subtitle1"
                            bold: True
                            size_hint_y: None
                            height: dp(24)
                        MDLabel:
                            id: lbl_boss_cash_summary
                            text: "..."
                            size_hint_y: None
                            height: self.texture_size[1]
'''


# ==============================================================================
# КАСТОМНЫЕ ВИДЖЕТЫ UI
# ==============================================================================
class CheckItemCard(MDCard):
    item_index = NumericProperty(0)
    title_text = StringProperty("")
    subtitle_text = StringProperty("")
    total_text = StringProperty("")


class TeaStockCard(MDCard):
    tea_id = NumericProperty(0)
    tea_name = StringProperty("")
    prices_text = StringProperty("")


class HistoryCheckCard(MDCard):
    header_text = StringProperty("")
    profit_text = StringProperty("")
    items_text = StringProperty("")


class OperationCard(MDCard):
    op_title = StringProperty("")
    op_subtitle = StringProperty("")
    op_amount = StringProperty("")
    amount_color = [0, 0, 0, 1]


class RevenueChartWidget(Widget):
    """Виджет столбчатой диаграммы выручки за 7 дней на базе kivy.graphics."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.data = []  # Список кортежей: (дата_строка, сумма)
        self.bind(pos=self.redraw, size=self.redraw)

    def set_data(self, data):
        self.data = data
        self.redraw()

    def redraw(self, *args):
        self.canvas.clear()
        if not self.data:
            return

        with self.canvas:
            # Ось X
            Color(0.8, 0.8, 0.8, 1)
            Line(points=[self.x + dp(10), self.y + dp(25), self.right - dp(10), self.y + dp(25)], width=1)

            max_val = max([val for _, val in self.data] + [100.0])
            count = len(self.data)
            avail_w = self.width - dp(20)
            avail_h = self.height - dp(55)
            slot_w = avail_w / count
            bar_w = min(dp(36), slot_w * 0.6)

            for i, (day_label, val) in enumerate(self.data):
                bar_h = (val / max_val) * avail_h if max_val > 0 else 0
                bar_h = max(bar_h, dp(4))  # Минимальная высота столбика для наглядности
                bx = self.x + dp(10) + i * slot_w + (slot_w - bar_w) / 2
                by = self.y + dp(26)

                # Столбик
                Color(0.18, 0.55, 0.34, 1)
                RoundedRectangle(pos=(bx, by), size=(bar_w, bar_h), radius=[4, 4, 0, 0])

                # Подпись суммы над столбиком
                val_str = f"{int(val)}"
                lbl_val = CoreLabel(text=val_str, font_size=dp(11), color=(0.2, 0.2, 0.2, 1))
                lbl_val.refresh()
                tex_v = lbl_val.texture
                Color(1, 1, 1, 1)
                RoundedRectangle(
                    texture=tex_v,
                    pos=(bx + (bar_w - tex_v.width) / 2, by + bar_h + dp(2)),
                    size=tex_v.size
                )

                # Подпись даты под осью X
                lbl_day = CoreLabel(text=day_label, font_size=dp(11), color=(0.4, 0.4, 0.4, 1))
                lbl_day.refresh()
                tex_d = lbl_day.texture
                RoundedRectangle(
                    texture=tex_d,
                    pos=(bx + (bar_w - tex_d.width) / 2, self.y + dp(6)),
                    size=tex_d.size
                )


# ==============================================================================
# СЛОЙ БАЗЫ ДАННЫХ (SQLITE)
# ==============================================================================
class DatabaseManager:
    def __init__(self, db_path):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self.init_db()

    def get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        with self.get_conn() as conn:
            cur = conn.cursor()
            # Таблица сортов чая
            cur.execute('''
                CREATE TABLE IF NOT EXISTS teas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    cost REAL NOT NULL DEFAULT 0,
                    price REAL NOT NULL DEFAULT 0,
                    stock REAL NOT NULL DEFAULT 0,
                    created_at TEXT
                )
            ''')
            # Таблица истории закупочных цен
            cur.execute('''
                CREATE TABLE IF NOT EXISTS price_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tea_id INTEGER,
                    old_cost REAL,
                    new_cost REAL,
                    changed_at TEXT
                )
            ''')
            # Таблица чеков
            cur.execute('''
                CREATE TABLE IF NOT EXISTS checks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT,
                    day TEXT,
                    pay_method TEXT,
                    total REAL,
                    cost REAL,
                    profit REAL
                )
            ''')
            # Таблица позиций чека
            cur.execute('''
                CREATE TABLE IF NOT EXISTS check_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    check_id INTEGER,
                    tea_id INTEGER,
                    type TEXT,
                    grams REAL,
                    price_per_gram REAL,
                    tea_sum REAL,
                    discount_pct REAL,
                    discount_amount REAL,
                    place_fee REAL,
                    total REAL,
                    cost REAL
                )
            ''')
            # Таблица кассовых операций
            cur.execute('''
                CREATE TABLE IF NOT EXISTS cash_operations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT,
                    day TEXT,
                    type TEXT,
                    amount REAL,
                    comment TEXT
                )
            ''')

            # Проверка наличия данных; если база пустая — заполняем демо-сортами
            cur.execute("SELECT COUNT(*) as cnt FROM teas")
            if cur.fetchone()["cnt"] == 0:
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                demo_teas = [
                    ("Да Хун Пао", 8.0, 25.0, 350.0, now_str),
                    ("Те Гуань Инь", 6.5, 20.0, 420.0, now_str),
                    ("Шу Пуэр (Дворцовый)", 5.0, 18.0, 500.0, now_str),
                ]
                cur.executemany(
                    "INSERT INTO teas (name, cost, price, stock, created_at) VALUES (?, ?, ?, ?, ?)",
                    demo_teas
                )
            conn.commit()


# ==============================================================================
# ГЛАВНЫЙ КЛАСС ПРИЛОЖЕНИЯ
# ==============================================================================
class TeaCashboxApp(MDApp):
    current_role = StringProperty("cashier")
    sale_type = StringProperty("brew")     # 'brew' или 'weight'
    pay_method = StringProperty("cash")    # 'cash' или 'card'
    cash_op_type = StringProperty("deposit")  # 'deposit' или 'collection'

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = None
        self.store = None
        self.dialog = None
        self.tea_menu = None

        # Состояние кассы
        self.selected_tea = None  # dict из БД
        self.cart = []            # Список словарей позиций текущего чека
        self.editing_tea_id = None

    def build(self):
        self.title = "Чайная касса"
        self.theme_cls.primary_palette = "Teal"
        self.theme_cls.theme_style = "Light"

        # Инициализация путей (работает корректно и на Android, и на ПК)
        data_dir = os.path.join(self.user_data_dir, "data")
        os.makedirs(data_dir, exist_ok=True)
        self.db = DatabaseManager(os.path.join(data_dir, "tea.db"))
        self.store = JsonStore(os.path.join(data_dir, "settings.json"))

        # Загрузка сохранённой роли
        if self.store.exists("role"):
            self.current_role = self.store.get("role")["value"]

        return Builder.load_string(KV)

    def on_start(self):
        self.apply_role_tabs()
        self.refresh_pos_screen()

    # --------------------------------------------------------------------------
    # УПРАВЛЕНИЕ РОЛЯМИ И ВКЛАДКАМИ
    # --------------------------------------------------------------------------
    def switch_role(self, role):
        self.current_role = role
        self.store.put("role", value=role)
        self.apply_role_tabs()

    def apply_role_tabs(self):
        nav = self.root.ids.bottom_nav
        # Очищаем панель вкладок и добавляем только разрешенные для текущей роли
        nav.ids.tab_bar.clear_widgets()

        cashier_tabs = [self.root.ids.tab_pos, self.root.ids.tab_teas]
        boss_tabs = [self.root.ids.tab_money, self.root.ids.tab_reports, self.root.ids.tab_boss]

        active_tabs = cashier_tabs if self.current_role == "cashier" else boss_tabs

        for tab in active_tabs:
            nav.add_widget(tab)

        # Переключаемся на первую доступную вкладку
        first_tab = active_tabs[0]
        nav.switch_tab(first_tab.name)
        if first_tab.name == "pos":
            self.refresh_pos_screen()
        elif first_tab.name == "money":
            self.refresh_money_screen()

    # --------------------------------------------------------------------------
    # ВСПОМОГАТЕЛЬНЫЕ ДИАЛОГИ ОШИБОК И ПОДТВЕРЖДЕНИЙ
    # --------------------------------------------------------------------------
    def show_error(self, text):
        if self.dialog:
            self.dialog.dismiss()
        self.dialog = MDDialog(
            title="Внимание",
            text=text,
            buttons=[
                MDFlatButton(
                    text="ПОНЯТНО",
                    on_release=lambda x: self.dialog.dismiss()
                )
            ],
        )
        self.dialog.open()

    # --------------------------------------------------------------------------
    # БИЗНЕС-ЛОГИКА: РАСЧЕТ ПОЗИЦИИ И ЧЕКА
    # --------------------------------------------------------------------------
    def calculate_position(self, tea_row, sale_type, grams, discount_pct):
        """Точный расчёт по бизнес-правилам."""
        price = float(tea_row["price"])
        cost_per_g = float(tea_row["cost"])

        tea_sum = round(grams * price, 2)
        discount_amount = round(tea_sum * (discount_pct / 100.0), 2)
        place_fee = 150.0 if sale_type == "brew" else 0.0
        total = round(tea_sum - discount_amount + place_fee, 2)
        cost = round(grams * cost_per_g, 2)

        return {
            "tea_id": tea_row["id"],
            "tea_name": tea_row["name"],
            "type": sale_type,
            "grams": grams,
            "price_per_gram": price,
            "tea_sum": tea_sum,
            "discount_pct": discount_pct,
            "discount_amount": discount_amount,
            "place_fee": place_fee,
            "total": total,
            "cost": cost
        }

    # --------------------------------------------------------------------------
    # ЭКРАН «КАССА»
    # --------------------------------------------------------------------------
    def refresh_pos_screen(self):
        self.recalculate_live_preview()
        self.render_cart()
        self.render_today_checks()

    def set_sale_type(self, stype):
        self.sale_type = stype
        self.recalculate_live_preview()

    def set_pay_method(self, method):
        self.pay_method = method

    def set_discount_preset(self, pct):
        self.root.ids.input_discount.text = str(pct)
        self.recalculate_live_preview()

    def open_tea_menu(self):
        with self.db.get_conn() as conn:
            teas = conn.execute("SELECT * FROM teas ORDER BY name").fetchall()

        if not teas:
            self.show_error("Список сортов пуст. Добавьте чай во вкладке «Сорта чая».")
            return

        menu_items = []
        for t in teas:
            item_text = f"{t['name']} ({t['price']:.0f} ₽/г | ост: {t['stock']:.0f} г)"
            menu_items.append({
                "viewclass": "OneLineListItem",
                "text": item_text,
                "height": dp(48),
                "on_release": lambda x=dict(t): self.select_tea_from_menu(x),
            })

        self.tea_menu = MDDropdownMenu(
            caller=self.root.ids.btn_select_tea,
            items=menu_items,
            width_mult=5,
        )
        self.tea_menu.open()

    def select_tea_from_menu(self, tea_dict):
        self.selected_tea = tea_dict
        self.root.ids.btn_select_tea.text = f"{tea_dict['name']} — {tea_dict['price']:.0f} ₽/г (ост. {tea_dict['stock']:.0f} г)"
        if self.tea_menu:
            self.tea_menu.dismiss()
        self.recalculate_live_preview()

    def recalculate_live_preview(self):
        lbl = self.root.ids.lbl_live_calc
        if not self.selected_tea:
            lbl.text = "Выберите сорт чая для расчёта"
            return

        try:
            grams = float(self.root.ids.input_grams.text or 0)
            disc = float(self.root.ids.input_discount.text or 0)
        except ValueError:
            lbl.text = "Ошибка ввода числа"
            return

        if grams <= 0:
            lbl.text = "Укажите вес больше 0 г"
            return
        if not (0 <= disc <= 100):
            lbl.text = "Скидка должна быть от 0 до 100%"
            return

        calc = self.calculate_position(self.selected_tea, self.sale_type, grams, disc)
        if self.sale_type == "brew":
            lbl.text = (
                f"Чай: {calc['tea_sum']:.0f} ₽ − скидка {disc:.0f}% = "
                f"{calc['tea_sum'] - calc['discount_amount']:.0f} ₽ + место 150 ₽ → Итого: {calc['total']:.2f} ₽"
            )
        else:
            lbl.text = (
                f"Чай: {calc['tea_sum']:.0f} ₽ − скидка {disc:.0f}% = Итого: {calc['total']:.2f} ₽"
            )

    def add_to_cart(self):
        if not self.selected_tea:
            self.show_error("Сначала выберите сорт чая!")
            return

        try:
            grams = float(self.root.ids.input_grams.text)
            disc = float(self.root.ids.input_discount.text or 0)
        except ValueError:
            self.show_error("Введите корректные числовые значения для веса и скидки.")
            return

        if grams <= 0:
            self.show_error("Вес чая должен быть больше 0 граммов.")
            return
        if not (0 <= disc <= 100):
            self.show_error("Скидка должна быть в диапазоне от 0 до 100%.")
            return

        # Проверка остатка с учётом уже добавленных позиций этого же чая в текущем чеке
        already_in_cart = sum(item["grams"] for item in self.cart if item["tea_id"] == self.selected_tea["id"])
        if already_in_cart + grams > self.selected_tea["stock"]:
            self.show_error(
                f"Недостаточно остатка чая «{self.selected_tea['name']}».\n"
                f"На складе: {self.selected_tea['stock']:.1f} г, в чеке уже: {already_in_cart:.1f} г."
            )
            return

        item = self.calculate_position(self.selected_tea, self.sale_type, grams, disc)
        self.cart.append(item)
        self.render_cart()

    def remove_cart_item(self, index):
        if 0 <= index < len(self.cart):
            self.cart.pop(index)
            self.render_cart()

    def clear_cart(self):
        self.cart.clear()
        self.render_cart()

    def render_cart(self):
        box = self.root.ids.cart_list_box
        box.clear_widgets()

        total_sum = 0.0
        for idx, item in enumerate(self.cart):
            total_sum += item["total"]
            type_label = "Пролив" if item["type"] == "brew" else "С собой"
            fee_str = f" + место {item['place_fee']:.0f}₽" if item["place_fee"] > 0 else ""
            disc_str = f" (скидка {item['discount_pct']:.0f}%)" if item["discount_pct"] > 0 else ""

            card = CheckItemCard(
                item_index=idx,
                title_text=f"{item['tea_name']} [{type_label}]",
                subtitle_text=f"{item['grams']:.1f} г × {item['price_per_gram']:.0f} ₽{disc_str}{fee_str}",
                total_text=f"{item['total']:.2f} ₽"
            )
            box.add_widget(card)

        self.root.ids.lbl_cart_total.text = f"ИТОГО: {total_sum:.2f} ₽"

    def close_check(self):
        if not self.cart:
            self.show_error("Чек пуст. Добавьте хотя бы одну позицию.")
            return

        now = datetime.now()
        now_str = now.strftime("%Y-%m-%d %H:%M:%S")
        day_str = now.strftime("%Y-%m-%d")

        with self.db.get_conn() as conn:
            cur = conn.cursor()

            # 1. Финальная проверка остатков в БД перед закрытием чека
            needed_by_tea = {}
            for item in self.cart:
                tid = item["tea_id"]
                needed_by_tea[tid] = needed_by_tea.get(tid, 0.0) + item["grams"]

            for tid, req_grams in needed_by_tea.items():
                row = cur.execute("SELECT name, stock FROM teas WHERE id = ?", (tid,)).fetchone()
                if not row or row["stock"] < req_grams:
                    tname = row["name"] if row else "Неизвестный сорт"
                    avail = row["stock"] if row else 0
                    self.show_error(
                        f"Ошибка закрытия чека!\nНе хватает остатка для «{tname}».\n"
                        f"Требуется: {req_grams:.1f} г, доступно: {avail:.1f} г."
                    )
                    return

            # 2. Подсчёт итогов чека
            check_total = round(sum(i["total"] for i in self.cart), 2)
            check_cost = round(sum(i["cost"] for i in self.cart), 2)
            check_profit = round(check_total - check_cost, 2)

            # 3. Запись чека
            cur.execute(
                "INSERT INTO checks (created_at, day, pay_method, total, cost, profit) VALUES (?, ?, ?, ?, ?, ?)",
                (now_str, day_str, self.pay_method, check_total, check_cost, check_profit)
            )
            check_id = cur.lastrowid

            # 4. Запись позиций и списание остатков
            for item in self.cart:
                cur.execute('''
                    INSERT INTO check_items (
                        check_id, tea_id, type, grams, price_per_gram,
                        tea_sum, discount_pct, discount_amount, place_fee, total, cost
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    check_id, item["tea_id"], item["type"], item["grams"], item["price_per_gram"],
                    item["tea_sum"], item["discount_pct"], item["discount_amount"],
                    item["place_fee"], item["total"], item["cost"]
                ))
                cur.execute("UPDATE teas SET stock = stock - ? WHERE id = ?", (item["grams"], item["tea_id"]))

            # 5. Запись денежной операции
            op_type = "sale_cash" if self.pay_method == "cash" else "sale_card"
            cur.execute(
                "INSERT INTO cash_operations (created_at, day, type, amount, comment) VALUES (?, ?, ?, ?, ?)",
                (now_str, day_str, op_type, check_total, f"Чек №{check_id}")
            )
            conn.commit()

        # Обновляем выбранный сорт, если он был в чеке (чтобы обновился остаток на кнопке)
        if self.selected_tea:
            with self.db.get_conn() as conn:
                updated = conn.execute("SELECT * FROM teas WHERE id = ?", (self.selected_tea["id"],)).fetchone()
                if updated:
                    self.select_tea_from_menu(dict(updated))

        self.clear_cart()
        self.render_today_checks()

    def render_today_checks(self):
        box = self.root.ids.today_checks_box
        box.clear_widgets()
        today_str = date.today().strftime("%Y-%m-%d")

        with self.db.get_conn() as conn:
            checks = conn.execute(
                "SELECT * FROM checks WHERE day = ? ORDER BY id DESC", (today_str,)
            ).fetchall()

            if not checks:
                box.add_widget(MDLabel(
                    text="Сегодня чеков ещё не было.",
                    theme_text_color="Secondary",
                    size_hint_y=None,
                    height=dp(30)
                ))
                return

            for chk in checks:
                items = conn.execute('''
                    SELECT ci.*, t.name as tea_name
                    FROM check_items ci
                    LEFT JOIN teas t ON ci.tea_id = t.id
                    WHERE ci.check_id = ?
                ''', (chk["id"],)).fetchall()

                time_part = chk["created_at"].split(" ")[1][:5]
                pay_str = "Наличные" if chk["pay_method"] == "cash" else "Карта"
                header = f"Чек №{chk['id']} ({time_part}) • {pay_str} • {chk['total']:.2f} ₽"
                profit = f"Прибыль: +{chk['profit']:.2f} ₽"

                desc_lines = []
                for it in items:
                    t_type = "Пролив" if it["type"] == "brew" else "Развес"
                    desc_lines.append(f"• {it['tea_name']} ({t_type}, {it['grams']:.0f} г) — {it['total']:.0f} ₽")

                box.add_widget(HistoryCheckCard(
                    header_text=header,
                    profit_text=profit,
                    items_text="\n".join(desc_lines)
                ))

    # --------------------------------------------------------------------------
    # ЭКРАН «СОРТА ЧАЯ»
    # --------------------------------------------------------------------------
    def refresh_teas_screen(self):
        box = self.root.ids.teas_list_box
        box.clear_widgets()

        with self.db.get_conn() as conn:
            teas = conn.execute("SELECT * FROM teas ORDER BY name").fetchall()

        for t in teas:
            prices_str = (
                f"Закупка: {t['cost']:.2f} ₽/г | Продажа: {t['price']:.2f} ₽/г | "
                f"Остаток: {t['stock']:.1f} г"
            )
            box.add_widget(TeaStockCard(
                tea_id=t["id"],
                tea_name=t["name"],
                prices_text=prices_str
            ))

    def save_tea(self):
        name = self.root.ids.tea_name_input.text.strip()
        if not name:
            self.show_error("Введите название сорта чая.")
            return

        try:
            cost = float(self.root.ids.tea_cost_input.text)
            price = float(self.root.ids.tea_price_input.text)
            stock = float(self.root.ids.tea_stock_input.text)
        except ValueError:
            self.show_error("Закупочная цена, цена продажи и остаток должны быть числами.")
            return

        if cost < 0 or price < 0 or stock < 0:
            self.show_error("Цены и остаток не могут быть отрицательными.")
            return

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self.db.get_conn() as conn:
            cur = conn.cursor()
            if self.editing_tea_id is None:
                # Создание нового сорта
                cur.execute(
                    "INSERT INTO teas (name, cost, price, stock, created_at) VALUES (?, ?, ?, ?, ?)",
                    (name, cost, price, stock, now_str)
                )
            else:
                # Обновление существующего сорта + запись истории закупочной цены при изменении
                old_row = cur.execute("SELECT cost FROM teas WHERE id = ?", (self.editing_tea_id,)).fetchone()
                if old_row and abs(old_row["cost"] - cost) > 1e-6:
                    cur.execute(
                        "INSERT INTO price_history (tea_id, old_cost, new_cost, changed_at) VALUES (?, ?, ?, ?)",
                        (self.editing_tea_id, old_row["cost"], cost, now_str)
                    )
                cur.execute(
                    "UPDATE teas SET name = ?, cost = ?, price = ?, stock = ? WHERE id = ?",
                    (name, cost, price, stock, self.editing_tea_id)
                )
            conn.commit()

        self.reset_tea_form()
        self.refresh_teas_screen()

    def edit_tea_form(self, tea_id):
        with self.db.get_conn() as conn:
            row = conn.execute("SELECT * FROM teas WHERE id = ?", (tea_id,)).fetchone()
        if not row:
            return

        self.editing_tea_id = tea_id
        self.root.ids.lbl_tea_form_title.text = f"Редактирование: {row['name']}"
        self.root.ids.tea_name_input.text = row["name"]
        self.root.ids.tea_cost_input.text = str(row["cost"])
        self.root.ids.tea_price_input.text = str(row["price"])
        self.root.ids.tea_stock_input.text = str(row["stock"])

    def reset_tea_form(self):
        self.editing_tea_id = None
        self.root.ids.lbl_tea_form_title.text = "Добавить новый сорт"
        self.root.ids.tea_name_input.text = ""
        self.root.ids.tea_cost_input.text = ""
        self.root.ids.tea_price_input.text = ""
        self.root.ids.tea_stock_input.text = ""

    def confirm_delete_tea(self, tea_id, tea_name):
        if self.dialog:
            self.dialog.dismiss()
        self.dialog = MDDialog(
            title="Удаление сорта",
            text=f"Вы действительно хотите удалить «{tea_name}»?",
            buttons=[
                MDFlatButton(
                    text="ОТМЕНА",
                    on_release=lambda x: self.dialog.dismiss()
                ),
                MDRaisedButton(
                    text="УДАЛИТЬ",
                    md_bg_color=(0.8, 0.2, 0.2, 1),
                    on_release=lambda x: self.delete_tea(tea_id)
                ),
            ],
        )
        self.dialog.open()

    def delete_tea(self, tea_id):
        if self.dialog:
            self.dialog.dismiss()
        with self.db.get_conn() as conn:
            conn.execute("DELETE FROM teas WHERE id = ?", (tea_id,))
            conn.commit()
        if self.selected_tea and self.selected_tea["id"] == tea_id:
            self.selected_tea = None
            self.root.ids.btn_select_tea.text = "Выберите сорт чая..."
        self.refresh_teas_screen()

    # --------------------------------------------------------------------------
    # ЭКРАН «ДЕНЬГИ» (БОСС)
    # --------------------------------------------------------------------------
    def set_cash_op_type(self, op_type):
        self.cash_op_type = op_type

    def get_cash_balances(self, conn):
        """Расчёт балансов по формулам: sale_cash -> cash+, sale_card -> card+, deposit -> cash+, collection -> cash-."""
        rows = conn.execute("SELECT type, SUM(amount) as s FROM cash_operations GROUP BY type").fetchall()
        sums = {r["type"]: (r["s"] or 0.0) for r in rows}

        cash = sums.get("sale_cash", 0.0) + sums.get("deposit", 0.0) - sums.get("collection", 0.0)
        card = sums.get("sale_card", 0.0)
        total = cash + card
        return round(cash, 2), round(card, 2), round(total, 2)

    def refresh_money_screen(self):
        today_str = date.today().strftime("%Y-%m-%d")
        with self.db.get_conn() as conn:
            cash, card, total = self.get_cash_balances(conn)
            rev_row = conn.execute("SELECT SUM(total) as rev FROM checks WHERE day = ?", (today_str,)).fetchone()
            today_rev = rev_row["rev"] or 0.0

            self.root.ids.lbl_money_cash.text = f"{cash:.2f} ₽"
            self.root.ids.lbl_money_card.text = f"{card:.2f} ₽"
            self.root.ids.lbl_money_total.text = f"{total:.2f} ₽"
            self.root.ids.lbl_money_today_rev.text = f"{today_rev:.2f} ₽"

            ops = conn.execute("SELECT * FROM cash_operations ORDER BY id DESC LIMIT 20").fetchall()

        box = self.root.ids.cash_ops_list_box
        box.clear_widgets()

        type_names = {
            "sale_cash": "Продажа (наличные)",
            "sale_card": "Продажа (карта)",
            "deposit": "Внесение в кассу",
            "collection": "Инкассация"
        }

        for op in ops:
            is_minus = (op["type"] == "collection")
            sign = "-" if is_minus else "+"
            color = [0.8, 0.2, 0.2, 1] if is_minus else [0.1, 0.6, 0.25, 1]
            comment = op["comment"] if op["comment"] else "Без комментария"

            box.add_widget(OperationCard(
                op_title=type_names.get(op["type"], op["type"]),
                op_subtitle=f"{op['created_at']} • {comment}",
                op_amount=f"{sign}{op['amount']:.2f} ₽",
                amount_color=color
            ))

    def execute_cash_operation(self):
        try:
            amount = float(self.root.ids.input_op_amount.text)
        except ValueError:
            self.show_error("Введите корректную сумму операции.")
            return

        if amount <= 0:
            self.show_error("Сумма операции должна быть больше 0.")
            return

        comment = self.root.ids.input_op_comment.text.strip()
        now = datetime.now()

        with self.db.get_conn() as conn:
            # Проверка достаточности наличных при инкассации
            if self.cash_op_type == "collection":
                cash, _, _ = self.get_cash_balances(conn)
                if amount > cash:
                    self.show_error(f"В кассе недостаточно наличных для инкассации (доступно: {cash:.2f} ₽).")
                    return

            conn.execute(
                "INSERT INTO cash_operations (created_at, day, type, amount, comment) VALUES (?, ?, ?, ?, ?)",
                (now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d"), self.cash_op_type, amount, comment)
            )
            conn.commit()

        self.root.ids.input_op_amount.text = ""
        self.root.ids.input_op_comment.text = ""
        self.refresh_money_screen()

    # --------------------------------------------------------------------------
    # ЭКРАН «ОТЧЁТЫ» (БОСС)
    # --------------------------------------------------------------------------
    def refresh_reports_screen(self):
        with self.db.get_conn() as conn:
            # 1. Общие показатели
            tot = conn.execute(
                "SELECT COUNT(*) as cnt, SUM(total) as rev, SUM(cost) as cst, SUM(profit) as prf FROM checks"
            ).fetchone()
            rev = tot["rev"] or 0.0
            cst = tot["cst"] or 0.0
            prf = tot["prf"] or 0.0
            cnt = tot["cnt"] or 0

            self.root.ids.lbl_rep_rev.text = f"{rev:.2f} ₽"
            self.root.ids.lbl_rep_cost.text = f"{cst:.2f} ₽"
            self.root.ids.lbl_rep_profit.text = f"{prf:.2f} ₽"
            self.root.ids.lbl_rep_checks.text = str(cnt)

            # 2. Разбивка по типам
            types_rows = conn.execute('''
                SELECT type, SUM(total) as rev, SUM(total - cost) as prf
                FROM check_items GROUP BY type
            ''').fetchall()
            t_lines = []
            for r in types_rows:
                name = "Пролив (в чайной)" if r["type"] == "brew" else "С собой (развес)"
                t_lines.append(f"• {name}: выручка {r['rev']:.2f} ₽ | прибыль {r['prf']:.2f} ₽")
            self.root.ids.lbl_rep_types.text = "\n".join(t_lines) if t_lines else "Нет данных о продажах."

            # 3. Топ-5 сортов по прибыли
            top_rows = conn.execute('''
                SELECT t.name, SUM(ci.total - ci.cost) as prf, SUM(ci.grams) as g
                FROM check_items ci
                JOIN teas t ON ci.tea_id = t.id
                GROUP BY ci.tea_id
                ORDER BY prf DESC LIMIT 5
            ''').fetchall()
            top_lines = []
            for idx, r in enumerate(top_rows, 1):
                top_lines.append(f"{idx}. {r['name']} — прибыль {r['prf']:.2f} ₽ (продано {r['g']:.0f} г)")
            self.root.ids.lbl_rep_top5.text = "\n".join(top_lines) if top_lines else "Нет данных."

            # 4. Остатки с пометкой «мало» (< 50 г)
            teas = conn.execute("SELECT name, stock FROM teas ORDER BY stock ASC").fetchall()
            s_lines = []
            for t in teas:
                if t["stock"] < 50:
                    s_lines.append(f"• {t['name']}: [color=#D32F2F][b]{t['stock']:.1f} г (МАЛО)[/b][/color]")
                else:
                    s_lines.append(f"• {t['name']}: {t['stock']:.1f} г")
            self.root.ids.lbl_rep_stocks.text = "\n".join(s_lines) if s_lines else "Склад пуст."

    # --------------------------------------------------------------------------
    # ЭКРАН «БОСС» (СВОДНЫЙ ДАШБОРД)
    # --------------------------------------------------------------------------
    def refresh_boss_screen(self):
        today = date.today()
        today_str = today.strftime("%Y-%m-%d")

        with self.db.get_conn() as conn:
            # 1. Метрики за сегодня
            t_row = conn.execute(
                "SELECT COUNT(*) as cnt, SUM(total) as rev, SUM(profit) as prf FROM checks WHERE day = ?",
                (today_str,)
            ).fetchone()
            t_rev = t_row["rev"] or 0.0
            t_prf = t_row["prf"] or 0.0
            t_cnt = t_row["cnt"] or 0
            avg_chk = (t_rev / t_cnt) if t_cnt > 0 else 0.0
            margin = (t_prf / t_rev * 100.0) if t_rev > 0 else 0.0

            self.root.ids.lbl_boss_today_rev.text = f"{t_rev:.2f} ₽"
            self.root.ids.lbl_boss_today_metrics.text = (
                f"Прибыль: {t_prf:.0f} ₽  |  Чеков: {t_cnt}  |  Ср. чек: {avg_chk:.0f} ₽  |  Маржа: {margin:.1f}%"
            )

            # 2. График выручки за 7 дней
            chart_data = []
            for i in range(6, -1, -1):
                d = today - timedelta(days=i)
                d_str = d.strftime("%Y-%m-%d")
                lbl_str = d.strftime("%d.%m")
                r = conn.execute("SELECT SUM(total) as s FROM checks WHERE day = ?", (d_str,)).fetchone()
                chart_data.append((lbl_str, r["s"] or 0.0))
            self.root.ids.boss_chart_widget.set_data(chart_data)

            # 3. Что приносит деньги (по типам)
            types_rows = conn.execute('''
                SELECT type, SUM(total) as rev, SUM(total - cost) as prf
                FROM check_items GROUP BY type
            ''').fetchall()
            t_lines = []
            for r in types_rows:
                name = "Пролив" if r["type"] == "brew" else "С собой"
                t_lines.append(f"• {name}: {r['rev']:.0f} ₽ (прибыль {r['prf']:.0f} ₽)")
            self.root.ids.lbl_boss_types.text = "\n".join(t_lines) if t_lines else "Нет продаж"

            # 4. Топ сортов по прибыли
            top_rows = conn.execute('''
                SELECT t.name, SUM(ci.total - ci.cost) as prf
                FROM check_items ci JOIN teas t ON ci.tea_id = t.id
                GROUP BY ci.tea_id ORDER BY prf DESC LIMIT 5
            ''').fetchall()
            top_lines = [f"{i}. {r['name']}: +{r['prf']:.0f} ₽" for i, r in enumerate(top_rows, 1)]
            self.root.ids.lbl_boss_top_teas.text = "\n".join(top_lines) if top_lines else "Нет продаж"

            # 5. Статусы остатков: нет (0), мало (<50), средне (<150), ок
            teas = conn.execute("SELECT name, stock FROM teas ORDER BY stock ASC").fetchall()
            st_lines = []
            for t in teas:
                s = t["stock"]
                if s <= 0:
                    badge = "[color=#B71C1C][b]НЕТ (0 г)[/b][/color]"
                elif s < 50:
                    badge = f"[color=#E65100][b]МАЛО ({s:.0f} г)[/b][/color]"
                elif s < 150:
                    badge = f"[color=#F9A825][b]СРЕДНЕ ({s:.0f} г)[/b][/color]"
                else:
                    badge = f"[color=#2E7D32][b]ОК ({s:.0f} г)[/b][/color]"
                st_lines.append(f"• {t['name']} — {badge}")
            self.root.ids.lbl_boss_stock_statuses.text = "\n".join(st_lines) if st_lines else "Склад пуст"

            # 6. История закупочных цен
            hist_rows = conn.execute('''
                SELECT ph.*, t.name as tea_name
                FROM price_history ph
                LEFT JOIN teas t ON ph.tea_id = t.id
                ORDER BY ph.id DESC LIMIT 10
            ''').fetchall()
            h_lines = []
            for h in hist_rows:
                diff = h["new_cost"] - h["old_cost"]
                if diff > 0:
                    diff_str = f"[color=#D32F2F]+{diff:.2f} ₽[/color]"
                else:
                    diff_str = f"[color=#2E7D32]{diff:.2f} ₽[/color]"
                dt_short = h["changed_at"][:10]
                t_name = h["tea_name"] or "Удалённый сорт"
                h_lines.append(f"• {dt_short} | {t_name}: {h['old_cost']:.2f} → {h['new_cost']:.2f} ₽ ({diff_str})")
            self.root.ids.lbl_boss_price_history.text = (
                "\n".join(h_lines) if h_lines else "Закупочные цены ещё не менялись."
            )

            # 7. Деньги в кассе + инкассации за сегодня
            cash, card, total = self.get_cash_balances(conn)
            col_row = conn.execute(
                "SELECT SUM(amount) as s FROM cash_operations WHERE day = ? AND type = 'collection'",
                (today_str,)
            ).fetchone()
            today_col = col_row["s"] or 0.0
            self.root.ids.lbl_boss_cash_summary.text = (
                f"Наличные: {cash:.2f} ₽  |  Безнал: {card:.2f} ₽  |  Всего: {total:.2f} ₽\n"
                f"Инкассаций за сегодня: {today_col:.2f} ₽"
            )


if __name__ == "__main__":
    TeaCashboxApp().run()
