import hashlib
import json
import os
import re
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk


APP_NAME = "SPPHC"
DB_FILE = "spphc_users.json"
SETTINGS_FILE = "spphc_settings.json"


THEMES = {
    "light": {
        "ctk_mode": "Light",
        "bg": "#FFFFFF",
        "surface": "#F8FAFC",
        "card": "#F6F7F9",
        "card_hover": "#EEF1F5",
        "entry_bg": "#FFFFFF",
        "entry_edit_bg": "#F8FAFC",
        "input_bg": "#FFFFFF",
        "input_disabled": "#EEF1F5",
        "border": "#E5E7EB",
        "border_focus": "#0F9D76",
        "accent": "#0F9D76",
        "accent_hover": "#0B8261",
        "accent_soft": "#E6F6F1",
        "accent_soft_hover": "#D1EFE5",
        "text": "#111827",
        "text_muted": "#6B7280",
        "secondary_btn_bg": "#FFFFFF",
        "secondary_btn_text": "#111827",
        "danger_btn_bg": "#FFFFFF",
        "danger_btn_hover": "#FEE2E2",
        "danger_btn_text": "#DC2626",
        "allergy_bg": "#FEF2F2",
        "allergy_text": "#991B1B",
        "chart_bg": "#FFFFFF",
        "chart_grid": "#E5E7EB",
    },
    "dark": {
        "ctk_mode": "Dark",
        "bg": "#0B1120",
        "surface": "#111827",
        "card": "#151F32",
        "card_hover": "#1E2B45",
        "entry_bg": "#0F172A",
        "entry_edit_bg": "#131E33",
        "input_bg": "#0F172A",
        "input_disabled": "#1E293B",
        "border": "#263349",
        "border_focus": "#10B981",
        "accent": "#10B981",
        "accent_hover": "#059669",
        "accent_soft": "#13392E",
        "accent_soft_hover": "#17483A",
        "text": "#F1F5F9",
        "text_muted": "#94A3B8",
        "secondary_btn_bg": "#1E293B",
        "secondary_btn_text": "#E2E8F0",
        "danger_btn_bg": "#1E293B",
        "danger_btn_hover": "#3F1D24",
        "danger_btn_text": "#FCA5A5",
        "allergy_bg": "#3A1820",
        "allergy_text": "#FECACA",
        "chart_bg": "#0F172A",
        "chart_grid": "#263349",
    },
}


