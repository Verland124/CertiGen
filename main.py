
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageDraw, ImageFont
import pandas as pd
from pathlib import Path
from datetime import datetime
import re
import sys


# =====================================================
# 1. НАСТРОЙКИ ПРИЛОЖЕНИЯ
# =====================================================

APP_TITLE = "Генератор сертификатов"

CANVAS_WIDTH = 900
CANVAS_HEIGHT = 650

FIELDS = ["ФИО", "Класс", "Дата"]

# Размер шрифта для текста на сертификате
DEFAULT_FONT_SIZE = 36

# Цвет текста
TEXT_COLOR = "#000000"


# =====================================================
# 2. ПОИСК ШРИФТА С ПОДДЕРЖКОЙ КИРИЛЛИЦЫ
# =====================================================

def get_font(size):
    """Находит подходящий шрифт с поддержкой кириллицы."""

    if sys.platform == "win32":
        candidates = [
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/times.ttf"
        ]

    elif sys.platform == "darwin":
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Supplemental/Times New Roman.ttf"
        ]

    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"
        ]

    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)

    # Резервный шрифт
    return ImageFont.load_default()


# =====================================================
# 3. ГЛАВНЫЙ КЛАСС ПРИЛОЖЕНИЯ
# =====================================================

class CertificateGenerator:

    def __init__(self, root):

        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1250x750")
        self.root.minsize(1050, 650)

        # Исходное изображение
        self.original_image = None

        # Изображение для отображения на Canvas
        self.preview_image = None
        self.photo_image = None

        # Масштаб и смещение изображения на холсте
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0

        # Координаты полей в оригинальном изображении
        self.positions = {}

        # Данные учеников
        self.students = None

        # Путь к шаблону
        self.template_path = None

        # Переменная выбранного поля
        self.selected_field = tk.StringVar(value="ФИО")

        # Размер шрифта
        self.font_size = tk.IntVar(value=DEFAULT_FONT_SIZE)

        # Создание интерфейса
        self.create_interface()


    # =================================================
    # 4. СОЗДАНИЕ ИНТЕРФЕЙСА
    # =================================================

    def create_interface(self):

        # Главный контейнер
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Левая панель управления
        control_frame = tk.Frame(
            main_frame,
            width=280,
            bg="#f0f0f0",
            relief="groove",
            bd=1
        )

        control_frame.pack(side="left", fill="y", padx=(0, 10))
        control_frame.pack_propagate(False)

        # Правая панель с изображением
        preview_frame = tk.Frame(main_frame, bg="#dddddd")
        preview_frame.pack(side="right", fill="both", expand=True)

        # Заголовок
        tk.Label(
            control_frame,
            text="ГЕНЕРАТОР\nСЕРТИФИКАТОВ",
            font=("Arial", 16, "bold"),
            bg="#f0f0f0"
        ).pack(pady=20)

        # Загрузка шаблона
        ttk.Button(
            control_frame,
            text="Загрузить шаблон",
            command=self.load_template
        ).pack(fill="x", padx=15, pady=7)

        # Загрузка Excel
        ttk.Button(
            control_frame,
            text="Загрузить Excel",
            command=self.load_excel
        ).pack(fill="x", padx=15, pady=7)

        # Разделитель
        ttk.Separator(
            control_frame,
            orient="horizontal"
        ).pack(fill="x", padx=15, pady=15)

        # Выбор поля
        tk.Label(
            control_frame,
            text="Выберите поле для размещения:",
            bg="#f0f0f0",
            font=("Arial", 10, "bold")
        ).pack(anchor="w", padx=15)

        self.field_combo = ttk.Combobox(
            control_frame,
            textvariable=self.selected_field,
            values=FIELDS,
            state="readonly"
        )

        self.field_combo.pack(fill="x", padx=15, pady=7)

        # Подсказка
        tk.Label(
            control_frame,
            text="Выберите поле и кликните\nпо нужному месту на шаблоне.",
            bg="#f0f0f0",
            justify="left",
            fg="#555555"
        ).pack(anchor="w", padx=15, pady=5)

        # Информация о координатах
        tk.Label(
            control_frame,
            text="Установленные координаты:",
            bg="#f0f0f0",
            font=("Arial", 10, "bold")
        ).pack(anchor="w", padx=15, pady=(15, 5))

        self.positions_label = tk.Label(
            control_frame,
            text="Пока нет координат",
            bg="#f0f0f0",
            justify="left",
            anchor="w"
        )

        self.positions_label.pack(fill="x", padx=15)

        # Удаление координат
        ttk.Button(
            control_frame,
            text="Сбросить координаты",
            command=self.reset_positions
        ).pack(fill="x", padx=15, pady=10)

        ttk.Separator(
            control_frame,
            orient="horizontal"
        ).pack(fill="x", padx=15, pady=10)

        # Размер шрифта
        tk.Label(
            control_frame,
            text="Размер шрифта:",
            bg="#f0f0f0",
            font=("Arial", 10, "bold")
        ).pack(anchor="w", padx=15)

        tk.Spinbox(
            control_frame,
            from_=10,
            to=150,
            textvariable=self.font_size,
            width=10
        ).pack(anchor="w", padx=15, pady=7)

        # Генерация
        ttk.Button(
            control_frame,
            text="СГЕНЕРИРОВАТЬ",
            command=self.generate_certificates
        ).pack(fill="x", padx=15, pady=(25, 10))

        # Статус
        self.status_label = tk.Label(
            control_frame,
            text="Готово к работе",
            bg="#f0f0f0",
            fg="green",
            wraplength=240
        )

        self.status_label.pack(pady=10, padx=10)

        # Canvas
        self.canvas = tk.Canvas(
            preview_frame,
            width=CANVAS_WIDTH,
            height=CANVAS_HEIGHT,
            bg="white",
            cursor="cross"
        )

        self.canvas.pack(fill="both", expand=True, padx=5, pady=5)

        # Обработка кликов
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        self.canvas.create_text(
            CANVAS_WIDTH // 2,
            CANVAS_HEIGHT // 2,
            text="Загрузите изображение сертификата",
            font=("Arial", 18),
            fill="gray"
        )


    # =================================================
    # 5. ЗАГРУЗКА ШАБЛОНА
    # =================================================

    def load_template(self):

        path = filedialog.askopenfilename(
            title="Выберите шаблон сертификата",
            filetypes=[
                ("Изображения", "*.png *.jpg *.jpeg"),
                ("Все файлы", "*.*")
            ]
        )

        if not path:
            return

        try:
            image = Image.open(path).convert("RGB")

            self.original_image = image
            self.template_path = path

            self.positions.clear()

            self.display_template()
            self.update_positions_label()

            self.status_label.config(
                text=f"Шаблон загружен: {Path(path).name}",
                fg="green"
            )

        except Exception as e:
            messagebox.showerror(
                "Ошибка",
                f"Не удалось загрузить изображение:\n{e}"
            )


    # =================================================
    # 6. ОТОБРАЖЕНИЕ И МАСШТАБИРОВАНИЕ ИЗОБРАЖЕНИЯ
    # =================================================

    def display_template(self):

        if self.original_image is None:
            return

        # Получаем текущие размеры Canvas
        self.root.update_idletasks()

        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        if canvas_width <= 1 or canvas_height <= 1:
            return

        image_width, image_height = self.original_image.size

        # Масштабирование с сохранением пропорций
        self.scale = min(
            canvas_width / image_width,
            canvas_height / image_height
        )

        new_width = max(1, int(image_width * self.scale))
        new_height = max(1, int(image_height * self.scale))

        self.preview_image = self.original_image.resize(
            (new_width, new_height),
            Image.Resampling.LANCZOS
        )

        # Центрирование изображения
        self.offset_x = (canvas_width - new_width) // 2
        self.offset_y = (canvas_height - new_height) // 2

        self.photo_image = ImageTk.PhotoImage(self.preview_image)

        self.canvas.delete("all")

        self.canvas.create_image(
            self.offset_x,
            self.offset_y,
            anchor="nw",
            image=self.photo_image
        )

        self.draw_markers()


    # =================================================
    # 7. ОБРАБОТКА КЛИКОВ МЫШИ
    # =================================================

    def on_canvas_click(self, event):

        if self.original_image is None:
            messagebox.showwarning(
                "Внимание",
                "Сначала загрузите шаблон!"
            )
            return

        # Координаты клика на Canvas
        canvas_x = event.x
        canvas_y = event.y

        # Перевод координат Canvas в координаты оригинала
        image_x = round((canvas_x - self.offset_x) / self.scale)
        image_y = round((canvas_y - self.offset_y) / self.scale)

        image_width, image_height = self.original_image.size

        # Проверяем, что клик был внутри изображения
        if not (
            0 <= image_x < image_width
            and 0 <= image_y < image_height
        ):
            return

        # Назначаем координаты выбранному полю
        field = self.selected_field.get()

        self.positions[field] = (image_x, image_y)

        self.draw_markers()
        self.update_positions_label()

        self.status_label.config(
            text=f"Поле «{field}» установлено",
            fg="green"
        )


    # =================================================
    # 8. ОТОБРАЖЕНИЕ МАРКЕРОВ
    # =================================================

    def draw_markers(self):

        if self.original_image is None:
            return

        # Удаляем предыдущие маркеры
        self.canvas.delete("marker")

        for field, (x, y) in self.positions.items():

            # Перевод координат изображения в координаты Canvas
            canvas_x = self.offset_x + x * self.scale
            canvas_y = self.offset_y + y * self.scale

            radius = 7

            # Красный кружок
            self.canvas.create_oval(
                canvas_x - radius,
                canvas_y - radius,
                canvas_x + radius,
                canvas_y + radius,
                fill="red",
                outline="white",
                width=2,
                tags="marker"
            )

            # Название поля
            self.canvas.create_text(
                canvas_x + 12,
                canvas_y - 12,
                text=field,
                fill="red",
                anchor="sw",
                font=("Arial", 10, "bold"),
                tags="marker"
            )


    # =================================================
    # 9. ОБНОВЛЕНИЕ СПИСКА КООРДИНАТ
    # =================================================

    def update_positions_label(self):

        if not self.positions:
            text = "Пока нет координат"

        else:
            lines = []

            for field, (x, y) in self.positions.items():
                lines.append(
                    f"{field}: X={x}, Y={y}"
                )

            text = "\n".join(lines)

        self.positions_label.config(text=text)


    # =================================================
    # 10. СБРОС КООРДИНАТ
    # =================================================

    def reset_positions(self):

        self.positions.clear()

        self.draw_markers()
        self.update_positions_label()

        self.status_label.config(
            text="Координаты сброшены",
            fg="blue"
        )


    # =================================================
    # 11. ЗАГРУЗКА EXCEL
    # =================================================

    def load_excel(self):

        path = filedialog.askopenfilename(
            title="Выберите Excel-файл",
            filetypes=[
                ("Excel", "*.xlsx"),
                ("Все файлы", "*.*")
            ]
        )

        if not path:
            return

        try:
            df = pd.read_excel(
                path,
                engine="openpyxl",
                dtype=str,
                keep_default_na=False
            )

            # Убираем лишние пробелы в названиях столбцов
            df.columns = [
                str(column).strip()
                for column in df.columns
            ]

            required_columns = [
                "Фамилия",
                "Имя",
                "Класс"
            ]

            missing = [
                column
                for column in required_columns
                if column not in df.columns
            ]

            if missing:
                messagebox.showerror(
                    "Ошибка Excel",
                    "Не найдены столбцы:\n"
                    + ", ".join(missing)
                )
                return

            # Убираем строки без фамилии или имени
            df = df[
                (df["Фамилия"].str.strip() != "")
                & (df["Имя"].str.strip() != "")
            ].copy()

            if df.empty:
                messagebox.showwarning(
                    "Внимание",
                    "В таблице нет учеников с заполненными именами."
                )
                return

            self.students = df

            self.status_label.config(
                text=f"Загружено учеников: {len(df)}",
                fg="green"
            )

            messagebox.showinfo(
                "Успешно",
                f"Загружено учеников: {len(df)}"
            )

        except Exception as e:
            messagebox.showerror(
                "Ошибка Excel",
                f"Не удалось прочитать файл:\n{e}"
            )


    # =================================================
    # 12. ПОДГОТОВКА ТЕКСТА ДЛЯ КАЖДОГО ПОЛЯ
    # =================================================

    def get_student_values(self, student):

        full_name = (
            f"{student['Фамилия'].strip()} "
            f"{student['Имя'].strip()}"
        )

        return {
            "ФИО": full_name,
            "Класс": student["Класс"].strip(),
            "Дата": datetime.now().strftime("%d.%m.%Y")
        }


    # =================================================
    # 13. СОЗДАНИЕ ОДНОГО СЕРТИФИКАТА
    # =================================================

    def create_certificate(self, student, output_path):

        # Копируем оригинальный шаблон
        image = self.original_image.copy()

        draw = ImageDraw.Draw(image)

        # Получаем данные ученика
        values = self.get_student_values(student)

        # Загружаем шрифт
        font = get_font(self.font_size.get())

        # Размещаем текст в указанных координатах
        for field, (x, y) in self.positions.items():

            text = values.get(field, "")

            if not text:
                continue

            # Выравнивание текста по центру
            draw.text(
                (x, y),
                text,
                font=font,
                fill=TEXT_COLOR,
                anchor="mm"
            )

        # Сохраняем сертификат
        image.save(output_path, format="PNG")


    # =================================================
    # 14. ОЧИСТКА ИМЕНИ ФАЙЛА
    # =================================================

    def safe_filename(self, name):

        # Удаляем запрещённые символы в именах файлов
        name = re.sub(
            r'[\\/*?:"<>|]',
            "_",
            name
        )

        return name.strip(" .") or "Ученик"


    # =================================================
    # 15. МАССОВАЯ ГЕНЕРАЦИЯ СЕРТИФИКАТОВ
    # =================================================

    def generate_certificates(self):

        # Проверяем шаблон
        if self.original_image is None:
            messagebox.showwarning(
                "Внимание",
                "Сначала загрузите шаблон сертификата!"
            )
            return

        # Проверяем Excel
        if self.students is None or self.students.empty:
            messagebox.showwarning(
                "Внимание",
                "Сначала загрузите список учеников из Excel!"
            )
            return

        # Проверяем координаты
        if "ФИО" not in self.positions:
            messagebox.showwarning(
                "Внимание",
                "Укажите место для ФИО на шаблоне!"
            )
            return

        if "Класс" not in self.positions:
            messagebox.showwarning(
                "Внимание",
                "Укажите место для класса на шаблоне!"
            )
            return

        # Проверяем размер шрифта
        try:
            size = self.font_size.get()
            if not 10 <= size <= 150:
                raise ValueError
        except (ValueError, tk.TclError):
            messagebox.showerror(
                "Ошибка",
                "Размер шрифта должен быть от 10 до 150."
            )
            return

        # Папка для результатов рядом со скриптом
        output_dir = Path(__file__).resolve().parent / "result"
        output_dir.mkdir(parents=True, exist_ok=True)

        try:
            total = len(self.students)

            for index, (_, student) in enumerate(
                self.students.iterrows(),
                start=1
            ):

                surname = student["Фамилия"].strip()
                first_name = student["Имя"].strip()

                filename = self.safe_filename(
                    f"Сертификат_{surname}_{first_name}"
                )

                output_path = output_dir / f"{filename}.png"

                # Не перезаписываем существующие файлы
                counter = 2

                while output_path.exists():
                    output_path = output_dir / (
                        f"{filename}_{counter}.png"
                    )
                    counter += 1

                # Создаём сертификат
                self.create_certificate(
                    student,
                    output_path
                )

                self.status_label.config(
                    text=f"Создано: {index} из {total}",
                    fg="blue"
                )

                self.root.update_idletasks()

            self.status_label.config(
                text=f"Готово! Создано сертификатов: {total}",
                fg="green"
            )

            messagebox.showinfo(
                "Генерация завершена",
                f"Успешно создано сертификатов: {total}\n\n"
                f"Папка сохранения:\n{output_dir}"
            )

        except Exception as e:

            messagebox.showerror(
                "Ошибка генерации",
                f"Не удалось создать сертификаты:\n{e}"
            )


# =====================================================
# 16. ЗАПУСК ПРИЛОЖЕНИЯ
# =====================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = CertificateGenerator(root)

    root.mainloop()
