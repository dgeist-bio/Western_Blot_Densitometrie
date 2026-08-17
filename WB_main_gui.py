import customtkinter as ctk
from tkinter import filedialog, messagebox
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from WB_calculations import detect_lanes, get_lane_pixels, load_tiff, rolling_ball_background


class WBApp:
    def __init__(self, root):
        self.root = root
        self.root.title('Western Blot Densitometrie - v.0.1.0')
        self.root.geometry('1100x780')
        self.root.minsize(600, 400)

        ctk.set_appearance_mode('dark')
        ctk.set_default_color_theme('blue')

        self.img = None
        self.precomputed_bg = None
        self.path = None
        self.lanes = []
        self.lane_pixels = []
        self.background_level = 0.15
        self.prominence_level = 0.02  # Standardwert für den Prominence-Slider

        self.main = ctk.CTkFrame(root, corner_radius=18)
        self.main.pack(fill='both', expand=True, padx=14, pady=14)

        self.top_bar = ctk.CTkFrame(self.main, fg_color='transparent')
        self.top_bar.pack(fill='x', padx=16, pady=(16, 8))

        self.open_button = ctk.CTkButton(self.top_bar, text='Open .tiff', command=self.open_file, width=150)
        self.open_button.pack(side='left', padx=(0, 10))

        self.export_button = ctk.CTkButton(self.top_bar, text='Export PDF', command=self.export_pdf, width=150)
        self.export_button.pack(side='left', padx=(0, 10))

        # WICHTIG: Labels zuerst erstellen, damit sie beim Laden des Bildes direkt existieren
        self.result_label = ctk.CTkLabel(self.main, text='No image loaded', anchor='w')
        self.result_label.pack(fill='x', padx=16, pady=(0, 12))

        self.control_bar = ctk.CTkFrame(self.main, fg_color='transparent')
        self.control_bar.pack(fill='x', padx=16, pady=(0, 12))

        self.bg_label = ctk.CTkLabel(self.control_bar, text='Background level:')
        self.bg_label.pack(side='left', padx=(0, 8))

        self.background_slider = ctk.CTkSlider(
            self.control_bar,
            from_=0,
            to=100,
            number_of_steps=100,
            command=self.on_background_change,
            width=260,
        )
        self.background_slider.set(15)
        self.background_slider.pack(side='left')

        self.background_value = ctk.CTkLabel(self.control_bar, text='15%')
        self.background_value.pack(side='left', padx=(12, 0))

        self.prom_label = ctk.CTkLabel(self.control_bar, text='Sensitivität:')
        self.prom_label.pack(side='left', padx=(20, 8))

        self.prominence_slider = ctk.CTkSlider(
            self.control_bar,
            from_=0,
            to=10,
            number_of_steps=100,
            command=self.on_prominence_change,
            width=200,
        )
        self.prominence_slider.set(2)
        self.prominence_slider.pack(side='left')

        self.preview_frame = ctk.CTkFrame(self.main)
        self.preview_frame.pack(fill='both', expand=True, padx=16, pady=(0, 16))

        self.fig, self.ax = plt.subplots(figsize=(8, 5), dpi=120)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.preview_frame)
        self.canvas.get_tk_widget().pack(fill='both', expand=True)

    def on_background_change(self, value):
        self.background_level = float(value) / 100.0
        self.background_value.configure(text=f'{int(value)}%')
        if self.img is not None:
            self.process_and_show()

    def on_prominence_change(self, value):
        self.prominence_level = float(value) / 100.0
        if self.img is not None:
            self.process_and_show()

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[('TIFF files', '*.tif;*.tiff'), ('All files', '*.*')])
        if not path:
            return
        try:
            img = load_tiff(path)
            self.result_label.configure(text='Calculating background... please wait.')
            self.root.update()
            
            # Den Rolling-Ball-Filter einmalig berechnen
            self.precomputed_bg = rolling_ball_background(img, radius=30)
            
        except Exception as exc:
            messagebox.showerror('Error', f'Failed to load image: {exc}')
            self.result_label.configure(text='No image loaded')
            return
            
        self.img = img
        self.path = path
        self.process_and_show()

    def process_and_show(self):
        if self.img is None:
            return

        lanes, _, _ = detect_lanes(
            self.img,
            background_level=self.background_level,
            prominence=self.prominence_level,
            precomputed_bg=self.precomputed_bg
        )
        self.lanes = lanes
        self.lane_pixels = get_lane_pixels(self.img, lanes=self.lanes)

        count = len(lanes)
        self.result_label.configure(text=f'{count} lanes detected · cutoff {self.background_level:.2f} · sens {self.prominence_level:.3f}')

        self.ax.clear()
        self.ax.imshow(self.img, cmap='gray', aspect='auto')
        for _, _, center in self.lanes:
            self.ax.axvline(center, color='red', linewidth=1.5)
        if len(self.lane_pixels) > 0:
            self.ax.scatter(self.lane_pixels[:, 1], self.lane_pixels[:, 0], s=4, color='red', alpha=0.5)
        self.ax.set_title(f'Western blot preview · {count} lanes')
        self.ax.axis('off')
        self.fig.tight_layout()
        self.canvas.draw()

    def export_pdf(self):
        if self.img is None:
            messagebox.showinfo('No Image', 'Open a TIFF image first.')
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension='.pdf',
            filetypes=[('PDF', '*.pdf')],
        )
        if not file_path:
            return

        try:
            with PdfPages(file_path) as pdf:
                fig_main = plt.figure(figsize=(8.27, 11.69))
                fig_main.suptitle(f'Western blot analysis\nFile: {self.path}\nDetected lanes: {len(self.lanes)}', y=0.98, fontsize=10)
                ax_main = fig_main.add_subplot(111)
                ax_main.imshow(self.img, cmap='gray', aspect='auto')
                for _, _, center in self.lanes:
                    ax_main.axvline(center, color='red', linewidth=1.5)
                ax_main.set_title('Detected lanes', fontsize=10)
                ax_main.axis('off')
                fig_main.tight_layout(rect=[0, 0, 1, 0.95])
                pdf.savefig(fig_main, dpi=300)
                plt.close(fig_main)

                fig_points = plt.figure(figsize=(8.27, 11.69))
                fig_points.suptitle(f'Detected points / pixels\nFile: {self.path}', y=0.98, fontsize=10)
                ax_points = fig_points.add_subplot(111)
                ax_points.imshow(self.img, cmap='gray', aspect='auto')
                if len(self.lane_pixels) > 0:
                    ax_points.scatter(self.lane_pixels[:, 1], self.lane_pixels[:, 0], s=8, color='red', alpha=0.8)
                ax_points.set_title('Red-marked detection points', fontsize=10)
                ax_points.axis('off')
                fig_points.tight_layout(rect=[0, 0, 1, 0.95])
                pdf.savefig(fig_points, dpi=300)
                plt.close(fig_points)

            messagebox.showinfo('Saved', f'PDF saved to {file_path}')
        except Exception as exc:
            messagebox.showerror('Error', f'Failed to save PDF: {exc}')
        finally:
            plt.close('all')


def main():
    root = ctk.CTk()
    app = WBApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()