def normalize_snils(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def format_snils(digits: str) -> str:
    d = (digits or "")[:11]
    if len(d) <= 3:
        return d
    if len(d) <= 6:
        return f"{d[:3]}-{d[3:]}"
    if len(d) <= 9:
        return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    return f"{d[:3]}-{d[3:6]}-{d[6:9]} {d[9:]}"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def format_duration_minutes(total_min: int) -> str:
    m = max(0, int(total_min or 0))
    return f"{m // 60} ч {m % 60:02d} мин"


def format_now_dt() -> str:
    return datetime.now().strftime("%d.%m.%Y %H:%M")


def format_today_date() -> str:
    return datetime.now().strftime("%d.%m.%Y")


def parse_ru_datetime(raw: str):
    text = (raw or "").strip()
    m = re.match(r"^(\d{2})\.(\d{2})\.(\d{4})\s+(\d{1,2}):(\d{2})$", text)
    if not m:
        return None
    day, month, year, hour, minute = map(int, m.groups())
    try:
        return datetime(year, month, day, hour, minute)
    except ValueError:
        return None


def format_ru_datetime(dt: datetime) -> str:
    return dt.strftime("%d.%m.%Y %H:%M")


def ensure_user_defaults(u: dict) -> dict:
    u.setdefault("exams", [])
    u.setdefault("food_diary", [])
    u.setdefault("glucose_logs", [])
    u.setdefault("reminders", [])
    u.setdefault("steps_logs", [])
    u.setdefault("sleep_logs", [])
    u.setdefault("allergy", "Нет")
    return u


class SPPHCApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.current_theme = self._load_theme()
        ctk.set_appearance_mode(THEMES[self.current_theme]["ctk_mode"])

        self.title(f"{APP_NAME} — Карманный центр здоровья")
        self.geometry("460x780")
        self.minsize(400, 640)

        self.current_user = None
        self.active_page = "login"
        self.editing_state = {"section": None, "index": None}

        self.configure(fg_color=self.c("bg"))

        self._build_topbar()

        self.body_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=self.c("bg"),
            corner_radius=0,
        )
        self.body_scroll.pack(fill="both", expand=True)

        self.page_container = ctk.CTkFrame(self.body_scroll, fg_color="transparent")
        self.page_container.pack(fill="x", padx=18, pady=(4, 24))

        self.toast_label = ctk.CTkLabel(
            self,
            text="",
            fg_color="#111827",
            text_color="#FFFFFF",
            corner_radius=14,
            font=("Segoe UI", 12, "bold"),
            padx=14,
            pady=8,
        )
        self._toast_after_id = None

        self.switch_page("login")

    def c(self, key: str) -> str:
        return THEMES[self.current_theme][key]

    def _load_theme(self) -> str:
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if data.get("theme") in ("light", "dark"):
                    return data["theme"]
            except Exception:
                pass
        return "light"

    def _save_theme(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({"theme": self.current_theme}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def toggle_theme(self):
        self.current_theme = "dark" if self.current_theme == "light" else "light"
        self._save_theme()
        ctk.set_appearance_mode(THEMES[self.current_theme]["ctk_mode"])
        self.configure(fg_color=self.c("bg"))
        self.body_scroll.configure(fg_color=self.c("bg"))
        self._rebuild_topbar()
        self.render_current_page(preserve_editing=True)
        self.show_toast("Включена тёмная тема" if self.current_theme == "dark" else "Включена светлая тема")

    def show_toast(self, msg: str):
        if self._toast_after_id:
            self.after_cancel(self._toast_after_id)
        bg = "#E2E8F0" if self.current_theme == "dark" else "#111827"
        fg = "#0F172A" if self.current_theme == "dark" else "#FFFFFF"
        self.toast_label.configure(text=msg, fg_color=bg, text_color=fg)
        self.toast_label.place(relx=0.5, rely=0.95, anchor="s")
        self.toast_label.lift()
        self._toast_after_id = self.after(3000, self.toast_label.place_forget)

    # ==================== ХРАНИЛИЩЕ ====================
    def load_db(self) -> dict:
        if not os.path.exists(DB_FILE):
            return {}
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def save_db(self, db: dict):
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)

    def persist_current_user(self):
        if not self.current_user:
            return
        ensure_user_defaults(self.current_user)
        db = self.load_db()
        db[self.current_user["snils_digits"]] = self.current_user
        self.save_db(db)

    # ==================== ШАПКА (TOPBAR) ====================
    def _build_topbar(self):
        self.topbar = ctk.CTkFrame(
            self,
            height=58,
            fg_color=self.c("bg"),
            corner_radius=0,
        )
        self.topbar.pack(fill="x", side="top")
        self.topbar.pack_propagate(False)

        self.topbar_divider = ctk.CTkFrame(self, height=1, fg_color=self.c("border"), corner_radius=0)
        self.topbar_divider.pack(fill="x", side="top")

        self._rebuild_topbar()

    def _rebuild_topbar(self):
        self.topbar.configure(fg_color=self.c("bg"))
        self.topbar_divider.configure(fg_color=self.c("border"))
        for child in self.topbar.winfo_children():
            child.destroy()

        left = ctk.CTkFrame(self.topbar, fg_color="transparent")
        left.pack(side="left", padx=14)

        if self.current_user and self.active_page != "home":
            btn_back = ctk.CTkButton(
                left,
                text="←",
                width=34,
                height=34,
                corner_radius=17,
                fg_color=self.c("card"),
                hover_color=self.c("card_hover"),
                text_color=self.c("text"),
                border_width=1,
                border_color=self.c("border"),
                font=("Segoe UI", 15, "bold"),
                command=lambda: self.switch_page("home"),
            )
            btn_back.pack(side="left", padx=(0, 8))

        brand_frame = ctk.CTkFrame(left, fg_color="transparent", cursor="hand2")
        brand_frame.pack(side="left")

        badge = ctk.CTkLabel(
            brand_frame,
            text="+",
            width=26,
            height=26,
            corner_radius=8,
            fg_color=self.c("accent"),
            text_color="#FFFFFF",
            font=("Segoe UI", 16, "bold"),
        )
        badge.pack(side="left", padx=(0, 7))

        title_lbl = ctk.CTkLabel(
            brand_frame,
            text=APP_NAME,
            text_color=self.c("text"),
            font=("Segoe UI", 15, "bold"),
        )
        title_lbl.pack(side="left")

        for w in (brand_frame, badge, title_lbl):
            w.bind("<Button-1>", lambda _e: self.switch_page("home" if self.current_user else "login"))

        right = ctk.CTkFrame(self.topbar, fg_color="transparent")
        right.pack(side="right", padx=14)

        theme_icon = "☀" if self.current_theme == "dark" else "☾"
        btn_theme = ctk.CTkButton(
            right,
            text=theme_icon,
            width=34,
            height=34,
            corner_radius=17,
            fg_color=self.c("card"),
            hover_color=self.c("card_hover"),
            text_color=self.c("text"),
            border_width=1,
            border_color=self.c("border"),
            font=("Segoe UI", 15, "bold"),
            command=self.toggle_theme,
        )
        btn_theme.pack(side="left", padx=(0, 6))

        if self.current_user:
            short_name = self.current_user.get("name") or self.current_user.get("fio") or ""
            status_btn = ctk.CTkButton(
                right,
                text=f"● {short_name} • Профиль",
                height=28,
                corner_radius=14,
                fg_color=self.c("accent_soft"),
                hover_color=self.c("accent_soft_hover"),
                text_color=self.c("accent"),
                font=("Segoe UI", 11, "bold"),
                command=lambda: self.switch_page("user_profile"),
            )
            status_btn.pack(side="left")
        else:
            guest_lbl = ctk.CTkLabel(
                right,
                text="Гость",
                height=28,
                corner_radius=14,
                fg_color=self.c("card"),
                text_color=self.c("text_muted"),
                font=("Segoe UI", 11, "bold"),
                padx=10,
            )
            guest_lbl.pack(side="left")

    # ==================== НАВИГАЦИЯ ====================
    def switch_page(self, page_key: str):
        protected = {"home", "food_diary", "glucose", "medcard", "steps", "sleep", "user_profile", "reminders"}
        if page_key in protected and not self.current_user:
            page_key = "login"
        self.editing_state = {"section": None, "index": None}
        self.active_page = page_key
        self._rebuild_topbar()
        self.render_current_page(preserve_editing=False)

    def render_current_page(self, preserve_editing: bool = False):
        if not preserve_editing:
            self.editing_state = {"section": None, "index": None}

        for child in self.page_container.winfo_children():
            child.destroy()

        self.body_scroll._parent_canvas.yview_moveto(0)

        mapping = {
            "login": self.render_login_page,
            "register": self.render_register_page,
            "home": self.render_home_page,
            "food_diary": self.render_food_diary_page,
            "glucose": self.render_glucose_page,
            "medcard": self.render_medcard_page,
            "steps": self.render_steps_page,
            "sleep": self.render_sleep_page,
            "user_profile": self.render_user_profile_page,
            "reminders": self.render_reminders_page,
        }
        renderer = mapping.get(self.active_page, self.render_login_page)
        renderer()

    def start_edit(self, section: str, index: int):
        self.editing_state = {"section": section, "index": index}
        self.render_current_page(preserve_editing=True)

    def cancel_edit(self):
        self.editing_state = {"section": None, "index": None}
        self.render_current_page(preserve_editing=True)

    # ==================== ВСПОМОГАТЕЛЬНЫЕ UI-ЭЛЕМЕНТЫ ====================
    def add_header(self, kicker: str, title: str):
        ctk.CTkLabel(
            self.page_container,
            text=kicker.upper(),
            text_color=self.c("accent"),
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(10, 0))

        ctk.CTkLabel(
            self.page_container,
            text=title,
            text_color=self.c("text"),
            font=("Segoe UI", 22, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 12))

    def make_card(self) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            self.page_container,
            fg_color=self.c("card"),
            corner_radius=18,
        )
        card.pack(fill="x", pady=(0, 12))
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=16)
        return inner

    def make_field(self, parent, label_text: str, placeholder: str = "", value: str = "", readonly: bool = False, show: str = "") -> ctk.CTkEntry:
        ctk.CTkLabel(
            parent,
            text=label_text,
            text_color=self.c("text_muted"),
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 3))

        entry = ctk.CTkEntry(
            parent,
            height=38,
            corner_radius=12,
            border_width=1,
            border_color=self.c("border"),
            fg_color=self.c("input_disabled") if readonly else self.c("input_bg"),
            text_color=self.c("text_muted") if readonly else self.c("text"),
            placeholder_text=placeholder,
            font=("Segoe UI", 13),
            show=show,
        )
        if value:
            entry.insert(0, value)
        if readonly:
            entry.configure(state="readonly")
        entry.pack(fill="x", pady=(0, 8))
        return entry

    def make_option_menu(self, parent, label_text: str, values: list, current: str = "") -> ctk.CTkOptionMenu:
        ctk.CTkLabel(
            parent,
            text=label_text,
            text_color=self.c("text_muted"),
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 3))

        menu = ctk.CTkOptionMenu(
            parent,
            values=values,
            height=38,
            corner_radius=12,
            fg_color=self.c("input_bg"),
            button_color=self.c("card_hover"),
            button_hover_color=self.c("border"),
            text_color=self.c("text"),
            dropdown_fg_color=self.c("input_bg"),
            dropdown_text_color=self.c("text"),
            dropdown_hover_color=self.c("accent_soft"),
            font=("Segoe UI", 13),
        )
        if current in values:
            menu.set(current)
        else:
            menu.set(values[0])
        menu.pack(fill="x", pady=(0, 8))
        return menu

    def make_primary_btn(self, parent, text: str, command):
        btn = ctk.CTkButton(
            parent,
            text=text,
            height=38,
            corner_radius=19,
            fg_color=self.c("accent"),
            hover_color=self.c("accent_hover"),
            text_color="#FFFFFF",
            font=("Segoe UI", 13, "bold"),
            command=command,
        )
        btn.pack(fill="x", pady=(0, 8))
        return btn

    def make_secondary_btn(self, parent, text: str, command):
        btn = ctk.CTkButton(
            parent,
            text=text,
            height=36,
            corner_radius=18,
            fg_color=self.c("secondary_btn_bg"),
            hover_color=self.c("card_hover"),
            text_color=self.c("secondary_btn_text"),
            border_width=1,
            border_color=self.c("border"),
            font=("Segoe UI", 12, "bold"),
            command=command,
        )
        btn.pack(fill="x", pady=(0, 8))
        return btn

    def make_danger_btn(self, parent, text: str, command):
        btn = ctk.CTkButton(
            parent,
            text=text,
            height=36,
            corner_radius=18,
            fg_color=self.c("danger_btn_bg"),
            hover_color=self.c("danger_btn_hover"),
            text_color=self.c("danger_btn_text"),
            border_width=1,
            border_color=self.c("border"),
            font=("Segoe UI", 12, "bold"),
            command=command,
        )
        btn.pack(fill="x", pady=(0, 8))
        return btn

    def bind_snils_mask(self, entry: ctk.CTkEntry):
        def _on_key(_event):
            pos = entry.index(tk.INSERT)
            formatted = format_snils(normalize_snils(entry.get()))
            if entry.get() != formatted:
                entry.delete(0, tk.END)
                entry.insert(0, formatted)
                entry.icursor(min(len(formatted), pos + 1))

        entry.bind("<KeyRelease>", _on_key)

    def validate_text(self, val: str, title: str, extra_chars: str = "- "):
        trimmed = (val or "").strip()
        if not trimmed:
            self.show_toast(f"Поле «{title}» не заполнено.")
            return None
        for ch in trimmed:
            if not ch.isalpha() and ch not in extra_chars:
                self.show_toast(f"Поле «{title}» заполнено неверно.")
                return None
        return trimmed

    # ==================== ЭКРАН ВХОДА ====================
    def render_login_page(self):
        self.add_header(f"{APP_NAME} • ВХОД", "Вход в аккаунт")
        card = self.make_card()

        fio_entry = self.make_field(card, "ФИО *", "Иван Иванов")
        snils_entry = self.make_field(card, "СНИЛС *", "123-456-789 01")
        self.bind_snils_mask(snils_entry)
        pass_entry = self.make_field(card, "Пароль *", "Введите пароль", show="•")

        show_var = ctk.BooleanVar(value=False)
        chk = ctk.CTkCheckBox(
            card,
            text="Показать пароль",
            variable=show_var,
            text_color=self.c("text_muted"),
            fg_color=self.c("accent"),
            hover_color=self.c("accent_hover"),
            font=("Segoe UI", 12),
            command=lambda: pass_entry.configure(show="" if show_var.get() else "•"),
        )
        chk.pack(anchor="w", pady=(2, 12))

        def _do_login():
            fio_in = " ".join(fio_entry.get().strip().split())
            snils_digits = normalize_snils(snils_entry.get())
            pwd = pass_entry.get()
            if not fio_in:
                return self.show_toast("Введите ФИО.")
            if len(snils_digits) != 11:
                return self.show_toast("СНИЛС должен содержать 11 цифр.")
            if not pwd:
                return self.show_toast("Введите пароль.")

            db = self.load_db()
            user = db.get(snils_digits)
            if not user:
                return self.show_toast("Аккаунт с таким СНИЛС не найден.")
            stored_fio = " ".join((user.get("fio") or "").strip().split()).lower()
            if stored_fio != fio_in.lower():
                return self.show_toast("ФИО не совпадает с данными аккаунта.")
            if user.get("password_hash") != hash_password(pwd):
                return self.show_toast("Неверный пароль.")

            self.current_user = ensure_user_defaults(user)
            self.switch_page("home")

        self.make_primary_btn(card, "Войти", _do_login)
        ctk.CTkFrame(card, height=1, fg_color=self.c("border")).pack(fill="x", pady=(4, 10))
        self.make_secondary_btn(card, "Регистрация нового аккаунта", lambda: self.switch_page("register"))

    # ==================== ЭКРАН РЕГИСТРАЦИИ ====================
    def render_register_page(self):
        self.add_header("РЕГИСТРАЦИЯ", "Создание аккаунта")
        card = self.make_card()

        name_e = self.make_field(card, "Имя *", "Например: Иван")
        surname_e = self.make_field(card, "Фамилия *", "Например: Иванов")
        snils_e = self.make_field(card, "СНИЛС *", "123-456-789 01")
        self.bind_snils_mask(snils_e)
        phone_e = self.make_field(card, "Номер телефона *", "+7 (999) 123-45-67")
        country_e = self.make_field(card, "Страна *", "Россия")
        city_e = self.make_field(card, "Город проживания *", "Самара")
        addr_e = self.make_field(card, "Прописка *", "ул. Примерная, д. 10, кв. 5")
        dis_e = self.make_field(card, "Заболевания *", "Нет / укажите при наличии")
        pass_e = self.make_field(card, "Пароль (от 4 символов) *", "Введите пароль", show="•")
        pass2_e = self.make_field(card, "Повторите пароль *", "Повторите пароль", show="•")

        show_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            card,
            text="Показать пароль",
            variable=show_var,
            text_color=self.c("text_muted"),
            fg_color=self.c("accent"),
            hover_color=self.c("accent_hover"),
            font=("Segoe UI", 12),
            command=lambda: (
                pass_e.configure(show="" if show_var.get() else "•"),
                pass2_e.configure(show="" if show_var.get() else "•"),
            ),
        ).pack(anchor="w", pady=(2, 12))

        def _do_register():
            snils_digits = normalize_snils(snils_e.get())
            if len(snils_digits) != 11:
                return self.show_toast("СНИЛС должен содержать ровно 11 цифр.")
            db = self.load_db()
            if snils_digits in db:
                self.show_toast("Аккаунт с таким СНИЛС уже зарегистрирован! Выполните вход.")
                return self.switch_page("login")

            name = self.validate_text(name_e.get(), "Имя", "- ")
            if not name:
                return
            surname = self.validate_text(surname_e.get(), "Фамилия", "- ")
            if not surname:
                return

            phone = phone_e.get().strip()
            phone_digits = re.sub(r"\D", "", phone)
            if not phone or len(phone_digits) < 7 or not re.match(r"^[0-9+\-() ]+$", phone):
                return self.show_toast("Поле «Номер телефона» заполнено неверно.")

            country = self.validate_text(country_e.get(), "Страна", "- ")
            if not country:
                return
            city = self.validate_text(city_e.get(), "Город проживания", "- ")
            if not city:
                return
            address = self.validate_text(addr_e.get(), "Прописка", "- ,.0123456789/№")
            if not address:
                return
            diseases = self.validate_text(dis_e.get(), "Заболевания", "- ,.")
            if not diseases:
                return

            pwd = pass_e.get()
            pwd2 = pass2_e.get()
            if len(pwd) < 4:
                return self.show_toast("Пароль должен содержать минимум 4 символа.")
            if pwd != pwd2:
                return self.show_toast("Пароли не совпадают.")

            user_record = ensure_user_defaults({
                "fio": f"{name} {surname}".strip(),
                "name": name,
                "surname": surname,
                "snils": format_snils(snils_digits),
                "snils_digits": snils_digits,
                "phone": phone,
                "country": country,
                "city": city,
                "registration": address,
                "allergy": "Нет",
                "diseases": diseases,
                "exams": [],
                "food_diary": [],
                "glucose_logs": [],
                "reminders": [],
                "steps_logs": [],
                "sleep_logs": [],
                "password_hash": hash_password(pwd),
            })
            db[snils_digits] = user_record
            self.save_db(db)
            self.current_user = user_record
            self.show_toast(f"Аккаунт для {user_record['fio']} создан!")
            self.switch_page("home")

        self.make_primary_btn(card, "Зарегистрироваться", _do_register)
        self.make_secondary_btn(card, "Уже есть аккаунт — войти", lambda: self.switch_page("login"))

    # ==================== ГЛАВНАЯ ====================
    def render_home_page(self):
        ctk.CTkLabel(
            self.page_container,
            text="Карманный центр здоровья",
            text_color=self.c("text"),
            font=("Segoe UI", 22, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(12, 12))

        allergy = (self.current_user.get("allergy") or "").strip()
        none_vals = {"", "нет", "не указано", "не указаны", "отсутствует", "нет аллергии", "-"}
        if allergy and allergy.lower() not in none_vals:
            banner = ctk.CTkFrame(self.page_container, fg_color=self.c("allergy_bg"), corner_radius=12)
            banner.pack(fill="x", pady=(0, 12))
            ctk.CTkLabel(
                banner,
                text=f"⚠  Аллергия: {allergy}",
                text_color=self.c("allergy_text"),
                font=("Segoe UI", 12, "bold"),
                anchor="w",
            ).pack(fill="x", padx=12, pady=9)

        modules = [
            ("food_diary", "🍽", "#EEF2FF", "#3B389C", "Дневник питания", "Ежедневный контроль рациона и калорий."),
            ("glucose", "💧", "#FFF7ED", "#E85D1A", "Трекер глюкозы", "Мониторинг уровня сахара и график."),
            ("medcard", "📋", "#ECFDF5", "#118A5C", "Электронная медкарта", "Болезни пациента и результаты обследований."),
            ("steps", "👣", "#E6F6F1", "#0F9D76", "Счётчик шагов", "Ручной ввод шагов и контроль активности."),
            ("sleep", "🌙", "#EEF2FF", "#4F46E5", "Время сна", "Учёт времени отхода ко сну и пробуждения."),
        ]

        for page_key, icon, icon_bg, icon_fg, title, sub in modules:
            card = ctk.CTkFrame(
                self.page_container,
                fg_color=self.c("card"),
                corner_radius=18,
                cursor="hand2",
            )
            card.pack(fill="x", pady=(0, 10))

            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=12)

            ic = ctk.CTkLabel(
                row,
                text=icon,
                width=42,
                height=42,
                corner_radius=12,
                fg_color=icon_bg,
                text_color=icon_fg,
                font=("Segoe UI", 20, "bold"),
            )
            ic.pack(side="left", padx=(0, 12))

            txt = ctk.CTkFrame(row, fg_color="transparent")
            txt.pack(side="left", fill="x", expand=True)

            t_lbl = ctk.CTkLabel(txt, text=title, text_color=self.c("text"), font=("Segoe UI", 15, "bold"), anchor="w")
            t_lbl.pack(fill="x")
            s_lbl = ctk.CTkLabel(txt, text=sub, text_color=self.c("text_muted"), font=("Segoe UI", 12), anchor="w")
            s_lbl.pack(fill="x")

            for widget in (card, row, ic, txt, t_lbl, s_lbl):
                widget.bind("<Button-1>", lambda _e, k=page_key: self.switch_page(k))

    # ==================== ОБЩИЙ КАРКАС ОТДЕЛЬНОЙ КАРТОЧКИ ЗАПИСИ ====================
    def _build_entry_card_shell(self, parent, meta_text: str, main_text: str, note_text: str, on_edit, on_delete=None):
        box = ctk.CTkFrame(
            parent,
            fg_color=self.c("entry_bg"),
            border_width=1,
            border_color=self.c("border"),
            corner_radius=14,
        )
        box.pack(fill="x", pady=(0, 10))

        inner = ctk.CTkFrame(box, fg_color="transparent")
        inner.pack(fill="x", padx=12, pady=10)

        top = ctk.CTkFrame(inner, fg_color="transparent")
        top.pack(fill="x")

        info = ctk.CTkFrame(top, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkLabel(
            info,
            text=meta_text,
            text_color=self.c("text_muted"),
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            info,
            text=main_text,
            text_color=self.c("text"),
            font=("Segoe UI", 13, "bold"),
            anchor="w",
            wraplength=290,
            justify="left",
        ).pack(fill="x", pady=(2, 0))

        if note_text:
            ctk.CTkLabel(
                info,
                text=note_text,
                text_color=self.c("text_muted"),
                font=("Segoe UI", 12),
                anchor="w",
                wraplength=290,
                justify="left",
            ).pack(fill="x", pady=(3, 0))

        actions = ctk.CTkFrame(top, fg_color="transparent")
        actions.pack(side="right", anchor="n")

        ctk.CTkButton(
            actions,
            text="✎",
            width=30,
            height=30,
            corner_radius=10,
            fg_color=self.c("card"),
            hover_color=self.c("accent_soft"),
            text_color=self.c("text"),
            border_width=1,
            border_color=self.c("border"),
            font=("Segoe UI", 14),
            command=on_edit,
        ).pack(side="left")

        if on_delete is not None:
            ctk.CTkButton(
                actions,
                text="✕",
                width=30,
                height=30,
                corner_radius=10,
                fg_color=self.c("card"),
                hover_color=self.c("danger_btn_hover"),
                text_color=self.c("danger_btn_text"),
                border_width=1,
                border_color=self.c("border"),
                font=("Segoe UI", 13, "bold"),
                command=on_delete,
            ).pack(side="left", padx=(4, 0))

    def _build_edit_card_shell(self, parent, header_text: str):
        box = ctk.CTkFrame(
            parent,
            fg_color=self.c("entry_edit_bg"),
            border_width=2,
            border_color=self.c("border_focus"),
            corner_radius=14,
        )
        box.pack(fill="x", pady=(0, 10))

        inner = ctk.CTkFrame(box, fg_color="transparent")
        inner.pack(fill="x", padx=12, pady=10)

        ctk.CTkLabel(
            inner,
            text=header_text,
            text_color=self.c("accent"),
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        return inner

    def _add_edit_buttons(self, edit_parent, on_save):
        row = ctk.CTkFrame(edit_parent, fg_color="transparent")
        row.pack(fill="x", pady=(4, 0))

        ctk.CTkButton(
            row,
            text="Сохранить",
            height=36,
            corner_radius=18,
            fg_color=self.c("accent"),
            hover_color=self.c("accent_hover"),
            text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            command=on_save,
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(
            row,
            text="Отмена",
            height=36,
            corner_radius=18,
            fg_color=self.c("secondary_btn_bg"),
            hover_color=self.c("card_hover"),
            text_color=self.c("secondary_btn_text"),
            border_width=1,
            border_color=self.c("border"),
            font=("Segoe UI", 12, "bold"),
            command=self.cancel_edit,
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))

    # ==================== ДНЕВНИК ПИТАНИЯ ====================
    def render_food_diary_page(self):
        self.add_header("ДНЕВНИК ПИТАНИЯ", "Заполнение дневника питания")
        form_card = self.make_card()

        meal_options = ["Завтрак", "Обед", "Ужин", "Перекус"]
        meal_menu = self.make_option_menu(form_card, "Приём пищи *", meal_options)
        dish_e = self.make_field(form_card, "Блюдо / продукты *", "Например: Овсянка на воде с ягодами")
        kcal_e = self.make_field(form_card, "Калории (ккал) *", "Например: 320")
        note_e = self.make_field(form_card, "Комментарий", "Необязательно: порция, самочувствие")

        def _add_food():
            dish = dish_e.get().strip()
            kcal_raw = kcal_e.get().strip()
            note = note_e.get().strip()
            if not dish:
                return self.show_toast("Укажите блюдо или продукты.")
            if not kcal_raw.isdigit() or int(kcal_raw) <= 0:
                return self.show_toast("Укажите калории положительным числом.")

            self.current_user["food_diary"].append({
                "time": format_now_dt(),
                "meal_type": meal_menu.get(),
                "dish": dish,
                "calories": int(kcal_raw),
                "note": note,
            })
            self.persist_current_user()
            self.show_toast("Запись добавлена в дневник питания.")
            self.render_current_page()

        self.make_primary_btn(form_card, "Сохранить запись", _add_food)
        self.make_secondary_btn(form_card, "На главную", lambda: self.switch_page("home"))

        list_card = self.make_card()
        entries = self.current_user.get("food_diary", [])
        total_kcal = sum(int(e.get("calories", 0) or 0) for e in entries)

        hdr = ctk.CTkFrame(list_card, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(hdr, text="Записи питания", text_color=self.c("text"), font=("Segoe UI", 14, "bold")).pack(side="left")
        ctk.CTkLabel(
            hdr,
            text=f"{total_kcal} ккал",
            fg_color=self.c("accent_soft"),
            text_color=self.c("accent"),
            corner_radius=10,
            font=("Segoe UI", 12, "bold"),
            padx=10,
            pady=2,
        ).pack(side="right")

        if not entries:
            ctk.CTkLabel(
                list_card,
                text="Записей пока нет. Заполните форму выше и нажмите «Сохранить запись».",
                text_color=self.c("text_muted"),
                font=("Segoe UI", 12),
                anchor="w",
                wraplength=360,
                justify="left",
            ).pack(fill="x")
            return

        for idx in range(len(entries) - 1, -1, -1):
            entry = entries[idx]
            if self.editing_state["section"] == "food" and self.editing_state["index"] == idx:
                ed = self._build_edit_card_shell(list_card, f"Редактирование • {entry.get('time', '')}")
                ed_meal = self.make_option_menu(ed, "Приём пищи *", meal_options, entry.get("meal_type", "Завтрак"))
                ed_dish = self.make_field(ed, "Блюдо / продукты *", value=entry.get("dish", ""))
                ed_kcal = self.make_field(ed, "Калории (ккал) *", value=str(entry.get("calories", "")))
                ed_note = self.make_field(ed, "Комментарий", value=entry.get("note", ""))

                def _save_food_edit(i=idx, m=ed_meal, d=ed_dish, k=ed_kcal, n=ed_note):
                    dish_v = d.get().strip()
                    kcal_v = k.get().strip()
                    if not dish_v:
                        return self.show_toast("Укажите блюдо или продукты.")
                    if not kcal_v.isdigit() or int(kcal_v) <= 0:
                        return self.show_toast("Укажите калории положительным числом.")
                    self.current_user["food_diary"][i]["meal_type"] = m.get()
                    self.current_user["food_diary"][i]["dish"] = dish_v
                    self.current_user["food_diary"][i]["calories"] = int(kcal_v)
                    self.current_user["food_diary"][i]["note"] = n.get().strip()
                    self.editing_state = {"section": None, "index": None}
                    self.persist_current_user()
                    self.render_current_page()
                    self.show_toast("Запись питания обновлена.")

                self._add_edit_buttons(ed, _save_food_edit)
            else:
                self._build_entry_card_shell(
                    list_card,
                    meta_text=f"{entry.get('time', '')} • {entry.get('meal_type', '')}",
                    main_text=f"{entry.get('dish', '')} — {int(entry.get('calories', 0) or 0)} ккал",
                    note_text=entry.get("note", ""),
                    on_edit=lambda i=idx: self.start_edit("food", i),
                )

    # ==================== ТРЕКЕР ГЛЮКОЗЫ ====================
    def _get_sorted_glucose_with_refs(self):
        items = []
        for idx, entry in enumerate(self.current_user.get("glucose_logs", [])):
            items.append((idx, entry, parse_ru_datetime(entry.get("datetime", ""))))
        items.sort(key=lambda t: (t[2] is None, t[2] or datetime.max))
        return items

    def render_glucose_page(self):
        self.add_header("ТРЕКЕР ГЛЮКОЗЫ", "Уровень глюкозы в крови")
        form_card = self.make_card()

        ctx_options = ["Натощак", "До еды", "После еды (2 ч)", "Перед сном", "Другое"]
        val_e = self.make_field(form_card, "Уровень глюкозы (ммоль/л) *", "Например: 05.40 или 6.25")
        dt_e = self.make_field(form_card, "Дата и время замера *", "ДД.ММ.ГГГГ ЧЧ:ММ", value=format_now_dt())
        ctx_menu = self.make_option_menu(form_card, "Время замера относительно еды", ctx_options)
        note_e = self.make_field(form_card, "Комментарий", "Необязательно: самочувствие")

        def _add_glucose():
            raw_v = val_e.get().strip().replace(",", ".")
            try:
                val = float(raw_v)
            except ValueError:
                val = -1
            if not raw_v or val <= 0 or val > 50:
                return self.show_toast("Укажите уровень глюкозы числом от 0 до 50 ммоль/л.")
            parsed_dt = parse_ru_datetime(dt_e.get())
            if not parsed_dt:
                return self.show_toast("Введите дату и время в формате ДД.ММ.ГГГГ ЧЧ:ММ.")

            self.current_user["glucose_logs"].append({
                "value": round(val, 2),
                "datetime": format_ru_datetime(parsed_dt),
                "context": ctx_menu.get(),
                "note": note_e.get().strip(),
            })
            self.persist_current_user()
            self.show_toast(f"Замер {val:05.2f} ммоль/л сохранён.")
            self.render_current_page()

        self.make_primary_btn(form_card, "Сохранить замер", _add_glucose)
        self.make_secondary_btn(form_card, "На главную", lambda: self.switch_page("home"))

        list_card = self.make_card()
        sorted_items = self._get_sorted_glucose_with_refs()

        avg_text = "--"
        if len(sorted_items) >= 2:
            avg_val = sum(float(t[1].get("value", 0) or 0) for t in sorted_items) / len(sorted_items)
            avg_text = f"{avg_val:05.2f} ммоль/л"

        avg_row = ctk.CTkFrame(list_card, fg_color="transparent")
        avg_row.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(avg_row, text="Средний уровень:", text_color=self.c("text"), font=("Segoe UI", 14, "bold")).pack(side="left")
        ctk.CTkLabel(
            avg_row,
            text=avg_text,
            fg_color=self.c("accent_soft"),
            text_color=self.c("accent"),
            corner_radius=10,
            font=("Segoe UI", 12, "bold"),
            padx=10,
            pady=2,
        ).pack(side="right")

        canvas = tk.Canvas(
            list_card,
            height=180,
            bg=self.c("chart_bg"),
            highlightthickness=1,
            highlightbackground=self.c("border"),
        )
        canvas.pack(fill="x", pady=(0, 12))
        canvas.bind("<Configure>", lambda _e, c=canvas, s=sorted_items: self._draw_glucose_chart(c, s))

        ctk.CTkLabel(
            list_card,
            text="Записи измерений",
            text_color=self.c("text"),
            font=("Segoe UI", 14, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        if not sorted_items:
            ctk.CTkLabel(
                list_card,
                text="Измерений пока нет. Заполните форму выше и нажмите «Сохранить замер».",
                text_color=self.c("text_muted"),
                font=("Segoe UI", 12),
                anchor="w",
                wraplength=360,
                justify="left",
            ).pack(fill="x")
            return

        for idx, entry, _dt in reversed(sorted_items):
            if self.editing_state["section"] == "glucose" and self.editing_state["index"] == idx:
                ed = self._build_edit_card_shell(list_card, "Редактирование замера")
                ed_val = self.make_field(ed, "Уровень глюкозы (ммоль/л) *", value=f"{float(entry.get('value', 0)):.2f}")
                ed_dt = self.make_field(ed, "Дата и время замера *", value=entry.get("datetime", ""))
                ed_ctx = self.make_option_menu(ed, "Время замера относительно еды", ctx_options, entry.get("context", "Натощак"))
                ed_note = self.make_field(ed, "Комментарий", value=entry.get("note", ""))

                def _save_glucose_edit(i=idx, v=ed_val, d=ed_dt, c=ed_ctx, n=ed_note):
                    raw_v = v.get().strip().replace(",", ".")
                    try:
                        num_v = float(raw_v)
                    except ValueError:
                        num_v = -1
                    if not raw_v or num_v <= 0 or num_v > 50:
                        return self.show_toast("Укажите уровень глюкозы числом от 0 до 50 ммоль/л.")
                    parsed_dt = parse_ru_datetime(d.get())
                    if not parsed_dt:
                        return self.show_toast("Введите дату и время в формате ДД.ММ.ГГГГ ЧЧ:ММ.")
                    self.current_user["glucose_logs"][i]["value"] = round(num_v, 2)
                    self.current_user["glucose_logs"][i]["datetime"] = format_ru_datetime(parsed_dt)
                    self.current_user["glucose_logs"][i]["context"] = c.get()
                    self.current_user["glucose_logs"][i]["note"] = n.get().strip()
                    self.editing_state = {"section": None, "index": None}
                    self.persist_current_user()
                    self.render_current_page()
                    self.show_toast("Замер глюкозы обновлён.")

                self._add_edit_buttons(ed, _save_glucose_edit)
            else:
                ctx_part = f" • {entry['context']}" if entry.get("context") else ""
                self._build_entry_card_shell(
                    list_card,
                    meta_text=f"{entry.get('datetime', '')}{ctx_part}",
                    main_text=f"{float(entry.get('value', 0)):05.2f} ммоль/л",
                    note_text=entry.get("note", ""),
                    on_edit=lambda i=idx: self.start_edit("glucose", i),
                )

    def _draw_glucose_chart(self, canvas: tk.Canvas, sorted_items: list):
        canvas.delete("all")
        w = max(canvas.winfo_width(), 320)
        h = max(canvas.winfo_height(), 180)

        muted = self.c("text_muted")
        grid = self.c("chart_grid")
        line_col = self.c("accent")
        point_fill = self.c("chart_bg")
        txt_col = self.c("text")

        entries = [t[1] for t in sorted_items]
        if not entries:
            canvas.create_text(w / 2, h / 2, text="Недостаточно данных для графика", fill=muted, font=("Segoe UI", 12))
            return

        pad_l, pad_r, pad_t, pad_b = 46, 16, 20, 28
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        vals = [float(e.get("value", 0) or 0) for e in entries]
        min_v, max_v = min(vals), max(vals)
        if abs(max_v - min_v) < 0.01:
            min_v = max(0.0, min_v - 1.0)
            max_v = max_v + 1.0
        else:
            margin = (max_v - min_v) * 0.15
            min_v = max(0.0, min_v - margin)
            max_v = max_v + margin

        for i in range(4):
            frac = i / 3.0
            y = pad_t + plot_h * (1.0 - frac)
            v = min_v + (max_v - min_v) * frac
            canvas.create_line(pad_l, y, w - pad_r, y, fill=grid, dash=(3, 3))
            canvas.create_text(pad_l - 6, y, text=f"{v:05.2f}", fill=muted, anchor="e", font=("Segoe UI", 9))

        n = len(entries)
        pts = []
        for idx, e in enumerate(entries):
            x = pad_l + plot_w / 2.0 if n == 1 else pad_l + (idx / (n - 1)) * plot_w
            norm_y = (float(e.get("value", 0) or 0) - min_v) / (max_v - min_v)
            y = pad_t + plot_h * (1.0 - norm_y)
            pts.append((x, y, e))

        if len(pts) >= 2:
            flat = []
            for x, y, _ in pts:
                flat.extend([x, y])
            canvas.create_line(*flat, fill=line_col, width=2.2)

        for idx, (x, y, e) in enumerate(pts):
            val_str = f"{float(e.get('value', 0)):05.2f}"
            dt_str = str(e.get("datetime", ""))
            short_dt = dt_str[5:11] if len(dt_str) >= 16 else dt_str

            canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill=point_fill, outline=line_col, width=2)
            canvas.create_text(x, y - 10, text=val_str, fill=txt_col, font=("Segoe UI", 9, "bold"))

            if n <= 5 or idx in (0, n - 1) or idx % max(1, n // 3) == 0:
                canvas.create_text(x, h - pad_b + 14, text=short_dt, fill=muted, font=("Segoe UI", 9))

    # ==================== ЭЛЕКТРОННАЯ МЕДКАРТА ====================
    def render_medcard_page(self):
        self.add_header("ЭЛЕКТРОННАЯ МЕДКАРТА", "Болезни и обследования")
        form_card = self.make_card()

        dis_e = self.make_field(form_card, "Болезни пациента *", "Например: Гипертония", value=self.current_user.get("diseases", ""))
        title_e = self.make_field(form_card, "Обследование / анализ *", "Например: HbA1c")
        res_e = self.make_field(form_card, "Результат обследования *", "Например: 5.8% (норма)")
        note_e = self.make_field(form_card, "Комментарий врача", "Необязательно")

        def _add_medcard():
            diseases = dis_e.get().strip()
            title = title_e.get().strip()
            result = res_e.get().strip()
            note = note_e.get().strip()

            if not diseases:
                return self.show_toast("Укажите заболевания пациента.")
            if not title and not result:
                self.current_user["diseases"] = diseases
                self.persist_current_user()
                self.show_toast("Данные о болезнях обновлены.")
                return self.render_current_page()
            if not title:
                return self.show_toast("Укажите название обследования.")
            if not result:
                return self.show_toast("Укажите результат обследования.")

            self.current_user["diseases"] = diseases
            self.current_user["exams"].append({
                "date": format_today_date(),
                "title": title,
                "result": result,
                "note": note,
            })
            self.persist_current_user()
            self.show_toast("Запись об обследовании добавлена.")
            self.render_current_page()

        self.make_primary_btn(form_card, "Сохранить запись", _add_medcard)
        self.make_secondary_btn(form_card, "Выписка (.txt)", self.export_profile_txt)
        self.make_secondary_btn(form_card, "На главную", lambda: self.switch_page("home"))

        list_card = self.make_card()
        summary = ctk.CTkFrame(
            list_card,
            fg_color=self.c("entry_bg"),
            border_width=1,
            border_color=self.c("border"),
            corner_radius=12,
        )
        summary.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            summary,
            text=(
                f"Пациент: {self.current_user.get('fio', '')}\n"
                f"СНИЛС: {self.current_user.get('snils', '')}\n"
                f"Болезни: {self.current_user.get('diseases', 'Не указаны')}"
            ),
            text_color=self.c("text"),
            font=("Segoe UI", 12),
            anchor="w",
            justify="left",
        ).pack(fill="x", padx=12, pady=10)

        ctk.CTkLabel(
            list_card,
            text="Записи обследований",
            text_color=self.c("text"),
            font=("Segoe UI", 14, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        exams = self.current_user.get("exams", [])
        if not exams:
            ctk.CTkLabel(
                list_card,
                text="Обследований пока нет. Заполните форму выше и нажмите «Сохранить запись».",
                text_color=self.c("text_muted"),
                font=("Segoe UI", 12),
                anchor="w",
                wraplength=360,
                justify="left",
            ).pack(fill="x")
            return

        for idx in range(len(exams) - 1, -1, -1):
            exam = exams[idx]
            if self.editing_state["section"] == "medcard" and self.editing_state["index"] == idx:
                ed = self._build_edit_card_shell(list_card, "Редактирование обследования")
                ed_date = self.make_field(ed, "Дата *", value=exam.get("date", ""))
                ed_title = self.make_field(ed, "Обследование / анализ *", value=exam.get("title", ""))
                ed_res = self.make_field(ed, "Результат обследования *", value=exam.get("result", ""))
                ed_note = self.make_field(ed, "Комментарий врача", value=exam.get("note", ""))

                def _save_exam_edit(i=idx, d=ed_date, t=ed_title, r=ed_res, n=ed_note):
                    if not d.get().strip():
                        return self.show_toast("Укажите дату обследования.")
                    if not t.get().strip():
                        return self.show_toast("Укажите название обследования.")
                    if not r.get().strip():
                        return self.show_toast("Укажите результат обследования.")
                    self.current_user["exams"][i]["date"] = d.get().strip()
                    self.current_user["exams"][i]["title"] = t.get().strip()
                    self.current_user["exams"][i]["result"] = r.get().strip()
                    self.current_user["exams"][i]["note"] = n.get().strip()
                    self.editing_state = {"section": None, "index": None}
                    self.persist_current_user()
                    self.render_current_page()
                    self.show_toast("Запись обследования обновлена.")

                self._add_edit_buttons(ed, _save_exam_edit)
            else:
                self._build_entry_card_shell(
                    list_card,
                    meta_text=exam.get("date", ""),
                    main_text=f"{exam.get('title', '')}: {exam.get('result', '')}",
                    note_text=exam.get("note", ""),
                    on_edit=lambda i=idx: self.start_edit("medcard", i),
                )

    # ==================== СЧЁТЧИК ШАГОВ ====================
    def render_steps_page(self):
        self.add_header("СЧЁТЧИК ШАГОВ", "Учёт шагов (ручной ввод)")
        form_card = self.make_card()

        cnt_e = self.make_field(form_card, "Количество шагов *", "Например: 7500")
        dt_e = self.make_field(form_card, "Дата и время *", "ДД.ММ.ГГГГ ЧЧ:ММ", value=format_now_dt())
        note_e = self.make_field(form_card, "Комментарий", "Необязательно: прогулка, тренировка")

        def _add_steps():
            cnt_raw = re.sub(r"\s+", "", cnt_e.get().strip())
            if not cnt_raw.isdigit() or int(cnt_raw) <= 0:
                return self.show_toast("Введите количество шагов положительным целым числом.")
            parsed_dt = parse_ru_datetime(dt_e.get())
            if not parsed_dt:
                return self.show_toast("Введите дату и время в формате ДД.ММ.ГГГГ ЧЧ:ММ.")

            self.current_user["steps_logs"].append({
                "steps": int(cnt_raw),
                "datetime": format_ru_datetime(parsed_dt),
                "note": note_e.get().strip(),
            })
            self.persist_current_user()
            self.show_toast(f"Запись ({int(cnt_raw)} шагов) сохранена.")
            self.render_current_page()

        self.make_primary_btn(form_card, "Сохранить шаги", _add_steps)
        self.make_secondary_btn(form_card, "На главную", lambda: self.switch_page("home"))

        list_card = self.make_card()
        entries = self.current_user.get("steps_logs", [])
        total_steps = sum(int(e.get("steps", 0) or 0) for e in entries)

        hdr = ctk.CTkFrame(list_card, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(hdr, text="Записи шагов", text_color=self.c("text"), font=("Segoe UI", 14, "bold")).pack(side="left")
        ctk.CTkLabel(
            hdr,
            text=f"{total_steps} шагов",
            fg_color=self.c("accent_soft"),
            text_color=self.c("accent"),
            corner_radius=10,
            font=("Segoe UI", 12, "bold"),
            padx=10,
            pady=2,
        ).pack(side="right")

        if not entries:
            ctk.CTkLabel(
                list_card,
                text="Записей о шагах пока нет. Введите количество шагов выше и нажмите «Сохранить шаги».",
                text_color=self.c("text_muted"),
                font=("Segoe UI", 12),
                anchor="w",
                wraplength=360,
                justify="left",
            ).pack(fill="x")
            return

        for idx in range(len(entries) - 1, -1, -1):
            entry = entries[idx]
            if self.editing_state["section"] == "steps" and self.editing_state["index"] == idx:
                ed = self._build_edit_card_shell(list_card, "Редактирование записи шагов")
                ed_cnt = self.make_field(ed, "Количество шагов *", value=str(entry.get("steps", "")))
                ed_dt = self.make_field(ed, "Дата и время *", value=entry.get("datetime", ""))
                ed_note = self.make_field(ed, "Комментарий", value=entry.get("note", ""))

                def _save_steps_edit(i=idx, c=ed_cnt, d=ed_dt, n=ed_note):
                    cnt_v = re.sub(r"\s+", "", c.get().strip())
                    if not cnt_v.isdigit() or int(cnt_v) <= 0:
                        return self.show_toast("Введите количество шагов положительным целым числом.")
                    parsed_dt = parse_ru_datetime(d.get())
                    if not parsed_dt:
                        return self.show_toast("Введите дату и время в формате ДД.ММ.ГГГГ ЧЧ:ММ.")
                    self.current_user["steps_logs"][i]["steps"] = int(cnt_v)
                    self.current_user["steps_logs"][i]["datetime"] = format_ru_datetime(parsed_dt)
                    self.current_user["steps_logs"][i]["note"] = n.get().strip()
                    self.editing_state = {"section": None, "index": None}
                    self.persist_current_user()
                    self.render_current_page()
                    self.show_toast("Запись шагов обновлена.")

                self._add_edit_buttons(ed, _save_steps_edit)
            else:
                self._build_entry_card_shell(
                    list_card,
                    meta_text=entry.get("datetime", ""),
                    main_text=f"{int(entry.get('steps', 0) or 0)} шагов",
                    note_text=entry.get("note", ""),
                    on_edit=lambda i=idx: self.start_edit("steps", i),
                )

    # ==================== ВРЕМЯ СНА ====================
    def render_sleep_page(self):
        self.add_header("ВРЕМЯ СНА", "Отслеживание времени сна")
        form_card = self.make_card()

        now = datetime.now()
        default_start = (now - timedelta(days=1)).replace(hour=23, minute=0)
        start_e = self.make_field(form_card, "Когда уснул (дата и время) *", "ДД.ММ.ГГГГ ЧЧ:ММ", value=format_ru_datetime(default_start))
        end_e = self.make_field(form_card, "Когда встал (дата и время) *", "ДД.ММ.ГГГГ ЧЧ:ММ", value=format_ru_datetime(now))
        note_e = self.make_field(form_card, "Комментарий", "Необязательно: качество сна")

        def _add_sleep():
            start_dt = parse_ru_datetime(start_e.get())
            if not start_dt:
                return self.show_toast("Укажите время когда уснул в формате ДД.ММ.ГГГГ ЧЧ:ММ.")
            end_dt = parse_ru_datetime(end_e.get())
            if not end_dt:
                return self.show_toast("Укажите время когда встал в формате ДД.ММ.ГГГГ ЧЧ:ММ.")
            if end_dt <= start_dt:
                return self.show_toast("Время пробуждения должно быть позже времени засыпания.")

            dur_min = int((end_dt - start_dt).total_seconds() // 60)
            self.current_user["sleep_logs"].append({
                "sleep_dt": format_ru_datetime(start_dt),
                "wake_dt": format_ru_datetime(end_dt),
                "duration_min": dur_min,
                "note": note_e.get().strip(),
            })
            self.persist_current_user()
            self.show_toast(f"Запись о сне ({format_duration_minutes(dur_min)}) сохранена.")
            self.render_current_page()

        self.make_primary_btn(form_card, "Сохранить сон", _add_sleep)
        self.make_secondary_btn(form_card, "На главную", lambda: self.switch_page("home"))

        list_card = self.make_card()
        entries = self.current_user.get("sleep_logs", [])
        avg_text = "--"
        if entries:
            avg_min = round(sum(int(e.get("duration_min", 0) or 0) for e in entries) / len(entries))
            avg_text = f"Ср. {format_duration_minutes(avg_min)}"

        hdr = ctk.CTkFrame(list_card, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(hdr, text="Записи сна", text_color=self.c("text"), font=("Segoe UI", 14, "bold")).pack(side="left")
        ctk.CTkLabel(
            hdr,
            text=avg_text,
            fg_color=self.c("accent_soft"),
            text_color=self.c("accent"),
            corner_radius=10,
            font=("Segoe UI", 12, "bold"),
            padx=10,
            pady=2,
        ).pack(side="right")

        if not entries:
            ctk.CTkLabel(
                list_card,
                text="Записей о сне пока нет. Укажите время когда уснул и когда встал выше.",
                text_color=self.c("text_muted"),
                font=("Segoe UI", 12),
                anchor="w",
                wraplength=360,
                justify="left",
            ).pack(fill="x")
            return

        for idx in range(len(entries) - 1, -1, -1):
            entry = entries[idx]
            if self.editing_state["section"] == "sleep" and self.editing_state["index"] == idx:
                ed = self._build_edit_card_shell(list_card, "Редактирование записи сна")
                ed_s = self.make_field(ed, "Когда уснул (ДД.ММ.ГГГГ ЧЧ:ММ) *", value=entry.get("sleep_dt", ""))
                ed_w = self.make_field(ed, "Когда встал (ДД.ММ.ГГГГ ЧЧ:ММ) *", value=entry.get("wake_dt", ""))
                ed_n = self.make_field(ed, "Комментарий", value=entry.get("note", ""))

                def _save_sleep_edit(i=idx, s=ed_s, w=ed_w, n=ed_n):
                    s_dt = parse_ru_datetime(s.get())
                    if not s_dt:
                        return self.show_toast("Укажите время когда уснул в формате ДД.ММ.ГГГГ ЧЧ:ММ.")
                    w_dt = parse_ru_datetime(w.get())
                    if not w_dt:
                        return self.show_toast("Укажите время когда встал в формате ДД.ММ.ГГГГ ЧЧ:ММ.")
                    if w_dt <= s_dt:
                        return self.show_toast("Время пробуждения должно быть позже времени засыпания.")
                    self.current_user["sleep_logs"][i]["sleep_dt"] = format_ru_datetime(s_dt)
                    self.current_user["sleep_logs"][i]["wake_dt"] = format_ru_datetime(w_dt)
                    self.current_user["sleep_logs"][i]["duration_min"] = int((w_dt - s_dt).total_seconds() // 60)
                    self.current_user["sleep_logs"][i]["note"] = n.get().strip()
                    self.editing_state = {"section": None, "index": None}
                    self.persist_current_user()
                    self.render_current_page()
                    self.show_toast("Запись о сне обновлена.")

                self._add_edit_buttons(ed, _save_sleep_edit)
            else:
                self._build_entry_card_shell(
                    list_card,
                    meta_text=f"{entry.get('sleep_dt', '')} → {entry.get('wake_dt', '')}",
                    main_text=format_duration_minutes(entry.get("duration_min", 0)),
                    note_text=entry.get("note", ""),
                    on_edit=lambda i=idx: self.start_edit("sleep", i),
                )

    # ==================== ЛИЧНЫЙ ПРОФИЛЬ ====================
    def render_user_profile_page(self):
        self.add_header("ЛИЧНЫЙ ПРОФИЛЬ", "Данные профиля")
        u = ensure_user_defaults(self.current_user)
        card = self.make_card()

        self.make_field(card, "Имя (не изменяется)", value=u.get("name", ""), readonly=True)
        self.make_field(card, "Фамилия (не изменяется)", value=u.get("surname", ""), readonly=True)
        phone_e = self.make_field(card, "Телефон *", value=u.get("phone", ""))
        country_e = self.make_field(card, "Страна *", value=u.get("country", ""))
        city_e = self.make_field(card, "Город проживания *", value=u.get("city", ""))
        addr_e = self.make_field(card, "Прописка *", value=u.get("registration", ""))
        allergy_e = self.make_field(card, "Аллергия", "Нет / укажите аллергены", value=u.get("allergy", "Нет"))

        rems = u.get("reminders", [])
        notif_btn = ctk.CTkButton(
            card,
            text=f"🔔 Умные уведомления          {len(rems)} нап. ›",
            height=40,
            corner_radius=12,
            fg_color=self.c("input_bg"),
            hover_color=self.c("accent_soft"),
            text_color=self.c("text"),
            border_width=1,
            border_color=self.c("border"),
            font=("Segoe UI", 13, "bold"),
            command=lambda: self.switch_page("reminders"),
        )
        notif_btn.pack(fill="x", pady=(4, 12))

        def _save_profile():
            phone = phone_e.get().strip()
            phone_digits = re.sub(r"\D", "", phone)
            if not phone or len(phone_digits) < 7 or not re.match(r"^[0-9+\-() ]+$", phone):
                return self.show_toast("Поле «Телефон» заполнено неверно.")
            country = self.validate_text(country_e.get(), "Страна", "- ")
            if not country:
                return
            city = self.validate_text(city_e.get(), "Город проживания", "- ")
            if not city:
                return
            address = self.validate_text(addr_e.get(), "Прописка", "- ,.0123456789/№")
            if not address:
                return

            allergy = allergy_e.get().strip() or "Нет"
            for ch in allergy:
                if not ch.isalpha() and ch not in "- ,.0123456789()":
                    return self.show_toast("Поле «Аллергия» заполнено неверно.")

            u["phone"] = phone
            u["country"] = country
            u["city"] = city
            u["registration"] = address
            u["allergy"] = allergy
            self.persist_current_user()
            self._rebuild_topbar()
            self.show_toast("Личные данные профиля обновлены.")
            self.render_current_page()

        self.make_primary_btn(card, "Сохранить профиль", _save_profile)
        self.make_secondary_btn(card, "Выписка (.txt)", self.export_profile_txt)
        self.make_secondary_btn(card, "Резервная копия (.json)", self.export_json_backup)
        self.make_secondary_btn(card, "Восстановить из .json", self.import_json_backup)
        self.make_secondary_btn(card, "На главную", lambda: self.switch_page("home"))
        self.make_danger_btn(card, "Выйти из аккаунта", self.logout_user)

        info_card = self.make_card()
        ctk.CTkLabel(info_card, text="Карточка пользователя", text_color=self.c("text"), font=("Segoe UI", 14, "bold"), anchor="w").pack(fill="x", pady=(0, 6))

        rem_lines = "\n".join(
            f"  • [{r.get('time', '')}] {r.get('title', '')} ({r.get('repeat', 'Ежедневно')})"
            + (f" [{r['note']}]" if r.get("note") else "")
            for r in rems
        ) if rems else "  Нет напоминаний"

        card_box = ctk.CTkFrame(
            info_card,
            fg_color=self.c("input_bg"),
            border_width=1,
            border_color=self.c("border"),
            corner_radius=12,
        )
        card_box.pack(fill="x")
        ctk.CTkLabel(
            card_box,
            text=(
                f"ФИО: {u.get('fio', '')}\n"
                f"СНИЛС: {u.get('snils', '')}\n"
                f"Телефон: {u.get('phone', '')}\n"
                f"Страна: {u.get('country', '')}\n"
                f"Город: {u.get('city', '')}\n"
                f"Прописка: {u.get('registration', '')}\n"
                f"Аллергия: {u.get('allergy', 'Нет')}\n"
                f"Уведомления:\n{rem_lines}"
            ),
            text_color=self.c("text"),
            font=("Segoe UI", 12),
            anchor="w",
            justify="left",
        ).pack(fill="x", padx=12, pady=10)

    def logout_user(self):
        self.current_user = None
        self.switch_page("login")

    # ==================== УМНЫЕ УВЕДОМЛЕНИЯ ====================
    def render_reminders_page(self):
        self.add_header("УМНЫЕ УВЕДОМЛЕНИЯ", "Напоминания пациента")
        form_card = self.make_card()

        repeat_options = ["Ежедневно", "По будням", "По выходным", "Один раз"]
        title_e = self.make_field(form_card, "Напоминание *", "Например: Принять таблетку")
        time_e = self.make_field(form_card, "Время *", "Например: 08:30 или 20:00")
        rep_menu = self.make_option_menu(form_card, "Когда повторять напоминание *", repeat_options)
        note_e = self.make_field(form_card, "Комментарий", "Необязательно: дозировка")

        def _add_rem():
            title = title_e.get().strip()
            time_raw = time_e.get().strip().replace(".", ":")
            if not title:
                return self.show_toast("Введите текст напоминания.")
            tm = re.match(r"^(\d{1,2}):(\d{2})$", time_raw)
            if not tm:
                return self.show_toast("Введите время в формате ЧЧ:ММ (например: 08:30 или 20:00).")
            hh, mm = int(tm.group(1)), int(tm.group(2))
            if hh > 23 or mm > 59:
                return self.show_toast("Некорректное время.")

            self.current_user["reminders"].append({
                "time": f"{hh:02d}:{mm:02d}",
                "title": title,
                "repeat": rep_menu.get(),
                "note": note_e.get().strip(),
            })
            self.current_user["reminders"].sort(key=lambda r: r.get("time", ""))
            self.persist_current_user()
            self.show_toast("Напоминание добавлено.")
            self.render_current_page()

        def _clear_rems():
            if not self.current_user.get("reminders"):
                return
            if not messagebox.askyesno("Подтверждение", "Удалить все напоминания?"):
                return
            self.current_user["reminders"] = []
            self.editing_state = {"section": None, "index": None}
            self.persist_current_user()
            self.render_current_page()
            self.show_toast("Напоминания очищены.")

        self.make_primary_btn(form_card, "Добавить напоминание", _add_rem)
        self.make_danger_btn(form_card, "Очистить список", _clear_rems)
        self.make_secondary_btn(form_card, "В профиль", lambda: self.switch_page("user_profile"))

        list_card = self.make_card()
        ctk.CTkLabel(
            list_card,
            text="Сохраненные напоминания",
            text_color=self.c("text"),
            font=("Segoe UI", 14, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        rems = self.current_user.get("reminders", [])
        if not rems:
            ctk.CTkLabel(
                list_card,
                text="Напоминаний пока нет. Заполните форму выше и нажмите «Добавить напоминание».",
                text_color=self.c("text_muted"),
                font=("Segoe UI", 12),
                anchor="w",
                wraplength=360,
                justify="left",
            ).pack(fill="x")
            return

        for idx, r in enumerate(rems):
            if self.editing_state["section"] == "reminders" and self.editing_state["index"] == idx:
                ed = self._build_edit_card_shell(list_card, "Редактирование напоминания")
                ed_title = self.make_field(ed, "Напоминание *", value=r.get("title", ""))
                ed_time = self.make_field(ed, "Время (ЧЧ:ММ) *", value=r.get("time", ""))
                ed_rep = self.make_option_menu(ed, "Когда повторять напоминание *", repeat_options, r.get("repeat", "Ежедневно"))
                ed_note = self.make_field(ed, "Комментарий", value=r.get("note", ""))

                def _save_rem_edit(i=idx, t=ed_title, tm_e=ed_time, rp=ed_rep, nt=ed_note):
                    title_v = t.get().strip()
                    time_v = tm_e.get().strip().replace(".", ":")
                    if not title_v:
                        return self.show_toast("Введите текст напоминания.")
                    tm = re.match(r"^(\d{1,2}):(\d{2})$", time_v)
                    if not tm:
                        return self.show_toast("Введите время в формате ЧЧ:ММ (например: 08:30 или 20:00).")
                    hh, mm = int(tm.group(1)), int(tm.group(2))
                    if hh > 23 or mm > 59:
                        return self.show_toast("Некорректное время.")
                    self.current_user["reminders"][i]["title"] = title_v
                    self.current_user["reminders"][i]["time"] = f"{hh:02d}:{mm:02d}"
                    self.current_user["reminders"][i]["repeat"] = rp.get()
                    self.current_user["reminders"][i]["note"] = nt.get().strip()
                    self.current_user["reminders"].sort(key=lambda item: item.get("time", ""))
                    self.editing_state = {"section": None, "index": None}
                    self.persist_current_user()
                    self.render_current_page()
                    self.show_toast("Напоминание обновлено.")

                self._add_edit_buttons(ed, _save_rem_edit)
            else:
                def _del_rem(i=idx):
                    del self.current_user["reminders"][i]
                    self.editing_state = {"section": None, "index": None}
                    self.persist_current_user()
                    self.render_current_page()
                    self.show_toast("Напоминание удалено.")

                self._build_entry_card_shell(
                    list_card,
                    meta_text=f"{r.get('time', '')} • {r.get('repeat', 'Ежедневно')}",
                    main_text=r.get("title", ""),
                    note_text=r.get("note", ""),
                    on_edit=lambda i=idx: self.start_edit("reminders", i),
                    on_delete=_del_rem,
                )

    # ==================== ЭКСПОРТ И РЕЗЕРВНЫЕ КОПИИ ====================
    def build_profile_txt(self, u: dict) -> str:
        ensure_user_defaults(u)
        exams_block = "\n".join(
            f"  - [{it.get('date', '')}] {it.get('title', '')}: {it.get('result', '')}"
            + (f" [{it['note']}]" if it.get("note") else "")
            for it in u["exams"]
        ) or "  Нет записей об обследованиях."

        food_block = "\n".join(
            f"  - [{e.get('time', '')}] {e.get('meal_type', '')} — {e.get('dish', '')} ({e.get('calories', 0)} ккал)"
            + (f" [{e['note']}]" if e.get("note") else "")
            for e in u["food_diary"]
        ) or "  Записей в дневнике питания пока нет."

        glucose_block = "\n".join(
            f"  - [{g.get('datetime', '')}] {float(g.get('value', 0)):.2f} ммоль/л"
            + (f" ({g['context']})" if g.get("context") else "")
            + (f" [{g['note']}]" if g.get("note") else "")
            for g in u["glucose_logs"]
        ) or "  Записей об уровне глюкозы пока нет."

        steps_block = "\n".join(
            f"  - [{s.get('datetime', '')}] {int(s.get('steps', 0))} шагов"
            + (f" [{s['note']}]" if s.get("note") else "")
            for s in u["steps_logs"]
        ) or "  Записей о шагах пока нет."

        sleep_block = "\n".join(
            f"  - Уснул: {sl.get('sleep_dt', '')} -> Встал: {sl.get('wake_dt', '')} ({format_duration_minutes(sl.get('duration_min', 0))})"
            + (f" [{sl['note']}]" if sl.get("note") else "")
            for sl in u["sleep_logs"]
        ) or "  Записей о сне пока нет."

        rem_block = "\n".join(
            f"  - [{r.get('time', '')}] {r.get('title', '')} (Повтор: {r.get('repeat', 'Ежедневно')})"
            + (f" [{r['note']}]" if r.get("note") else "")
            for r in u["reminders"]
        ) or "  Напоминаний пока нет."

        return (
            f"ЭЛЕКТРОННАЯ МЕДКАРТА ({APP_NAME})\n"
            "========================================\n"
            f"ФИО:         {u.get('fio', '')}\n"
            f"Имя:         {u.get('name', '')}\n"
            f"Фамилия:     {u.get('surname', '')}\n"
            f"СНИЛС:       {u.get('snils', '')}\n"
            f"Телефон:     {u.get('phone', '')}\n"
            f"Страна:      {u.get('country', '')}\n"
            f"Город:       {u.get('city', '')}\n"
            f"Прописка:    {u.get('registration', '')}\n"
            f"Аллергия:    {u.get('allergy', 'Нет')}\n"
            f"Заболевания: {u.get('diseases', '')}\n"
            "----------------------------------------\n"
            f"РЕЗУЛЬТАТЫ ОБСЛЕДОВАНИЙ:\n{exams_block}\n"
            "----------------------------------------\n"
            f"ДНЕВНИК ПИТАНИЯ:\n{food_block}\n"
            "----------------------------------------\n"
            f"ТРЕКЕР ГЛЮКОЗЫ:\n{glucose_block}\n"
            "----------------------------------------\n"
            f"СЧЁТЧИК ШАГОВ:\n{steps_block}\n"
            "----------------------------------------\n"
            f"ВРЕМЯ СНА:\n{sleep_block}\n"
            "----------------------------------------\n"
            f"УМНЫЕ УВЕДОМЛЕНИЯ:\n{rem_block}\n"
            "========================================\n"
        )

    def export_profile_txt(self):
        if not self.current_user:
            return
        safe_name = re.sub(
            r'[\\/:*?"<>|]',
            "",
            f"{self.current_user.get('surname', '')}_{self.current_user.get('name', '')}_{self.current_user.get('snils_digits', '')}",
        ).strip() or "spphc_profile"
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=f"{safe_name}.txt",
            filetypes=[("Текстовый файл", "*.txt")],
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.build_profile_txt(self.current_user))
        self.show_toast("Выписка (.txt) сохранена.")

    def export_json_backup(self):
        if not self.current_user:
            return
        default_name = f"spphc_{self.current_user.get('snils_digits', '')}_{format_today_date()}.json"
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            initialfile=default_name,
            filetypes=[("JSON файл", "*.json")],
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.current_user, f, ensure_ascii=False, indent=2)
        self.show_toast("Резервная копия (.json) сохранена.")

    def import_json_backup(self):
        if not self.current_user:
            return
        path = filedialog.askopenfilename(filetypes=[("JSON файл", "*.json")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("Invalid JSON")
            merged = ensure_user_defaults({
                **self.current_user,
                **data,
                "snils": self.current_user["snils"],
                "snils_digits": self.current_user["snils_digits"],
                "password_hash": self.current_user["password_hash"],
            })
            self.current_user = merged
            self.persist_current_user()
            self.render_current_page()
            self.show_toast("Данные профиля восстановлены из .json.")
        except Exception:
            self.show_toast("Ошибка чтения .json файла.")


if __name__ == "__main__":
    app = SPPHCApp()
    app.mainloop()