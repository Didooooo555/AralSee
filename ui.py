import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import numpy as np

from model import analyze_image

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")


ARAL_INFO = """
АРАЛ ТЕҢІЗІ ТУРАЛЫ

Арал теңізі – жер шарындағы ең ірі ішкіқұрлықтық тұзды су көздерінің бірі. 
1960 жылға дейін оның ауданы шамамен 68 000 км² болған. Кейін Сырдария мен Амудария 
өзендерінің суын шамадан тыс ирригацияға пайдалану салдарынан теңіз тартылып, экологиялық апат 
аймағына айналды. Нәтижесінде теңіз деңгейі күрт төмендеп, су тұздылығы артты, ал құрғаған теңіз түбінен жыл 
сайын тұзды шаң көтеріледі. Бұл құбылыс адам денсаулығына, әсіресе тыныс алу жүйесіне зиян келтіреді. Осыған 
байланысты жоба жасанды интеллект пен компьютерлік көру технологиясы арқылы құрғақ және қауіпті аймақтарды 
анықтап, сексеуіл отырғызуға қолайлы жерлерді көрсетуге бағытталған.
"""


class EcoApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Aral See")
        self.geometry("1400x850")
        self.minsize(1200, 760)

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(0, weight=1)

        self.left_panel = ctk.CTkFrame(self, corner_radius=18)
        self.left_panel.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")

        self.right_panel = ctk.CTkFrame(self, corner_radius=18)
        self.right_panel.grid(row=0, column=1, padx=(0, 15), pady=15, sticky="nsew")

        self.build_left_panel()
        self.build_right_panel()

        self.current_tk_image = None

    def build_left_panel(self):
        self.left_panel.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            self.left_panel,
            text="Aral See",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")

        subtitle = ctk.CTkLabel(
            self.left_panel,
            text="Экологиялық аймақтарды талдау жүйесі",
            font=ctk.CTkFont(size=16)
        )
        subtitle.grid(row=1, column=0, padx=20, pady=(0, 15), sticky="w")

        self.upload_btn = ctk.CTkButton(
            self.left_panel,
            text="Құрылғыдан сурет жүктеу",
            height=42,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.load_image
        )
        self.upload_btn.grid(row=2, column=0, padx=20, pady=(0, 15), sticky="ew")

        self.result_box = ctk.CTkTextbox(
            self.left_panel,
            width=420,
            height=250,
            font=ctk.CTkFont(size=15),
            corner_radius=14
        )
        self.result_box.grid(row=3, column=0, padx=20, pady=(0, 15), sticky="nsew")
        self.result_box.insert("1.0", "Нәтиже осы жерде көрсетіледі.\n")
        self.result_box.configure(state="disabled")

        info_label = ctk.CTkLabel(
            self.left_panel,
            text="Жоба туралы ақпарат",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        info_label.grid(row=4, column=0, padx=20, pady=(0, 10), sticky="w")

        self.info_box = ctk.CTkTextbox(
            self.left_panel,
            width=420,
            height=320,
            font=ctk.CTkFont(size=14),
            wrap="word",
            corner_radius=14
        )
        self.info_box.grid(row=5, column=0, padx=20, pady=(0, 20), sticky="nsew")
        self.info_box.insert("1.0", ARAL_INFO)
        self.info_box.configure(state="disabled")

        self.left_panel.grid_rowconfigure(5, weight=1)

    def build_right_panel(self):
        self.right_panel.grid_columnconfigure(0, weight=1)
        self.right_panel.grid_rowconfigure(1, weight=1)

        image_title = ctk.CTkLabel(
            self.right_panel,
            text="Талданған сурет",
            font=ctk.CTkFont(size=22, weight="bold")
        )
        image_title.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")

        self.image_label = ctk.CTkLabel(
            self.right_panel,
            text="Сурет жүктелгеннен кейін нәтиже осында көрсетіледі",
            font=ctk.CTkFont(size=18),
            fg_color="#f2f2f2",
            corner_radius=16
        )
        self.image_label.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="nsew")

    def set_result_text(self, text):
        self.result_box.configure(state="normal")
        self.result_box.delete("1.0", "end")
        self.result_box.insert("1.0", text)
        self.result_box.configure(state="disabled")

    def show_image(self, rgb_array):
        image = Image.fromarray(rgb_array)

        max_width = 820
        max_height = 700

        w, h = image.size
        scale = min(max_width / w, max_height / h, 1)
        new_size = (int(w * scale), int(h * scale))
        image = image.resize(new_size)

        self.current_tk_image = ImageTk.PhotoImage(image)
        self.image_label.configure(text="", image=self.current_tk_image, fg_color="transparent")

    def load_image(self):
        file_path = filedialog.askopenfilename(
            title="Суретті таңдаңыз",
            filetypes=[
                ("Сурет файлдары", "*.png *.jpg *.jpeg *.bmp"),
                ("Барлық файлдар", "*.*")
            ]
        )

        if not file_path:
            return

        try:
            result = analyze_image(file_path)

            text = (
                f"ТАЛДАУ НӘТИЖЕСІ\n\n"
                f"Көкжиек: {result['horizon']}\n"
                f"Ауа жағдайы: {result['air']}\n"
                f"Құрғақтық деңгейі: {result['dryness']}\n"
                f"Ашықтық деңгейі: {result['openness']}\n"
                f"Өсімдік отырғызуға ұсынылған аймақ саны: {result['marks']}\n"
                f"Жалпы қорытынды: {result['final']}\n"
            )

            self.set_result_text(text)
            self.show_image(result["image_rgb"])

        except Exception as e:
            messagebox.showerror("Қате", f"Талдау кезінде қате шықты:\n{e}")


if __name__ == "__main__":
    app = EcoApp()
    app.mainloop()