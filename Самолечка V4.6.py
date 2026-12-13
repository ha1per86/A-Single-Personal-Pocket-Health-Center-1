import hashlib
import json
import os
import re
from datetime import datetime, timedelta
from tkinter import Canvas, filedialog, messagebox
import customtkinter as ctk

DB_FILE = "users_db.json"
PROFILES_DIR = "profiles"

COLORS = {
    "bg": "#FFFFFF",
    "surface": "#F8FAFC",
    "card": "#F6F7F9",
    "card_hover": "#EEF1F5",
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
}

FONT = "Segoe UI"


def normalize_snils(snils: str) -> str:
    """Оставляет только цифры из строки СНИЛС."""
    return re.sub(r"\D", "", snils.strip())


def format_snils(digits: str) -> str:
    """Форматирует до 11 цифр СНИЛС в вид XXX-XXX-XXX YY."""
    d = digits[:11]
    if len(d) <= 3:
        return d
    if len(d) <= 6:
        return f"{d[:3]}-{d[3:]}"
    if len(d) <= 9:
        return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    return f"{d[:3]}-{d[3:6]}-{d[6:9]} {d[9:]}"


def hash_password(password: str) -> str:
    """Возвращает SHA-256 хеш пароля."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def build_fio(name: str, surname: str) -> str:
    """Собирает единое ФИО из имени и фамилии."""
    return f"{name.strip()} {surname.strip()}".strip()


def ensure_user_defaults(user: dict) -> dict:
    """Гарантирует наличие всех ключей профиля пользователя."""
    user.setdefault("exams", [])
    user.setdefault("food_diary", [])
    user.setdefault("glucose_logs", [])
    user.setdefault("reminders", [])
    user.setdefault("steps_logs", [])
    user.setdefault("sleep_logs", [])
    user.setdefault("allergy", "Нет")
    return user


def load_db() -> dict:
    """Загружает базу пользователей из JSON-файла."""
    if not os.path.exists(DB_FILE):
        return {}
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def save_db(db: dict) -> None:
    """Сохраняет базу пользователей в JSON-файл."""
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=4)


def persist_user(user: dict) -> str:
    """Сохраняет обновлённый профиль пользователя в БД и его личный файл."""
    ensure_user_defaults(user)
    db = load_db()
    db[user["snils_digits"]] = user
    save_db(db)
    return write_personal_file(user)


def format_duration_minutes(total_minutes: int) -> str:
    """Форматирует длительность в минутах в вид Чч Мм."""
    hours = total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours} ч {minutes:02d} мин"


def format_profile_text(user: dict, title: str = "ЭЛЕКТРОННАЯ МЕДКАРТА") -> str:
    """Формирует текст для сохранения в личный .txt файл."""
    ensure_user_defaults(user)
    exams = user.get("exams", [])
    food_entries = user.get("food_diary", [])
    glucose_entries = user.get("glucose_logs", [])
    reminders = user.get("reminders", [])
    steps_entries = user.get("steps_logs", [])
    sleep_entries = user.get("sleep_logs", [])

    if exams:
        exams_block = "\n".join(
            f"  - [{item.get('date', '')}] {item.get('title', '')}: {item.get('result', '')}"
            + (f" [{item.get('note')}]" if item.get("note") else "")
            for item in exams
        )
    else:
        exams_block = "  Нет записей об обследованиях."

    if food_entries:
        food_block = "\n".join(
            f"  - [{entry.get('time', '')}] {entry.get('meal_type', '')} — "
            f"{entry.get('dish', '')} ({entry.get('calories', 0)} ккал)"
            + (f" [{entry.get('note')}]" if entry.get("note") else "")
            for entry in food_entries
        )
    else:
        food_block = "  Записей в дневнике питания пока нет."

    if glucose_entries:
        glucose_block = "\n".join(
            f"  - [{g.get('datetime', '')}] {float(g.get('value', 0.0)):.2f} ммоль/л"
            + (f" ({g.get('context')})" if g.get("context") else "")
            + (f" [{g.get('note')}]" if g.get("note") else "")
            for g in glucose_entries
        )
    else:
        glucose_block = "  Записей об уровне глюкозы пока нет."

    if steps_entries:
        steps_block = "\n".join(
            f"  - [{s.get('datetime', '')}] {int(s.get('steps', 0))} шагов"
            + (f" [{s.get('note')}]" if s.get("note") else "")
            for s in steps_entries
        )
    else:
        steps_block = "  Записей о шагах пока нет."

    if sleep_entries:
        sleep_block = "\n".join(
            f"  - Уснул: {sl.get('sleep_dt', '')} -> Встал: {sl.get('wake_dt', '')} "
            f"({format_duration_minutes(int(sl.get('duration_min', 0)))})"
            + (f" [{sl.get('note')}]" if sl.get("note") else "")
            for sl in sleep_entries
        )
    else:
        sleep_block = "  Записей о сне пока нет."

    if reminders:
        reminders_block = "\n".join(
            f"  - [{r.get('time', '')}] {r.get('title', '')} "
            f"(Повтор: {r.get('repeat', 'Ежедневно')})"
            + (f" [{r.get('note')}]" if r.get("note") else "")
            for r in reminders
        )
    else:
        reminders_block = "  Напоминаний пока нет."

    return (
        f"{title}\n"
        "========================================\n"
        f"ФИО:         {user['fio']}\n"
        f"Имя:         {user['name']}\n"
        f"Фамилия:     {user['surname']}\n"
        f"СНИЛС:       {user['snils']}\n"
        f"Телефон:     {user['phone']}\n"
        f"Страна:      {user['country']}\n"
        f"Город:       {user['city']}\n"
        f"Прописка:    {user['registration']}\n"
        f"Аллергия:    {user.get('allergy', 'Нет')}\n"
        f"Заболевания: {user['diseases']}\n"
        "----------------------------------------\n"
        "РЕЗУЛЬТАТЫ ОБСЛЕДОВАНИЙ:\n"
        f"{exams_block}\n"
        "----------------------------------------\n"
        "ДНЕВНИК ПИТАНИЯ:\n"
        f"{food_block}\n"
        "----------------------------------------\n"
        "ТРЕКЕР ГЛЮКОЗЫ:\n"
        f"{glucose_block}\n"
        "----------------------------------------\n"
        "СЧЁТЧИК ШАГОВ:\n"
        f"{steps_block}\n"
        "----------------------------------------\n"
        "ВРЕМЯ СНА:\n"
        f"{sleep_block}\n"
        "----------------------------------------\n"
        "УМНЫЕ УВЕДОМЛЕНИЯ:\n"
        f"{reminders_block}\n"
        "========================================\n"
    )


def write_personal_file(user: dict, target_path: str | None = None) -> str:
    """Создаёт или обновляет личный файл пользователя."""
    if target_path is None:
        os.makedirs(PROFILES_DIR, exist_ok=True)
        target_path = os.path.join(PROFILES_DIR, f"profile_{user['snils_digits']}.txt")

    with open(target_path, "w", encoding="utf-8") as f:
        f.write(format_profile_text(user))
    return target_path


class LightField(ctk.CTkFrame):
    """Светлое минималистичное поле ввода с подсветкой при фокусе."""

    def __init__(
        self,
        parent,
        label_text: str,
        placeholder: str = "",
        is_password: bool = False,
        on_release=None,
        readonly: bool = False,
    ):
        super().__init__(parent, fg_color="transparent")
        self.is_password = is_password
        self.readonly = readonly

        self.label = ctk.CTkLabel(
            self,
            text=label_text,
            font=(FONT, 11, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.label.pack(fill="x", pady=(0, 4))

        self.entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
            height=38,
            corner_radius=12,
            fg_color=COLORS["input_disabled"] if readonly else COLORS["input_bg"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_muted"] if readonly else COLORS["text"],
            placeholder_text_color="#9CA3AF",
            font=(FONT, 13),
            show="•" if is_password else "",
            state="readonly" if readonly else "normal",
        )
        self.entry.pack(fill="x")

        if not readonly:
            self.entry.bind("<FocusIn>", self._on_focus_in)
            self.entry.bind("<FocusOut>", self._on_focus_out)
            if on_release:
                self.entry.bind("<KeyRelease>", on_release)

    def _on_focus_in(self, _event=None) -> None:
        self.entry.configure(border_color=COLORS["border_focus"], border_width=2)
        self.label.configure(text_color=COLORS["accent"])

    def _on_focus_out(self, _event=None) -> None:
        self.entry.configure(border_color=COLORS["border"], border_width=1)
        self.label.configure(text_color=COLORS["text_muted"])

    def get(self) -> str:
        return self.entry.get()

    def set(self, value: str) -> None:
        if self.readonly:
            self.entry.configure(state="normal")
            self.entry.delete(0, "end")
            self.entry.insert(0, value)
            self.entry.configure(state="readonly")
        else:
            self.entry.delete(0, "end")
            self.entry.insert(0, value)

    def clear(self) -> None:
        if self.readonly:
            self.entry.configure(state="normal")
            self.entry.delete(0, "end")
            self.entry.configure(state="readonly")
        else:
            self.entry.delete(0, "end")

    def focus(self) -> None:
        if not self.readonly:
            self.entry.focus_set()

    def set_password_visible(self, visible: bool) -> None:
        if self.is_password:
            self.entry.configure(show="" if visible else "•")


class FeatureCard(ctk.CTkFrame):
    """Компактная карточка модуля для мобильного экрана."""

    def __init__(
        self,
        parent,
        icon_type: str,
        title: str,
        subtitle: str,
        command,
    ):
        super().__init__(
            parent,
            corner_radius=18,
            fg_color=COLORS["card"],
            border_width=1,
            border_color=COLORS["card"],
            cursor="hand2",
        )
        self.command = command

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=14)

        row = ctk.CTkFrame(inner, fg_color="transparent")
        row.pack(fill="x")

        self.icon_canvas = Canvas(
            row,
            width=42,
            height=42,
            bg=COLORS["card"],
            highlightthickness=0,
        )
        self.icon_canvas.pack(side="left", padx=(0, 12))
        self._draw_icon(icon_type)

        text_col = ctk.CTkFrame(row, fg_color="transparent")
        text_col.pack(side="left", fill="both", expand=True)

        self.lbl_title = ctk.CTkLabel(
            text_col,
            text=title,
            font=(FONT, 15, "bold"),
            text_color=COLORS["text"],
            anchor="w",
            justify="left",
        )
        self.lbl_title.pack(fill="x")

        self.lbl_sub = ctk.CTkLabel(
            text_col,
            text=subtitle,
            font=(FONT, 12),
            text_color=COLORS["text_muted"],
            anchor="w",
            justify="left",
            wraplength=250,
        )
        self.lbl_sub.pack(fill="x", pady=(2, 0))

        for widget in (
            self,
            inner,
            row,
            text_col,
            self.icon_canvas,
            self.lbl_title,
            self.lbl_sub,
        ):
            widget.bind("<Enter>", self._on_enter)
            widget.bind("<Leave>", self._on_leave)
            widget.bind("<Button-1>", lambda _e: self.command())

    def _draw_icon(self, icon_type: str) -> None:
        c = self.icon_canvas
        if icon_type == "food":
            color = "#3B389C"
            c.create_line(14, 8, 14, 20, fill=color, width=2.2, capstyle="round")
            c.create_line(18, 8, 18, 20, fill=color, width=2.2, capstyle="round")
            c.create_line(22, 8, 22, 20, fill=color, width=2.2, capstyle="round")
            c.create_arc(
                14, 14, 22, 23, start=180, extent=180, style="arc", outline=color, width=2.2
            )
            c.create_line(18, 23, 18, 36, fill=color, width=2.4, capstyle="round")
            c.create_polygon(28, 8, 32, 12, 32, 24, 28, 24, fill=color, outline=color)
            c.create_line(30, 24, 30, 36, fill=color, width=2.4, capstyle="round")

        elif icon_type == "glucose":
            color = "#E85D1A"
            c.create_polygon(
                21, 7, 12, 21, 13, 30, 21, 36, 29, 30, 30, 21,
                smooth=True, fill=color, outline=color
            )
            c.create_oval(14, 20, 28, 35, fill=color, outline=color)
            c.create_arc(
                17, 23, 25, 32, start=200, extent=95, style="arc", outline="#FFFFFF", width=2.0
            )

        elif icon_type == "medcard":
            color = "#118A5C"
            c.create_polygon(
                13, 8, 25, 8, 31, 14, 31, 35, 13, 35,
                fill=color, outline=color
            )
            c.create_polygon(25, 8, 31, 14, 25, 14, fill="#A7F3D0", outline="#A7F3D0")
            c.create_line(22, 19, 22, 29, fill="#FFFFFF", width=2.8)
            c.create_line(17, 24, 27, 24, fill="#FFFFFF", width=2.8)

        elif icon_type == "steps":
            color = "#0F9D76"
            c.create_oval(13, 8, 20, 19, fill=color, outline=color)
            c.create_oval(13, 21, 20, 32, fill=color, outline=color)
            c.create_oval(23, 12, 30, 23, fill=color, outline=color)
            c.create_oval(23, 25, 30, 36, fill=color, outline=color)

        elif icon_type == "sleep":
            color = "#4F46E5"
            c.create_arc(
                10, 8, 32, 33, start=55, extent=255, style="arc", outline=color, width=3.0
            )
            c.create_line(26, 10, 31, 10, fill=color, width=2.0, capstyle="round")
            c.create_line(31, 10, 26, 15, fill=color, width=2.0, capstyle="round")
            c.create_line(26, 15, 31, 15, fill=color, width=2.0, capstyle="round")

    def _on_enter(self, _event=None) -> None:
        self.configure(fg_color=COLORS["card_hover"], border_color="#D1D5DB")
        self.icon_canvas.configure(bg=COLORS["card_hover"])

    def _on_leave(self, _event=None) -> None:
        self.configure(fg_color=COLORS["card"], border_color=COLORS["card"])
        self.icon_canvas.configure(bg=COLORS["card"])


class LechilkaGPTApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("light")

        self.title("ЛечилкаGPT — Мобильный центр здоровья")
        self.geometry("412x860")
        self.minsize(380, 660)
        self.configure(fg_color=COLORS["bg"])

        self.current_user: dict | None = None
        self.active_tab = "login"
        self._anim_job = None

        self._build_topbar()
        self._build_stage()
        self.switch_tab("login", animate=False)

    def _build_topbar(self) -> None:
        topbar = ctk.CTkFrame(
            self,
            height=60,
            corner_radius=0,
            fg_color=COLORS["bg"],
        )
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        ctk.CTkFrame(
            self, height=1, corner_radius=0, fg_color=COLORS["border"]
        ).pack(fill="x", side="top")

        self.btn_back = ctk.CTkButton(
            topbar,
            text="←",
            width=34,
            height=34,
            corner_radius=17,
            fg_color=COLORS["card"],
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 15, "bold"),
            command=lambda: self.switch_tab("home"),
        )

        self.brand = ctk.CTkFrame(topbar, fg_color="transparent", cursor="hand2")
        self.brand.pack(side="left", padx=(14, 6))
        self.brand.bind("<Button-1>", lambda _e: self._on_brand_click())

        badge_icon = ctk.CTkLabel(
            self.brand,
            text="+",
            width=26,
            height=26,
            corner_radius=8,
            fg_color=COLORS["accent"],
            text_color="#FFFFFF",
            font=(FONT, 16, "bold"),
        )
        badge_icon.pack(side="left", padx=(0, 7))
        badge_icon.bind("<Button-1>", lambda _e: self._on_brand_click())

        lbl_brand = ctk.CTkLabel(
            self.brand,
            text="ЛечилкаGPT",
            font=(FONT, 15, "bold"),
            text_color=COLORS["text"],
        )
        lbl_brand.pack(side="left")
        lbl_brand.bind("<Button-1>", lambda _e: self._on_brand_click())

        self.nav_bar = ctk.CTkFrame(topbar, fg_color="transparent")
        self.nav_buttons: dict[str, ctk.CTkButton] = {}

        self.status_badge = ctk.CTkLabel(
            topbar,
            text="Гость",
            font=(FONT, 11, "bold"),
            text_color=COLORS["text_muted"],
            fg_color=COLORS["card"],
            corner_radius=14,
        )
        self.status_badge.pack(side="right", padx=(6, 14), ipady=4, ipadx=9)
        self.status_badge.bind("<Button-1>", self._on_status_badge_click)
        self.status_badge.bind("<Enter>", self._on_status_badge_enter)
        self.status_badge.bind("<Leave>", self._on_status_badge_leave)

        self._refresh_topbar_state()

    def _on_status_badge_click(self, _event=None) -> None:
        if self.current_user:
            self.switch_tab("user_profile")

    def _on_status_badge_enter(self, _event=None) -> None:
        if self.current_user:
            self.status_badge.configure(fg_color=COLORS["accent_soft_hover"])

    def _on_status_badge_leave(self, _event=None) -> None:
        if self.current_user:
            self.status_badge.configure(fg_color=COLORS["accent_soft"])

    def _on_brand_click(self) -> None:
        if self.current_user:
            self.switch_tab("home")
        else:
            self.switch_tab("login")

    def _refresh_topbar_state(self) -> None:
        self.btn_back.pack_forget()
        self.brand.pack_forget()

        if self.current_user:
            if self.active_tab != "home":
                self.btn_back.pack(side="left", padx=(12, 0))
                self.brand.pack(side="left", padx=(8, 6))
            else:
                self.brand.pack(side="left", padx=(14, 6))

            short_name = self.current_user.get("name") or self.current_user.get("fio", "")
            self.status_badge.configure(
                text=f"● {short_name} • Профиль",
                fg_color=COLORS["accent_soft"],
                text_color=COLORS["accent"],
                cursor="hand2",
            )
        else:
            self.brand.pack(side="left", padx=(14, 6))
            self.status_badge.configure(
                text="Гость",
                fg_color=COLORS["card"],
                text_color=COLORS["text_muted"],
                cursor="",
            )

    def _build_stage(self) -> None:
        self.stage = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=0)
        self.stage.pack(fill="both", expand=True)

        self.pages: dict[str, ctk.CTkScrollableFrame] = {}
        self._build_login_page()
        self._build_register_page()
        self._build_home_page()
        self._build_food_diary_page()
        self._build_glucose_page()
        self._build_profile_page()
        self._build_steps_page()
        self._build_sleep_page()
        self._build_user_profile_page()
        self._build_reminders_page()

    def _make_mobile_page(self, key: str) -> ctk.CTkScrollableFrame:
        page = ctk.CTkScrollableFrame(
            self.stage,
            fg_color=COLORS["bg"],
            corner_radius=0,
            scrollbar_button_color="#CBD5E1",
            scrollbar_button_hover_color="#94A3B8",
        )
        self.pages[key] = page
        return page

    def _build_login_page(self) -> None:
        page = self._make_mobile_page("login")

        ctk.CTkLabel(
            page,
            text="ЛЕЧИЛКАGPT • ВХОД",
            font=(FONT, 11, "bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(16, 2))

        ctk.CTkLabel(
            page,
            text="Вход в аккаунт",
            font=(FONT, 24, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 12))

        card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        card.pack(fill="x", padx=18, pady=(0, 16))

        box = ctk.CTkFrame(card, fg_color="transparent")
        box.pack(fill="x", padx=16, pady=18)

        self.login_fio = LightField(box, "ФИО *", "Иван Иванов")
        self.login_fio.pack(fill="x", pady=6)

        self.login_snils = LightField(
            box, "СНИЛС *", "123-456-789 01", on_release=self._format_login_snils
        )
        self.login_snils.pack(fill="x", pady=6)

        self.login_pass = LightField(
            box, "Пароль *", "Введите пароль", is_password=True
        )
        self.login_pass.pack(fill="x", pady=6)

        self.show_login_pass = ctk.CTkCheckBox(
            box,
            text="Показать пароль",
            font=(FONT, 12),
            text_color=COLORS["text_muted"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            border_color="#CBD5E1",
            corner_radius=6,
            command=self._toggle_login_password,
        )
        self.show_login_pass.pack(anchor="w", pady=(8, 0))

        ctk.CTkButton(
            box,
            text="Войти",
            height=40,
            corner_radius=20,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT, 14, "bold"),
            command=self.handle_login,
        ).pack(fill="x", pady=(16, 10))

        ctk.CTkFrame(
            box, height=1, corner_radius=0, fg_color=COLORS["border"]
        ).pack(fill="x", pady=(2, 10))

        ctk.CTkButton(
            box,
            text="Регистрация нового аккаунта",
            height=38,
            corner_radius=19,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["accent"],
            font=(FONT, 12, "bold"),
            command=lambda: self.switch_tab("register"),
        ).pack(fill="x")

    def _build_register_page(self) -> None:
        page = self._make_mobile_page("register")

        ctk.CTkLabel(
            page,
            text="РЕГИСТРАЦИЯ",
            font=(FONT, 11, "bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(14, 2))

        ctk.CTkLabel(
            page,
            text="Создание аккаунта",
            font=(FONT, 22, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 10))

        card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        card.pack(fill="x", padx=18, pady=(0, 20))

        box = ctk.CTkFrame(card, fg_color="transparent")
        box.pack(fill="x", padx=16, pady=16)

        self.reg_name = LightField(box, "Имя *", "Например: Иван")
        self.reg_name.pack(fill="x", pady=5)

        self.reg_surname = LightField(box, "Фамилия *", "Например: Иванов")
        self.reg_surname.pack(fill="x", pady=5)

        self.reg_snils = LightField(
            box, "СНИЛС *", "123-456-789 01", on_release=self._format_reg_snils
        )
        self.reg_snils.pack(fill="x", pady=5)

        self.reg_phone = LightField(box, "Номер телефона *", "+7 (999) 123-45-67")
        self.reg_phone.pack(fill="x", pady=5)

        self.reg_country = LightField(box, "Страна *", "Россия")
        self.reg_country.pack(fill="x", pady=5)

        self.reg_city = LightField(box, "Город проживания *", "Самара")
        self.reg_city.pack(fill="x", pady=5)

        self.reg_address = LightField(
            box, "Прописка *", "ул. Примерная, д. 10, кв. 5"
        )
        self.reg_address.pack(fill="x", pady=5)

        self.reg_diseases = LightField(
            box, "Заболевания *", "Нет / укажите при наличии"
        )
        self.reg_diseases.pack(fill="x", pady=5)

        self.reg_pass = LightField(
            box, "Пароль (от 4 символов) *", "Введите пароль", is_password=True
        )
        self.reg_pass.pack(fill="x", pady=5)

        self.reg_pass_confirm = LightField(
            box, "Повторите пароль *", "Повторите пароль", is_password=True
        )
        self.reg_pass_confirm.pack(fill="x", pady=5)

        self.show_reg_pass = ctk.CTkCheckBox(
            box,
            text="Показать пароль",
            font=(FONT, 12),
            text_color=COLORS["text_muted"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            border_color="#CBD5E1",
            corner_radius=6,
            command=self._toggle_reg_password,
        )
        self.show_reg_pass.pack(anchor="w", pady=(8, 4))

        ctk.CTkButton(
            box,
            text="Зарегистрироваться",
            height=40,
            corner_radius=20,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT, 13, "bold"),
            command=self.handle_register,
        ).pack(fill="x", pady=(10, 8))

        ctk.CTkButton(
            box,
            text="Уже есть аккаунт — войти",
            height=38,
            corner_radius=19,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 12),
            command=lambda: self.switch_tab("login"),
        ).pack(fill="x")

    def _build_home_page(self) -> None:
        page = self._make_mobile_page("home")

        self.home_title_lbl = ctk.CTkLabel(
            page,
            text="Карманный центр здоровья",
            font=(FONT, 22, "bold"),
            text_color=COLORS["text"],
            anchor="w",
            wraplength=360,
            justify="left",
        )
        self.home_title_lbl.pack(fill="x", padx=18, pady=(16, 12))

        self.allergy_banner = ctk.CTkLabel(
            page,
            text="",
            font=(FONT, 12, "bold"),
            text_color="#991B1B",
            fg_color="#FEF2F2",
            corner_radius=12,
            anchor="w",
            wraplength=340,
            justify="left",
        )

        self.cards_grid = ctk.CTkFrame(page, fg_color="transparent")
        self.cards_grid.pack(fill="x", padx=18, pady=(0, 18))

        cards_data = [
            (
                "food",
                "Дневник питания",
                "Ежедневный контроль рациона и калорий.",
                lambda: self.switch_tab("food_diary"),
            ),
            (
                "glucose",
                "Трекер глюкозы",
                "Мониторинг уровня сахара и график.",
                lambda: self.switch_tab("glucose"),
            ),
            (
                "medcard",
                "Электронная медкарта",
                "Болезни пациента и результаты обследований.",
                lambda: self.switch_tab("profile"),
            ),
            (
                "steps",
                "Счётчик шагов",
                "Ручной ввод шагов и контроль активности.",
                lambda: self.switch_tab("steps"),
            ),
            (
                "sleep",
                "Время сна",
                "Учёт времени отхода ко сну и пробуждения.",
                lambda: self.switch_tab("sleep"),
            ),
        ]

        for icon_type, title, desc, cmd in cards_data:
            card = FeatureCard(self.cards_grid, icon_type, title, desc, cmd)
            card.pack(fill="x", pady=(0, 10))

    def _refresh_home_page(self) -> None:
        self.home_title_lbl.pack_forget()
        self.allergy_banner.pack_forget()
        self.cards_grid.pack_forget()

        allergy = (self.current_user or {}).get("allergy", "").strip()
        none_values = {"", "нет", "не указано", "не указаны", "отсутствует", "нет аллергии", "-"}

        self.home_title_lbl.pack(fill="x", padx=18, pady=(16, 12))
        if allergy and allergy.lower() not in none_values:
            self.allergy_banner.configure(text=f"  ⚠  Аллергия: {allergy}")
            self.allergy_banner.pack(fill="x", padx=18, pady=(0, 12), ipady=8, ipadx=12)
        self.cards_grid.pack(fill="x", padx=18, pady=(0, 18))

    def _build_food_diary_page(self) -> None:
        page = self._make_mobile_page("food_diary")

        ctk.CTkLabel(
            page,
            text="ДНЕВНИК ПИТАНИЯ",
            font=(FONT, 11, "bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(14, 2))

        ctk.CTkLabel(
            page,
            text="Заполнение дневника питания",
            font=(FONT, 21, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 10))

        form_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        form_card.pack(fill="x", padx=18, pady=(0, 12))

        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=16, pady=16)

        ctk.CTkLabel(
            form,
            text="Приём пищи *",
            font=(FONT, 11, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        self.meal_type_var = ctk.StringVar(value="Завтрак")
        self.meal_menu = ctk.CTkOptionMenu(
            form,
            values=["Завтрак", "Обед", "Ужин", "Перекус"],
            variable=self.meal_type_var,
            height=38,
            corner_radius=12,
            fg_color="#FFFFFF",
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            font=(FONT, 13),
        )
        self.meal_menu.pack(fill="x", pady=(0, 8))

        self.dish_field = LightField(
            form, "Блюдо / продукты *", "Например: Овсянка на воде с ягодами"
        )
        self.dish_field.pack(fill="x", pady=(0, 8))

        self.calories_field = LightField(
            form, "Калории (ккал) *", "Например: 320"
        )
        self.calories_field.pack(fill="x", pady=(0, 8))

        self.note_field = LightField(
            form, "Комментарий", "Необязательно: порция, самочувствие"
        )
        self.note_field.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            form,
            text="Сохранить запись",
            height=38,
            corner_radius=19,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT, 13, "bold"),
            command=self._save_food_entry,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            form,
            text="На главную",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 12),
            command=lambda: self.switch_tab("home"),
        ).pack(fill="x")

        list_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        list_card.pack(fill="x", padx=18, pady=(0, 20))

        list_inner = ctk.CTkFrame(list_card, fg_color="transparent")
        list_inner.pack(fill="x", padx=16, pady=16)

        ctk.CTkLabel(
            list_inner,
            text="История записей пациента",
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.food_history_box = ctk.CTkTextbox(
            list_inner,
            height=190,
            corner_radius=12,
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=(FONT, 12),
            state="disabled",
        )
        self.food_history_box.pack(fill="x")

    def _refresh_food_diary_page(self) -> None:
        if not self.current_user:
            return
        entries = self.current_user.get("food_diary", [])
        if not entries:
            text = "Записей пока нет. Заполните форму выше и нажмите «Сохранить запись»."
        else:
            total_kcal = sum(int(e.get("calories", 0)) for e in entries)
            lines = [f"Всего калорий: {total_kcal} ккал\n" + "-" * 32]
            for e in reversed(entries):
                line = (
                    f"[{e.get('time', '')}] {e.get('meal_type', '')}: "
                    f"{e.get('dish', '')} — {e.get('calories', 0)} ккал"
                )
                if e.get("note"):
                    line += f" ({e.get('note')})"
                lines.append(line)
            text = "\n".join(lines)

        self.food_history_box.configure(state="normal")
        self.food_history_box.delete("1.0", "end")
        self.food_history_box.insert("1.0", text)
        self.food_history_box.configure(state="disabled")

    def _save_food_entry(self) -> None:
        if not self.current_user:
            self.switch_tab("login")
            return

        dish = self.dish_field.get().strip()
        calories_raw = self.calories_field.get().strip()
        note = self.note_field.get().strip()
        meal_type = self.meal_type_var.get()

        if not dish:
            messagebox.showwarning("Ошибка", "Укажите блюдо или продукты.")
            self.dish_field.focus()
            return

        if not calories_raw.isdigit() or int(calories_raw) <= 0:
            messagebox.showwarning(
                "Неверные данные", "Укажите калории положительным числом."
            )
            self.calories_field.focus()
            return

        entry = {
            "time": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "meal_type": meal_type,
            "dish": dish,
            "calories": int(calories_raw),
            "note": note,
        }

        self.current_user.setdefault("food_diary", []).append(entry)
        persist_user(self.current_user)

        self.dish_field.clear()
        self.calories_field.clear()
        self.note_field.clear()
        self._refresh_food_diary_page()

        messagebox.showinfo(
            "Сохранено",
            "Запись добавлена в дневник питания и сохранена в личный файл пациента.",
        )

    def _build_glucose_page(self) -> None:
        """Трекер глюкозы для мобильного формата с графиком и средним значением."""
        page = self._make_mobile_page("glucose")

        ctk.CTkLabel(
            page,
            text="ТРЕКЕР ГЛЮКОЗЫ",
            font=(FONT, 11, "bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(14, 2))

        ctk.CTkLabel(
            page,
            text="Уровень глюкозы в крови",
            font=(FONT, 21, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 10))

        form_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        form_card.pack(fill="x", padx=18, pady=(0, 12))

        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=16, pady=16)

        self.glucose_value_field = LightField(
            form, "Уровень глюкозы (ммоль/л) *", "Например: 05.40 или 6.25"
        )
        self.glucose_value_field.pack(fill="x", pady=(0, 8))

        self.glucose_dt_field = LightField(
            form, "Дата и время замера *", "ДД.ММ.ГГГГ ЧЧ:ММ"
        )
        self.glucose_dt_field.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            form,
            text="Время замера относительно еды",
            font=(FONT, 11, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        self.glucose_context_var = ctk.StringVar(value="Натощак")
        self.glucose_context_menu = ctk.CTkOptionMenu(
            form,
            values=["Натощак", "До еды", "После еды (2 ч)", "Перед сном", "Другое"],
            variable=self.glucose_context_var,
            height=38,
            corner_radius=12,
            fg_color="#FFFFFF",
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            font=(FONT, 13),
        )
        self.glucose_context_menu.pack(fill="x", pady=(0, 8))

        self.glucose_note_field = LightField(
            form, "Комментарий", "Необязательно: самочувствие"
        )
        self.glucose_note_field.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            form,
            text="Сохранить замер",
            height=38,
            corner_radius=19,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT, 13, "bold"),
            command=self._save_glucose_entry,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            form,
            text="На главную",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 12),
            command=lambda: self.switch_tab("home"),
        ).pack(fill="x")

        right_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        right_card.pack(fill="x", padx=18, pady=(0, 20))

        right_inner = ctk.CTkFrame(right_card, fg_color="transparent")
        right_inner.pack(fill="x", padx=16, pady=16)

        avg_header = ctk.CTkFrame(right_inner, fg_color="transparent")
        avg_header.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            avg_header,
            text="Средний уровень:",
            font=(FONT, 13, "bold"),
            text_color=COLORS["text"],
        ).pack(side="left")

        self.glucose_avg_label = ctk.CTkLabel(
            avg_header,
            text="--",
            font=(FONT, 13, "bold"),
            text_color=COLORS["accent"],
            fg_color=COLORS["accent_soft"],
            corner_radius=10,
        )
        self.glucose_avg_label.pack(side="right", ipadx=10, ipady=3)

        self.glucose_chart_canvas = Canvas(
            right_inner,
            height=180,
            bg="#FFFFFF",
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        self.glucose_chart_canvas.pack(fill="x", pady=(0, 10))
        self.glucose_chart_canvas.bind(
            "<Configure>", lambda _e: self._draw_glucose_chart()
        )

        ctk.CTkLabel(
            right_inner,
            text="История измерений",
            font=(FONT, 12, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        self.glucose_history_box = ctk.CTkTextbox(
            right_inner,
            height=140,
            corner_radius=12,
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=(FONT, 12),
            state="disabled",
        )
        self.glucose_history_box.pack(fill="x")

    def _parse_datetime(self, raw_dt: str) -> datetime | None:
        for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y %H:%M:%S"):
            try:
                return datetime.strptime(raw_dt.strip(), fmt)
            except ValueError:
                continue
        return None

    def _get_sorted_glucose_entries(self) -> list[dict]:
        if not self.current_user:
            return []
        entries = list(self.current_user.get("glucose_logs", []))

        def sort_key(item: dict):
            parsed = self._parse_datetime(str(item.get("datetime", "")))
            return (0, parsed) if parsed else (1, datetime.min)

        entries.sort(key=sort_key)
        return entries

    def _refresh_glucose_page(self, set_default_dt: bool = False) -> None:
        if not self.current_user:
            return

        if set_default_dt or not self.glucose_dt_field.get().strip():
            self.glucose_dt_field.set(datetime.now().strftime("%d.%m.%Y %H:%M"))

        sorted_entries = self._get_sorted_glucose_entries()
        if len(sorted_entries) < 2:
            self.glucose_avg_label.configure(text="--")
        else:
            avg_val = sum(float(e.get("value", 0.0)) for e in sorted_entries) / len(
                sorted_entries
            )
            self.glucose_avg_label.configure(text=f"{avg_val:05.2f} ммоль/л")

        if not sorted_entries:
            history_text = (
                "Измерений пока нет. Заполните форму выше и нажмите «Сохранить замер»."
            )
        else:
            lines = []
            for e in reversed(sorted_entries):
                val_str = f"{float(e.get('value', 0.0)):05.2f} ммоль/л"
                line = f"[{e.get('datetime', '')}] {val_str}"
                if e.get("context"):
                    line += f" • {e.get('context')}"
                if e.get("note"):
                    line += f" ({e.get('note')})"
                lines.append(line)
            history_text = "\n".join(lines)

        self.glucose_history_box.configure(state="normal")
        self.glucose_history_box.delete("1.0", "end")
        self.glucose_history_box.insert("1.0", history_text)
        self.glucose_history_box.configure(state="disabled")

        self._draw_glucose_chart()

    def _draw_glucose_chart(self) -> None:
        c = self.glucose_chart_canvas
        c.delete("all")

        w = c.winfo_width()
        h = c.winfo_height()
        if w < 60 or h < 60:
            return

        entries = self._get_sorted_glucose_entries()
        if not entries:
            c.create_text(
                w // 2,
                h // 2,
                text="Недостаточно данных для графика",
                fill=COLORS["text_muted"],
                font=(FONT, 11),
            )
            return

        pad_left = 42
        pad_right = 18
        pad_top = 20
        pad_bottom = 30
        plot_w = max(10, w - pad_left - pad_right)
        plot_h = max(10, h - pad_top - pad_bottom)

        values = [float(e.get("value", 0.0)) for e in entries]
        min_v = min(values)
        max_v = max(values)
        if abs(max_v - min_v) < 0.01:
            min_v = max(0.0, min_v - 1.0)
            max_v = max_v + 1.0
        else:
            margin = (max_v - min_v) * 0.15
            min_v = max(0.0, min_v - margin)
            max_v = max_v + margin

        for i in range(4):
            frac = i / 3
            y = pad_top + plot_h * (1 - frac)
            val = min_v + (max_v - min_v) * frac
            c.create_line(pad_left, y, w - pad_right, y, fill="#E5E7EB", dash=(3, 3))
            c.create_text(
                pad_left - 6,
                y,
                text=f"{val:05.2f}",
                fill=COLORS["text_muted"],
                font=(FONT, 8),
                anchor="e",
            )

        coords: list[tuple[float, float, dict]] = []
        n = len(entries)
        for idx, entry in enumerate(entries):
            x = (
                pad_left + plot_w / 2
                if n == 1
                else pad_left + (idx / (n - 1)) * plot_w
            )
            v = float(entry.get("value", 0.0))
            norm_y = (v - min_v) / (max_v - min_v)
            y = pad_top + plot_h * (1 - norm_y)
            coords.append((x, y, entry))

        if len(coords) >= 2:
            line_pts = [pt for x, y, _ in coords for pt in (x, y)]
            c.create_line(
                *line_pts,
                fill=COLORS["accent"],
                width=2.2,
                smooth=False,
            )

        for idx, (x, y, entry) in enumerate(coords):
            val_str = f"{float(entry.get('value', 0.0)):05.2f}"
            dt_str = str(entry.get("datetime", ""))
            short_dt = dt_str[5:11] if len(dt_str) >= 16 else dt_str

            c.create_oval(
                x - 4,
                y - 4,
                x + 4,
                y + 4,
                fill="#FFFFFF",
                outline=COLORS["accent"],
                width=2,
            )
            c.create_text(
                x,
                y - 10,
                text=val_str,
                fill=COLORS["text"],
                font=(FONT, 8, "bold"),
            )

            if n <= 5 or idx in (0, n - 1) or idx % max(1, n // 3) == 0:
                c.create_text(
                    x,
                    h - pad_bottom + 12,
                    text=short_dt,
                    fill=COLORS["text_muted"],
                    font=(FONT, 8),
                )

    def _save_glucose_entry(self) -> None:
        if not self.current_user:
            self.switch_tab("login")
            return

        raw_val = self.glucose_value_field.get().strip().replace(",", ".")
        raw_dt = self.glucose_dt_field.get().strip()
        context = self.glucose_context_var.get()
        note = self.glucose_note_field.get().strip()

        try:
            glucose_val = float(raw_val)
        except ValueError:
            messagebox.showwarning(
                "Неверные данные",
                "Укажите уровень глюкозы числом в ммоль/л (например: 05.40 или 6.25).",
            )
            self.glucose_value_field.focus()
            return

        if glucose_val <= 0 or glucose_val > 50:
            messagebox.showwarning(
                "Неверные данные",
                "Уровень глюкозы должен быть больше 0 и не превышать 50 ммоль/л.",
            )
            self.glucose_value_field.focus()
            return

        parsed_dt = self._parse_datetime(raw_dt)
        if parsed_dt is None:
            messagebox.showwarning(
                "Неверная дата или время",
                "Введите дату и время в формате ДД.ММ.ГГГГ ЧЧ:ММ (например: 11.12.2026 08:30).",
            )
            self.glucose_dt_field.focus()
            return

        entry = {
            "value": round(glucose_val, 2),
            "datetime": parsed_dt.strftime("%d.%m.%Y %H:%M"),
            "context": context,
            "note": note,
        }

        self.current_user.setdefault("glucose_logs", []).append(entry)
        persist_user(self.current_user)

        self.glucose_value_field.clear()
        self.glucose_note_field.clear()
        self._refresh_glucose_page(set_default_dt=True)

        messagebox.showinfo(
            "Сохранено",
            f"Замер {glucose_val:05.2f} ммоль/л добавлен в трекер глюкозы и сохранён.",
        )

    def _build_steps_page(self) -> None:
        """Меню счётчика шагов с ручным вводом для мобильного формата."""
        page = self._make_mobile_page("steps")

        ctk.CTkLabel(
            page,
            text="СЧЁТЧИК ШАГОВ",
            font=(FONT, 11, "bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(14, 2))

        ctk.CTkLabel(
            page,
            text="Учёт шагов (ручной ввод)",
            font=(FONT, 21, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 10))

        form_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        form_card.pack(fill="x", padx=18, pady=(0, 12))

        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=16, pady=16)

        self.steps_count_field = LightField(
            form, "Количество шагов *", "Например: 7500"
        )
        self.steps_count_field.pack(fill="x", pady=(0, 8))

        self.steps_dt_field = LightField(
            form, "Дата и время *", "ДД.ММ.ГГГГ ЧЧ:ММ"
        )
        self.steps_dt_field.pack(fill="x", pady=(0, 8))

        self.steps_note_field = LightField(
            form, "Комментарий", "Необязательно: прогулка, тренировка"
        )
        self.steps_note_field.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            form,
            text="Сохранить шаги",
            height=38,
            corner_radius=19,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT, 13, "bold"),
            command=self._save_steps_entry,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            form,
            text="На главную",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 12),
            command=lambda: self.switch_tab("home"),
        ).pack(fill="x")

        list_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        list_card.pack(fill="x", padx=18, pady=(0, 20))

        list_inner = ctk.CTkFrame(list_card, fg_color="transparent")
        list_inner.pack(fill="x", padx=16, pady=16)

        ctk.CTkLabel(
            list_inner,
            text="История шагов пациента",
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.steps_history_box = ctk.CTkTextbox(
            list_inner,
            height=180,
            corner_radius=12,
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=(FONT, 12),
            state="disabled",
        )
        self.steps_history_box.pack(fill="x")

    def _refresh_steps_page(self, set_default_dt: bool = False) -> None:
        if not self.current_user:
            return
        if set_default_dt or not self.steps_dt_field.get().strip():
            self.steps_dt_field.set(datetime.now().strftime("%d.%m.%Y %H:%M"))

        entries = self.current_user.get("steps_logs", [])
        if not entries:
            text = "Записей о шагах пока нет. Введите количество шагов выше и нажмите «Сохранить шаги»."
        else:
            total_steps = sum(int(e.get("steps", 0)) for e in entries)
            lines = [f"Всего шагов: {total_steps}\n" + "-" * 32]
            for e in reversed(entries):
                line = f"[{e.get('datetime', '')}] {int(e.get('steps', 0))} шагов"
                if e.get("note"):
                    line += f" ({e.get('note')})"
                lines.append(line)
            text = "\n".join(lines)

        self.steps_history_box.configure(state="normal")
        self.steps_history_box.delete("1.0", "end")
        self.steps_history_box.insert("1.0", text)
        self.steps_history_box.configure(state="disabled")

    def _save_steps_entry(self) -> None:
        if not self.current_user:
            self.switch_tab("login")
            return

        steps_raw = self.steps_count_field.get().strip().replace(" ", "")
        dt_raw = self.steps_dt_field.get().strip()
        note = self.steps_note_field.get().strip()

        if not steps_raw.isdigit() or int(steps_raw) <= 0:
            messagebox.showwarning(
                "Неверные данные", "Введите количество шагов положительным целым числом."
            )
            self.steps_count_field.focus()
            return

        parsed_dt = self._parse_datetime(dt_raw)
        if parsed_dt is None:
            messagebox.showwarning(
                "Неверная дата или время",
                "Введите дату и время в формате ДД.ММ.ГГГГ ЧЧ:ММ (например: 11.12.2026 18:00).",
            )
            self.steps_dt_field.focus()
            return

        entry = {
            "steps": int(steps_raw),
            "datetime": parsed_dt.strftime("%d.%m.%Y %H:%M"),
            "note": note,
        }

        self.current_user.setdefault("steps_logs", []).append(entry)
        persist_user(self.current_user)

        self.steps_count_field.clear()
        self.steps_note_field.clear()
        self._refresh_steps_page(set_default_dt=True)

        messagebox.showinfo(
            "Сохранено",
            f"Запись ({int(steps_raw)} шагов) добавлена и сохранена в профиль.",
        )

    def _build_sleep_page(self) -> None:
        """Меню отслеживания времени сна для мобильного формата."""
        page = self._make_mobile_page("sleep")

        ctk.CTkLabel(
            page,
            text="ВРЕМЯ СНА",
            font=(FONT, 11, "bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(14, 2))

        ctk.CTkLabel(
            page,
            text="Отслеживание времени сна",
            font=(FONT, 21, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 10))

        form_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        form_card.pack(fill="x", padx=18, pady=(0, 12))

        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=16, pady=16)

        self.sleep_start_field = LightField(
            form, "Когда уснул (дата и время) *", "ДД.ММ.ГГГГ ЧЧ:ММ"
        )
        self.sleep_start_field.pack(fill="x", pady=(0, 8))

        self.sleep_end_field = LightField(
            form, "Когда встал (дата и время) *", "ДД.ММ.ГГГГ ЧЧ:ММ"
        )
        self.sleep_end_field.pack(fill="x", pady=(0, 8))

        self.sleep_note_field = LightField(
            form, "Комментарий", "Необязательно: качество сна"
        )
        self.sleep_note_field.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            form,
            text="Сохранить сон",
            height=38,
            corner_radius=19,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT, 13, "bold"),
            command=self._save_sleep_entry,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            form,
            text="На главную",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 12),
            command=lambda: self.switch_tab("home"),
        ).pack(fill="x")

        list_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        list_card.pack(fill="x", padx=18, pady=(0, 20))

        list_inner = ctk.CTkFrame(list_card, fg_color="transparent")
        list_inner.pack(fill="x", padx=16, pady=16)

        ctk.CTkLabel(
            list_inner,
            text="История сна пациента",
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.sleep_history_box = ctk.CTkTextbox(
            list_inner,
            height=180,
            corner_radius=12,
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=(FONT, 12),
            state="disabled",
        )
        self.sleep_history_box.pack(fill="x")

    def _refresh_sleep_page(self, set_default_dt: bool = False) -> None:
        if not self.current_user:
            return
        if set_default_dt:
            now = datetime.now()
            if not self.sleep_start_field.get().strip():
                yesterday_evening = (now - timedelta(days=1)).replace(
                    hour=23, minute=0, second=0, microsecond=0
                )
                self.sleep_start_field.set(yesterday_evening.strftime("%d.%m.%Y %H:%M"))
            if not self.sleep_end_field.get().strip():
                self.sleep_end_field.set(now.strftime("%d.%m.%Y %H:%M"))

        entries = self.current_user.get("sleep_logs", [])
        if not entries:
            text = "Записей о сне пока нет. Укажите время когда уснул и когда встал выше."
        else:
            avg_min = round(
                sum(int(e.get("duration_min", 0)) for e in entries) / len(entries)
            )
            lines = [
                f"Средний сон: {format_duration_minutes(avg_min)}\n"
                + "-" * 32
            ]
            for e in reversed(entries):
                dur = format_duration_minutes(int(e.get("duration_min", 0)))
                line = (
                    f"[{e.get('sleep_dt', '')} -> {e.get('wake_dt', '')}] {dur}"
                )
                if e.get("note"):
                    line += f" ({e.get('note')})"
                lines.append(line)
            text = "\n".join(lines)

        self.sleep_history_box.configure(state="normal")
        self.sleep_history_box.delete("1.0", "end")
        self.sleep_history_box.insert("1.0", text)
        self.sleep_history_box.configure(state="disabled")

    def _save_sleep_entry(self) -> None:
        if not self.current_user:
            self.switch_tab("login")
            return

        sleep_raw = self.sleep_start_field.get().strip()
        wake_raw = self.sleep_end_field.get().strip()
        note = self.sleep_note_field.get().strip()

        sleep_dt = self._parse_datetime(sleep_raw)
        if sleep_dt is None:
            messagebox.showwarning(
                "Неверная дата или время",
                "Укажите время когда уснул в формате ДД.ММ.ГГГГ ЧЧ:ММ.",
            )
            self.sleep_start_field.focus()
            return

        wake_dt = self._parse_datetime(wake_raw)
        if wake_dt is None:
            messagebox.showwarning(
                "Неверная дата или время",
                "Укажите время когда встал в формате ДД.ММ.ГГГГ ЧЧ:ММ.",
            )
            self.sleep_end_field.focus()
            return

        if wake_dt <= sleep_dt:
            messagebox.showwarning(
                "Неверный интервал",
                "Время пробуждения должно быть позже времени засыпания.",
            )
            self.sleep_end_field.focus()
            return

        duration_min = int((wake_dt - sleep_dt).total_seconds() // 60)
        entry = {
            "sleep_dt": sleep_dt.strftime("%d.%m.%Y %H:%M"),
            "wake_dt": wake_dt.strftime("%d.%m.%Y %H:%M"),
            "duration_min": duration_min,
            "note": note,
        }

        self.current_user.setdefault("sleep_logs", []).append(entry)
        persist_user(self.current_user)

        self.sleep_note_field.clear()
        self._refresh_sleep_page(set_default_dt=False)

        messagebox.showinfo(
            "Сохранено",
            f"Запись о сне ({format_duration_minutes(duration_min)}) сохранена.",
        )

    def _build_reminders_page(self) -> None:
        """Страница умных уведомлений в основном окне с выбором повтора."""
        page = self._make_mobile_page("reminders")

        ctk.CTkLabel(
            page,
            text="УМНЫЕ УВЕДОМЛЕНИЯ",
            font=(FONT, 11, "bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(14, 2))

        ctk.CTkLabel(
            page,
            text="Напоминания пациента",
            font=(FONT, 21, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 10))

        form_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        form_card.pack(fill="x", padx=18, pady=(0, 12))

        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=16, pady=16)

        self.reminder_title_field = LightField(
            form, "Напоминание *", "Например: Принять таблетку"
        )
        self.reminder_title_field.pack(fill="x", pady=(0, 8))

        self.reminder_time_field = LightField(
            form, "Время *", "Например: 08:30 или 20:00"
        )
        self.reminder_time_field.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            form,
            text="Когда повторять напоминание *",
            font=(FONT, 11, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        self.reminder_repeat_var = ctk.StringVar(value="Ежедневно")
        self.reminder_repeat_menu = ctk.CTkOptionMenu(
            form,
            values=["Ежедневно", "По будням", "По выходным", "Один раз"],
            variable=self.reminder_repeat_var,
            height=38,
            corner_radius=12,
            fg_color="#FFFFFF",
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            font=(FONT, 13),
        )
        self.reminder_repeat_menu.pack(fill="x", pady=(0, 8))

        self.reminder_note_field = LightField(
            form, "Комментарий", "Необязательно: дозировка"
        )
        self.reminder_note_field.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            form,
            text="Добавить напоминание",
            height=38,
            corner_radius=19,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT, 13, "bold"),
            command=self._add_reminder_entry,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            form,
            text="Очистить список",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color="#FEE2E2",
            text_color="#DC2626",
            font=(FONT, 12, "bold"),
            command=self._clear_reminders_entries,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            form,
            text="В профиль",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 12),
            command=lambda: self.switch_tab("user_profile"),
        ).pack(fill="x")

        list_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        list_card.pack(fill="x", padx=18, pady=(0, 20))

        list_inner = ctk.CTkFrame(list_card, fg_color="transparent")
        list_inner.pack(fill="x", padx=16, pady=16)

        ctk.CTkLabel(
            list_inner,
            text="Сохраненные напоминания",
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.reminders_history_box = ctk.CTkTextbox(
            list_inner,
            height=170,
            corner_radius=12,
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=(FONT, 12),
            state="disabled",
        )
        self.reminders_history_box.pack(fill="x")

    def _refresh_reminders_page(self) -> None:
        if not self.current_user:
            self.switch_tab("login")
            return
        reminders = self.current_user.get("reminders", [])
        if not reminders:
            text = "Напоминаний пока нет. Заполните форму выше и нажмите «Добавить напоминание»."
        else:
            lines = []
            for idx, item in enumerate(reminders, start=1):
                repeat_mode = item.get("repeat", "Ежедневно")
                line = (
                    f"{idx}. [{item.get('time', '')}] {item.get('title', '')} "
                    f"• {repeat_mode}"
                )
                if item.get("note"):
                    line += f" ({item.get('note')})"
                lines.append(line)
            text = "\n".join(lines)

        self.reminders_history_box.configure(state="normal")
        self.reminders_history_box.delete("1.0", "end")
        self.reminders_history_box.insert("1.0", text)
        self.reminders_history_box.configure(state="disabled")

    def _add_reminder_entry(self) -> None:
        if not self.current_user:
            self.switch_tab("login")
            return

        title = self.reminder_title_field.get().strip()
        time_raw = self.reminder_time_field.get().strip()
        repeat_mode = self.reminder_repeat_var.get()
        note = self.reminder_note_field.get().strip()

        if not title:
            messagebox.showwarning("Ошибка", "Введите текст напоминания.")
            self.reminder_title_field.focus()
            return

        parsed_time = None
        for fmt in ("%H:%M", "%H.%M"):
            try:
                parsed_time = datetime.strptime(time_raw, fmt).strftime("%H:%M")
                break
            except ValueError:
                continue

        if parsed_time is None:
            messagebox.showwarning(
                "Неверное время",
                "Введите время в формате ЧЧ:ММ (например: 08:30 или 20:00).",
            )
            self.reminder_time_field.focus()
            return

        self.current_user.setdefault("reminders", []).append(
            {
                "time": parsed_time,
                "title": title,
                "repeat": repeat_mode,
                "note": note,
            }
        )
        self.current_user["reminders"].sort(key=lambda x: x.get("time", ""))
        persist_user(self.current_user)

        self.reminder_title_field.clear()
        self.reminder_time_field.clear()
        self.reminder_note_field.clear()
        self._refresh_reminders_page()
        self.reminder_title_field.focus()

        messagebox.showinfo(
            "Сохранено",
            "Напоминание добавлено и сохранено в профиль пациента.",
        )

    def _clear_reminders_entries(self) -> None:
        if not self.current_user or not self.current_user.get("reminders"):
            return
        if not messagebox.askyesno("Подтверждение", "Удалить все напоминания?"):
            return
        self.current_user["reminders"] = []
        persist_user(self.current_user)
        self._refresh_reminders_page()

    def _build_profile_page(self) -> None:
        """Электронная медкарта для мобильного формата."""
        page = self._make_mobile_page("profile")

        ctk.CTkLabel(
            page,
            text="ЭЛЕКТРОННАЯ МЕДКАРТА",
            font=(FONT, 11, "bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(14, 2))

        ctk.CTkLabel(
            page,
            text="Болезни и обследования",
            font=(FONT, 21, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 10))

        form_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        form_card.pack(fill="x", padx=18, pady=(0, 12))

        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=16, pady=16)

        self.med_diseases_field = LightField(
            form, "Болезни пациента *", "Например: Гипертония"
        )
        self.med_diseases_field.pack(fill="x", pady=(0, 8))

        self.med_exam_title_field = LightField(
            form, "Обследование / анализ *", "Например: HbA1c"
        )
        self.med_exam_title_field.pack(fill="x", pady=(0, 8))

        self.med_exam_result_field = LightField(
            form, "Результат обследования *", "Например: 5.8% (норма)"
        )
        self.med_exam_result_field.pack(fill="x", pady=(0, 8))

        self.med_exam_note_field = LightField(
            form, "Комментарий врача", "Необязательно"
        )
        self.med_exam_note_field.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            form,
            text="Сохранить запись",
            height=38,
            corner_radius=19,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT, 13, "bold"),
            command=self._save_medcard_entry,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            form,
            text="Выписка (.txt)",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 12),
            command=self.save_profile_as,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            form,
            text="На главную",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 12),
            command=lambda: self.switch_tab("home"),
        ).pack(fill="x")

        list_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        list_card.pack(fill="x", padx=18, pady=(0, 20))

        list_inner = ctk.CTkFrame(list_card, fg_color="transparent")
        list_inner.pack(fill="x", padx=16, pady=16)

        ctk.CTkLabel(
            list_inner,
            text="Данные медкарты пациента",
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.medcard_history_box = ctk.CTkTextbox(
            list_inner,
            height=190,
            corner_radius=12,
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=(FONT, 12),
            state="disabled",
        )
        self.medcard_history_box.pack(fill="x")

    def _build_user_profile_page(self) -> None:
        """Профиль пациента для мобильного формата со строкой умных уведомлений."""
        page = self._make_mobile_page("user_profile")

        ctk.CTkLabel(
            page,
            text="ЛИЧНЫЙ ПРОФИЛЬ",
            font=(FONT, 11, "bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(14, 2))

        ctk.CTkLabel(
            page,
            text="Данные профиля",
            font=(FONT, 21, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 10))

        edit_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        edit_card.pack(fill="x", padx=18, pady=(0, 12))

        edit_form = ctk.CTkFrame(edit_card, fg_color="transparent")
        edit_form.pack(fill="x", padx=16, pady=16)

        self.prof_name_field = LightField(
            edit_form, "Имя (не изменяется)", "Имя", readonly=True
        )
        self.prof_name_field.pack(fill="x", pady=(0, 8))

        self.prof_surname_field = LightField(
            edit_form, "Фамилия (не изменяется)", "Фамилия", readonly=True
        )
        self.prof_surname_field.pack(fill="x", pady=(0, 8))

        self.prof_phone_field = LightField(edit_form, "Телефон *", "+7 (999) 123-45-67")
        self.prof_phone_field.pack(fill="x", pady=(0, 8))

        self.prof_country_field = LightField(edit_form, "Страна *", "Россия")
        self.prof_country_field.pack(fill="x", pady=(0, 8))

        self.prof_city_field = LightField(edit_form, "Город проживания *", "Город")
        self.prof_city_field.pack(fill="x", pady=(0, 8))

        self.prof_address_field = LightField(
            edit_form, "Прописка *", "Адрес регистрации / прописки"
        )
        self.prof_address_field.pack(fill="x", pady=(0, 8))

        self.prof_allergy_field = LightField(
            edit_form, "Аллергия", "Нет / укажите аллергены"
        )
        self.prof_allergy_field.pack(fill="x", pady=(0, 10))

        # Строка «Умные уведомления» внутри профиля -> открывает страницу внутри этого окна
        self.notif_row = ctk.CTkFrame(
            edit_form,
            corner_radius=12,
            fg_color="#FFFFFF",
            border_width=1,
            border_color=COLORS["border"],
            cursor="hand2",
        )
        self.notif_row.pack(fill="x", pady=(0, 12))

        self.notif_title_lbl = ctk.CTkLabel(
            self.notif_row,
            text="🔔 Умные уведомления",
            font=(FONT, 13, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        self.notif_title_lbl.pack(side="left", padx=12, pady=10)

        self.notif_meta_lbl = ctk.CTkLabel(
            self.notif_row,
            text="0 нап. ›",
            font=(FONT, 12, "bold"),
            text_color=COLORS["accent"],
            anchor="e",
        )
        self.notif_meta_lbl.pack(side="right", padx=12, pady=10)

        for w in (self.notif_row, self.notif_title_lbl, self.notif_meta_lbl):
            w.bind("<Button-1>", lambda _e: self.switch_tab("reminders"))
            w.bind(
                "<Enter>", lambda _e: self.notif_row.configure(fg_color=COLORS["accent_soft"])
            )
            w.bind("<Leave>", lambda _e: self.notif_row.configure(fg_color="#FFFFFF"))

        ctk.CTkButton(
            edit_form,
            text="Сохранить профиль",
            height=38,
            corner_radius=19,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT, 13, "bold"),
            command=self._save_user_profile,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            edit_form,
            text="Выписка (.txt)",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 12),
            command=self.save_profile_as,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            edit_form,
            text="На главную",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            font=(FONT, 12),
            command=lambda: self.switch_tab("home"),
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            edit_form,
            text="Выйти из аккаунта",
            height=36,
            corner_radius=18,
            fg_color="#FFFFFF",
            hover_color="#FEE2E2",
            text_color="#DC2626",
            font=(FONT, 12, "bold"),
            command=self.logout_user,
        ).pack(fill="x")

        info_card = ctk.CTkFrame(page, corner_radius=18, fg_color=COLORS["card"])
        info_card.pack(fill="x", padx=18, pady=(0, 20))

        info_inner = ctk.CTkFrame(info_card, fg_color="transparent")
        info_inner.pack(fill="x", padx=16, pady=16)

        ctk.CTkLabel(
            info_inner,
            text="Карточка пользователя",
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.user_profile_box = ctk.CTkTextbox(
            info_inner,
            height=190,
            corner_radius=12,
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=(FONT, 12),
            state="disabled",
        )
        self.user_profile_box.pack(fill="x")

    def _refresh_user_profile_page(self) -> None:
        if not self.current_user:
            self.switch_tab("login")
            return

        u = ensure_user_defaults(self.current_user)

        self.prof_name_field.set(u.get("name", ""))
        self.prof_surname_field.set(u.get("surname", ""))
        self.prof_phone_field.set(u.get("phone", ""))
        self.prof_country_field.set(u.get("country", ""))
        self.prof_city_field.set(u.get("city", ""))
        self.prof_address_field.set(u.get("registration", ""))
        self.prof_allergy_field.set(u.get("allergy", "Нет"))

        reminders = u.get("reminders", [])
        self.notif_meta_lbl.configure(text=f"{len(reminders)} нап. ›")

        reminders_lines = (
            "\n".join(
                f"  • [{r.get('time', '')}] {r.get('title', '')} ({r.get('repeat', 'Ежедневно')})"
                + (f" [{r.get('note')}]" if r.get("note") else "")
                for r in reminders
            )
            if reminders
            else "  Нет напоминаний"
        )

        summary = (
            f"ФИО: {u.get('fio', '')}\n"
            f"СНИЛС: {u.get('snils', '')}\n"
            f"Телефон: {u.get('phone', '')}\n"
            f"Страна: {u.get('country', '')}\n"
            f"Город: {u.get('city', '')}\n"
            f"Прописка: {u.get('registration', '')}\n"
            f"Аллергия: {u.get('allergy', 'Нет')}\n"
            f"Уведомления:\n{reminders_lines}\n"
        )

        self.user_profile_box.configure(state="normal")
        self.user_profile_box.delete("1.0", "end")
        self.user_profile_box.insert("1.0", summary)
        self.user_profile_box.configure(state="disabled")

    def _save_user_profile(self) -> None:
        if not self.current_user:
            self.switch_tab("login")
            return

        phone = self.prof_phone_field.get().strip()
        phone_digits = re.sub(r"\D", "", phone)
        if not phone or len(phone_digits) < 7 or not all(
            ch.isdigit() or ch in "+-() " for ch in phone
        ):
            messagebox.showwarning(
                "Неверные данные", "Поле «Телефон» заполнено неверно."
            )
            self.prof_phone_field.focus()
            return

        country = self._validate_text(self.prof_country_field, "Страна", "- ")
        if country is None:
            return
        city = self._validate_text(self.prof_city_field, "Город проживания", "- ")
        if city is None:
            return
        address = self._validate_text(
            self.prof_address_field, "Прописка", "- ,.0123456789/№"
        )
        if address is None:
            return

        allergy_raw = self.prof_allergy_field.get().strip()
        allergy = allergy_raw if allergy_raw else "Нет"
        if not all(ch.isalpha() or ch in "- ,.0123456789()" for ch in allergy):
            messagebox.showwarning(
                "Неверные данные", "Поле «Аллергия» заполнено неверно."
            )
            self.prof_allergy_field.focus()
            return

        self.current_user["phone"] = phone
        self.current_user["country"] = country
        self.current_user["city"] = city
        self.current_user["registration"] = address
        self.current_user["allergy"] = allergy

        persist_user(self.current_user)
        self._refresh_topbar_state()
        self._refresh_user_profile_page()

        messagebox.showinfo(
            "Сохранено",
            "Личные данные профиля обновлены и сохранены.",
        )

    def _render_profile(self) -> None:
        if not self.current_user:
            self.switch_tab("login")
            return

        user = ensure_user_defaults(self.current_user)
        self.med_diseases_field.set(user.get("diseases", ""))

        lines = [
            f"Пациент: {user['fio']}",
            f"СНИЛС: {user['snils']}",
            f"Болезни: {user.get('diseases', 'Не указаны')}",
            "-" * 32,
            "Результаты обследований:",
        ]

        if user["exams"]:
            for ex in reversed(user["exams"]):
                row = (
                    f"• [{ex.get('date', '')}] {ex.get('title', '')}: "
                    f"{ex.get('result', '')}"
                )
                if ex.get("note"):
                    row += f" ({ex.get('note')})"
                lines.append(row)
        else:
            lines.append("Обследований пока нет. Заполните форму выше и нажмите «Сохранить запись».")

        self.medcard_history_box.configure(state="normal")
        self.medcard_history_box.delete("1.0", "end")
        self.medcard_history_box.insert("1.0", "\n".join(lines))
        self.medcard_history_box.configure(state="disabled")

    def _save_medcard_entry(self) -> None:
        if not self.current_user:
            self.switch_tab("login")
            return

        diseases = self.med_diseases_field.get().strip()
        exam_title = self.med_exam_title_field.get().strip()
        exam_result = self.med_exam_result_field.get().strip()
        exam_note = self.med_exam_note_field.get().strip()

        if not diseases:
            messagebox.showwarning("Ошибка", "Укажите заболевания пациента.")
            self.med_diseases_field.focus()
            return

        if not exam_title and not exam_result:
            self.current_user["diseases"] = diseases
            persist_user(self.current_user)
            self._render_profile()
            messagebox.showinfo(
                "Сохранено",
                "Данные о болезнях обновлены и сохранены в личный файл пациента.",
            )
            return

        if not exam_title:
            messagebox.showwarning("Ошибка", "Укажите название обследования.")
            self.med_exam_title_field.focus()
            return
        if not exam_result:
            messagebox.showwarning("Ошибка", "Укажите результат обследования.")
            self.med_exam_result_field.focus()
            return

        self.current_user["diseases"] = diseases
        self.current_user.setdefault("exams", []).append(
            {
                "date": datetime.now().strftime("%d.%m.%Y"),
                "title": exam_title,
                "result": exam_result,
                "note": exam_note,
            }
        )
        persist_user(self.current_user)

        self.med_exam_title_field.clear()
        self.med_exam_result_field.clear()
        self.med_exam_note_field.clear()
        self._render_profile()

        messagebox.showinfo(
            "Сохранено",
            "Запись об обследовании добавлена в медкарту и сохранена в файл.",
        )

    def switch_tab(self, tab_key: str, animate: bool = True) -> None:
        protected_tabs = (
            "home",
            "profile",
            "food_diary",
            "glucose",
            "steps",
            "sleep",
            "user_profile",
            "reminders",
        )
        if tab_key in protected_tabs and not self.current_user:
            tab_key = "login"

        if self._anim_job is not None:
            self.after_cancel(self._anim_job)
            self._anim_job = None

        self.active_tab = tab_key
        self._refresh_topbar_state()

        for k, btn in self.nav_buttons.items():
            if k == tab_key:
                btn.configure(
                    fg_color=COLORS["accent_soft"],
                    text_color=COLORS["accent"],
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLORS["text_muted"],
                )

        if tab_key == "home":
            self._refresh_home_page()
        elif tab_key == "profile":
            self._render_profile()
        elif tab_key == "food_diary":
            self._refresh_food_diary_page()
        elif tab_key == "glucose":
            self._refresh_glucose_page(set_default_dt=True)
        elif tab_key == "steps":
            self._refresh_steps_page(set_default_dt=True)
        elif tab_key == "sleep":
            self._refresh_sleep_page(set_default_dt=True)
        elif tab_key == "user_profile":
            self._refresh_user_profile_page()
        elif tab_key == "reminders":
            self._refresh_reminders_page()

        for k, page in self.pages.items():
            if k != tab_key:
                page.place_forget()

        target = self.pages[tab_key]
        if not animate:
            target.place(relx=0.0, rely=0.0, relwidth=1.0, relheight=1.0)
            return

        steps = 8
        start_x = 0.04

        def step(i: int) -> None:
            t = i / steps
            eased = 1 - (1 - t) * (1 - t)
            offset_x = start_x * (1 - eased)
            target.place(relx=offset_x, rely=0.0, relwidth=1.0, relheight=1.0)
            if i < steps:
                self._anim_job = self.after(16, lambda: step(i + 1))
            else:
                self._anim_job = None

        step(0)

    def _format_reg_snils(self, _event=None) -> None:
        digits = normalize_snils(self.reg_snils.get())
        formatted = format_snils(digits)
        if self.reg_snils.get() != formatted:
            self.reg_snils.set(formatted)
            self.reg_snils.entry.icursor("end")

    def _format_login_snils(self, _event=None) -> None:
        digits = normalize_snils(self.login_snils.get())
        formatted = format_snils(digits)
        if self.login_snils.get() != formatted:
            self.login_snils.set(formatted)
            self.login_snils.entry.icursor("end")

    def _toggle_reg_password(self) -> None:
        visible = bool(self.show_reg_pass.get())
        self.reg_pass.set_password_visible(visible)
        self.reg_pass_confirm.set_password_visible(visible)

    def _toggle_login_password(self) -> None:
        self.login_pass.set_password_visible(bool(self.show_login_pass.get()))

    def clear_register_form(self) -> None:
        for field in (
            self.reg_name,
            self.reg_surname,
            self.reg_snils,
            self.reg_phone,
            self.reg_country,
            self.reg_city,
            self.reg_address,
            self.reg_diseases,
            self.reg_pass,
            self.reg_pass_confirm,
        ):
            field.clear()

    def _validate_text(
        self, field: LightField, title: str, allowed_extra: str = "- "
    ) -> str | None:
        val = field.get().strip()
        if not val:
            messagebox.showwarning("Ошибка", f"Поле «{title}» не заполнено.")
            field.focus()
            return None
        if not all(ch.isalpha() or ch in allowed_extra for ch in val):
            messagebox.showwarning(
                "Неверные данные", f"Поле «{title}» заполнено неверно."
            )
            field.focus()
            return None
        return val

    def handle_register(self) -> None:
        snils_digits = normalize_snils(self.reg_snils.get())
        if len(snils_digits) != 11:
            messagebox.showwarning("Ошибка", "СНИЛС должен содержать ровно 11 цифр.")
            self.reg_snils.focus()
            return

        db = load_db()
        if snils_digits in db:
            messagebox.showwarning(
                "Аккаунт уже существует",
                "Аккаунт с таким СНИЛС уже зарегистрирован!\n"
                "Пожалуйста, выполните вход в свой профиль.",
            )
            self.login_snils.set(format_snils(snils_digits))
            self.switch_tab("login")
            return

        name = self._validate_text(self.reg_name, "Имя", "- ")
        if name is None:
            return
        surname = self._validate_text(self.reg_surname, "Фамилия", "- ")
        if surname is None:
            return

        phone = self.reg_phone.get().strip()
        phone_digits = re.sub(r"\D", "", phone)
        if not phone or len(phone_digits) < 7 or not all(
            ch.isdigit() or ch in "+-() " for ch in phone
        ):
            messagebox.showwarning(
                "Неверные данные", "Поле «Номер телефона» заполнено неверно."
            )
            self.reg_phone.focus()
            return

        country = self._validate_text(self.reg_country, "Страна", "- ")
        if country is None:
            return
        city = self._validate_text(self.reg_city, "Город проживания", "- ")
        if city is None:
            return
        address = self._validate_text(
            self.reg_address, "Прописка", "- ,.0123456789/№"
        )
        if address is None:
            return
        diseases = self._validate_text(self.reg_diseases, "Заболевания", "- ,.")
        if diseases is None:
            return

        password = self.reg_pass.get()
        password_confirm = self.reg_pass_confirm.get()
        if len(password) < 4:
            messagebox.showwarning(
                "Слабый пароль", "Пароль должен содержать минимум 4 символа."
            )
            self.reg_pass.focus()
            return
        if password != password_confirm:
            messagebox.showwarning("Ошибка", "Пароли не совпадают.")
            self.reg_pass_confirm.focus()
            return

        fio = build_fio(name, surname)
        user_record = ensure_user_defaults(
            {
                "fio": fio,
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
                "password_hash": hash_password(password),
            }
        )

        personal_file = persist_user(user_record)

        self.current_user = user_record
        self.clear_register_form()

        messagebox.showinfo(
            "Регистрация завершена",
            f"Аккаунт для {fio} создан!\n"
            f"База данных: {DB_FILE}\n"
            f"Личный файл: {personal_file}",
        )
        self.switch_tab("home")

    def handle_login(self) -> None:
        fio_input = " ".join(self.login_fio.get().strip().split())
        snils_digits = normalize_snils(self.login_snils.get())
        password = self.login_pass.get()

        if not fio_input:
            messagebox.showwarning("Ошибка", "Введите ФИО.")
            self.login_fio.focus()
            return
        if len(snils_digits) != 11:
            messagebox.showwarning("Ошибка", "СНИЛС должен содержать 11 цифр.")
            self.login_snils.focus()
            return
        if not password:
            messagebox.showwarning("Ошибка", "Введите пароль.")
            self.login_pass.focus()
            return

        db = load_db()
        user = db.get(snils_digits)
        if not user:
            messagebox.showerror("Ошибка входа", "Аккаунт с таким СНИЛС не найден.")
            return

        if " ".join(user.get("fio", "").split()).lower() != fio_input.lower():
            messagebox.showerror(
                "Ошибка входа", "ФИО не совпадает с данными аккаунта."
            )
            return

        if user.get("password_hash") != hash_password(password):
            messagebox.showerror("Ошибка входа", "Неверный пароль.")
            return

        ensure_user_defaults(user)
        self.current_user = user
        write_personal_file(user)
        self.login_pass.clear()
        self.switch_tab("home")

    def logout_user(self) -> None:
        self.current_user = None
        self.switch_tab("login")

    def save_profile_as(self) -> None:
        if not self.current_user:
            return
        u = self.current_user
        default_name = f"{u['surname']}_{u['name']}_{u['snils_digits']}.txt"
        safe_name = re.sub(r'[\\/:*?"<>|]', "", default_name).strip()

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Текстовые файлы", "*.txt"), ("Все файлы", "*.*")],
            initialfile=safe_name,
            title="Сохранить личный файл профиля",
        )
        if file_path:
            write_personal_file(u, target_path=file_path)
            messagebox.showinfo("Сохранено", f"Личный файл сохранён:\n{file_path}")


if __name__ == "__main__":
    app = LechilkaGPTApp()
    app.mainloop()