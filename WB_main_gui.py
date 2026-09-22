import customtkinter as ctk
from tkinter import filedialog, messagebox
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from WB_calculations import detect_lanes, get_lane_intensity_records, get_lane_pixels, load_tiff, rolling_ball_background, top_hat_filter
from WB_exported_pdf import export_json, export_pdf


class WBApp:
    def __init__(self, root):
        self.root = root
        self.root.title('Western Blot Densitometrie - v.1.0.0')
        self.root.geometry('1000x600')
        self.root.minsize(600, 300)

        ctk.set_appearance_mode('dark')
        ctk.set_default_color_theme('blue')

        self.image_data = {
            'target': {'img': None, 'analysis_img': None, 'analysis_bg': None, 'path': None, 'lanes': [], 'lane_pixels': [], 'lane_intensities': []},
            'reference': {'img': None, 'analysis_img': None, 'analysis_bg': None, 'path': None, 'lanes': [], 'lane_pixels': [], 'lane_intensities': []},
        }
        self.preview_kind = 'target'
        self.background_level = 0.15
        self.prominence_level = 0.02  # Standardwert für den Prominence-Slider
        self.min_lane_width = 0.005
        self.min_lane_height = 0.01

        self.main = ctk.CTkFrame(root, corner_radius=18)
        self.main.pack(fill='both', expand=True, padx=14, pady=14)

        self.title_label = ctk.CTkLabel(self.main, text='Western Blot Densitometry', font=ctk.CTkFont(size=20, weight='bold'))
        self.title_label.pack(pady=(16, 4))

        self.top_bar = ctk.CTkFrame(self.main, fg_color='transparent')
        self.top_bar.pack(fill='x', padx=16, pady=(0, 8))

        self.button_row = ctk.CTkFrame(self.top_bar, fg_color='transparent')
        self.button_row.pack(anchor='center')

        self.target_button = ctk.CTkButton(self.button_row, text='Open target gene', command=lambda: self.open_file('target'), width=150)
        self.target_button.pack(side='left', padx=(0, 10))

        self.reference_button = ctk.CTkButton(self.button_row, text='Open reference gene', command=lambda: self.open_file('reference'), width=150)
        self.reference_button.pack(side='left', padx=(0, 10))

        self.export_button = ctk.CTkButton(self.button_row, text='Export PDF', command=self.export_pdf, width=150)
        self.export_button.pack(side='left', padx=(0, 10))

        self.export_json_button = ctk.CTkButton(self.button_row, text='Export JSON', command=self.export_json, width=150)
        self.export_json_button.pack(side='left', padx=(0, 10))

        self.reprocess_button = ctk.CTkButton(
            self.button_row,
            text='Reprocess image',
            command=self.reprocess_image,
            width=150,
            state='disabled',
        )
        self.reprocess_button.pack(side='left')

        self.preview_controls = ctk.CTkFrame(self.main, fg_color='transparent')
        self.preview_controls.pack(fill='x', padx=16, pady=(0, 4))
        self.previous_button = ctk.CTkButton(self.preview_controls, text='<', command=lambda: self.change_preview(-1), width=42)
        self.previous_button.pack(side='left')
        self.preview_label = ctk.CTkLabel(self.preview_controls, text='Target gene')
        self.preview_label.pack(side='left', expand=True)
        self.next_button = ctk.CTkButton(self.preview_controls, text='>', command=lambda: self.change_preview(1), width=42)
        self.next_button.pack(side='right')

        # WICHTIG: Labels zuerst erstellen, damit sie beim Laden des Bildes direkt existieren
        self.result_label = ctk.CTkLabel(self.main, text='No image loaded', anchor='w')
        self.result_label.pack(fill='x', padx=16, pady=(0, 12))

        self.status_frame = ctk.CTkFrame(self.main, fg_color='transparent')
        self.status_frame.pack(fill='x', padx=16, pady=(0, 12))
        self.status_title = ctk.CTkLabel(self.status_frame, text='Ready', anchor='w')
        self.status_title.pack(fill='x')
        self.status_detail = ctk.CTkLabel(self.status_frame, text='Open a TIFF image to begin.', anchor='w', justify='left')
        self.status_detail.pack(fill='x')
        self.progress_bar = ctk.CTkProgressBar(self.status_frame, mode='determinate')
        self.progress_bar.set(0)
        self.progress_bar.pack(fill='x', pady=(6, 0))

        self.control_bar = ctk.CTkFrame(self.main, fg_color='transparent')
        self.control_bar.pack(fill='x', padx=16, pady=(0, 12))

        self.background_row = ctk.CTkFrame(self.control_bar, fg_color='transparent')
        self.background_row.pack(fill='x', pady=(0, 6))
        self.background_row.grid_columnconfigure(3, weight=1)

        self.bg_label = ctk.CTkLabel(self.background_row, text='Background level:', width=125, anchor='w')
        self.bg_label.grid(row=0, column=0, padx=(0, 8), sticky='w')

        self.background_slider = ctk.CTkSlider(
            self.background_row,
            from_=0,
            to=100,
            number_of_steps=10000,
            command=self.on_background_change,
            width=260,
        )
        self.background_slider.set(15)
        self.background_slider.grid(row=0, column=1, padx=(0, 12), sticky='w')

        self.background_value = ctk.CTkLabel(self.background_row, text='15.00%')
        self.background_value.grid(row=0, column=2, sticky='w')

        self.x_size_label = ctk.CTkLabel(self.background_row, text='Minimum lane X:', width=120, anchor='w')
        self.x_size_label.grid(row=0, column=4, padx=(12, 8), sticky='w')

        self.x_size_slider = ctk.CTkSlider(
            self.background_row,
            from_=0,
            to=10,
            number_of_steps=1000,
            command=self.on_x_size_change,
            width=180,
        )
        self.x_size_slider.set(0.5)
        self.x_size_slider.grid(row=0, column=5, padx=(0, 12), sticky='w')

        self.x_size_value = ctk.CTkLabel(self.background_row, text='0.50%')
        self.x_size_value.grid(row=0, column=6, sticky='w')

        self.prominence_row = ctk.CTkFrame(self.control_bar, fg_color='transparent')
        self.prominence_row.pack(fill='x')
        self.prominence_row.grid_columnconfigure(3, weight=1)

        self.prom_label = ctk.CTkLabel(self.prominence_row, text='Sensitivity:', width=125, anchor='w')
        self.prom_label.grid(row=0, column=0, padx=(0, 8), sticky='w')

        self.prominence_slider = ctk.CTkSlider(
            self.prominence_row,
            from_=0,
            to=10,
            number_of_steps=1000,
            command=self.on_prominence_change,
            width=260,
        )
        self.prominence_slider.set(2)
        self.prominence_slider.grid(row=0, column=1, padx=(0, 12), sticky='w')

        self.prominence_value = ctk.CTkLabel(self.prominence_row, text='2.00%')
        self.prominence_value.grid(row=0, column=2, sticky='w')

        self.y_size_label = ctk.CTkLabel(self.prominence_row, text='Minimum lane Y:', width=120, anchor='w')
        self.y_size_label.grid(row=0, column=4, padx=(12, 8), sticky='w')

        self.y_size_slider = ctk.CTkSlider(
            self.prominence_row,
            from_=0,
            to=10,
            number_of_steps=1000,
            command=self.on_y_size_change,
            width=180,
        )
        self.y_size_slider.set(1)
        self.y_size_slider.grid(row=0, column=5, padx=(0, 12), sticky='w')

        self.y_size_value = ctk.CTkLabel(self.prominence_row, text='1.00%')
        self.y_size_value.grid(row=0, column=6, sticky='w')

        self.preview_frame = ctk.CTkFrame(self.main)

        self.fig, self.ax = plt.subplots(figsize=(8, 5), dpi=120)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.preview_frame)
        self.canvas.get_tk_widget().pack(fill='both', expand=True)

    def on_background_change(self, value):
        self.background_level = float(value) / 100.0
        self.background_value.configure(text=f'{float(value):.2f}%')
        for kind, data in self.image_data.items():
            if data['img'] is not None:
                self.process_image(kind)
        self.show_preview()

    def on_prominence_change(self, value):
        self.prominence_level = float(value) / 100.0
        self.prominence_value.configure(text=f'{self.prominence_level:.2%}')
        for kind, data in self.image_data.items():
            if data['img'] is not None:
                self.process_image(kind)
        self.show_preview()

    def on_x_size_change(self, value):
        self.min_lane_width = float(value) / 100.0
        self.x_size_value.configure(text=f'{float(value):.2f}%')
        for kind, data in self.image_data.items():
            if data['img'] is not None:
                self.process_image(kind)
        self.show_preview()

    def on_y_size_change(self, value):
        self.min_lane_height = float(value) / 100.0
        self.y_size_value.configure(text=f'{float(value):.2f}%')
        for kind, data in self.image_data.items():
            if data['img'] is not None:
                self.process_image(kind)
        self.show_preview()

    def open_file(self, kind='target'):
        path = filedialog.askopenfilename(filetypes=[('TIFF files', '*.tif;*.tiff'), ('All files', '*.*')])
        if not path:
            return
        self.set_processing_status(
            'Loading image',
            'Reading TIFF data...\nPreparing the background correction...',
            0.1,
        )
        try:
            img = load_tiff(path)
            self.set_processing_status(
                'Loading image',
                'TIFF data loaded.\nCalculating background correction...',
                0.45,
            )
        except Exception as exc:
            messagebox.showerror('Error', f'Failed to load image: {exc}')
            self.result_label.configure(text='No image loaded')
            self.set_processing_status('Ready', 'Open a TIFF image to begin.', 0)
            return
            
        data = self.image_data[kind]
        data['img'] = img
        data['analysis_img'] = img
        data['analysis_bg'] = rolling_ball_background(img, radius=30)
        data['path'] = path
        self.preview_kind = kind
        self.reprocess_button.configure(state='normal')
        self.root.geometry('1100x780')
        self.set_processing_status(
            'Analyzing image',
            'Detecting lanes with current settings...\nRendering the preview...',
            0.75,
        )
        self.process_image(kind)
        self.show_preview()
        self.set_processing_status(
            'Image loaded',
            f'{kind.title()} gene analysis complete.\n{len(data["lanes"])} lanes detected.',
            1,
        )

    def reprocess_image(self):
        loaded = [kind for kind, data in self.image_data.items() if data['img'] is not None]
        if not loaded:
            return

        self.set_processing_status(
            'Reprocessing image',
            'Applying the top-hat filter...\nThis can take a moment for large TIFF files.',
            0.2,
        )
        try:
            for kind in loaded:
                data = self.image_data[kind]
                data['analysis_img'] = top_hat_filter(data['img'], radius=15)
                data['analysis_bg'] = rolling_ball_background(data['analysis_img'], radius=30)
        except Exception as exc:
            messagebox.showerror('Error', f'Failed to pre-process image: {exc}')
            self.set_processing_status('Image loaded', 'Reprocessing failed.', 0)
            return

        self.set_processing_status(
            'Reprocessing image',
            'Detecting lanes with the processed image...\nRendering the preview...',
            0.8,
        )
        for kind in loaded:
            self.process_image(kind)
        self.show_preview()
        self.set_processing_status(
            'Reprocessing complete',
            f'Processed images analyzed.\n{sum(len(self.image_data[kind]["lanes"]) for kind in loaded)} lanes detected.',
            1,
        )

    def set_processing_status(self, title, detail, progress):
        self.status_title.configure(text=title)
        self.status_detail.configure(text=detail)
        self.progress_bar.set(progress)
        self.root.update_idletasks()

    def process_image(self, kind):
        data = self.image_data[kind]
        if data['img'] is None:
            return

        lanes, _, _ = detect_lanes(
            data['analysis_img'],
            background_level=self.background_level,
            prominence=self.prominence_level,
            min_lane_width=data['analysis_img'].shape[1] * self.min_lane_width,
            min_lane_height=data['analysis_img'].shape[0] * self.min_lane_height,
            precomputed_bg=data['analysis_bg']
        )
        data['lanes'] = lanes
        data['lane_pixels'] = get_lane_pixels(
            data['analysis_img'],
            lanes=lanes,
            background_level=self.background_level,
            precomputed_bg=data['analysis_bg'],
        )
        data['lane_intensities'] = get_lane_intensity_records(
            data['analysis_img'],
            lanes,
            data['lane_pixels'],
            precomputed_bg=data['analysis_bg'],
        )

    def show_preview(self):
        data = self.image_data[self.preview_kind]
        if data['img'] is None:
            return

        count = len(data['lanes'])
        self.preview_label.configure(text=f'{self.preview_kind.title()} gene')
        self.result_label.configure(text=f'{count} lanes detected · cutoff {self.background_level:.2f} · sens {self.prominence_level:.3f}')

        if not self.preview_frame.winfo_ismapped():
            self.preview_frame.pack(fill='both', expand=True, padx=16, pady=(0, 16))

        self.ax.clear()
        self.ax.imshow(data['img'], cmap='gray', aspect='auto')
        if len(data['lane_pixels']) > 0:
            self.ax.scatter(data['lane_pixels'][:, 1], data['lane_pixels'][:, 0], s=4, color='red', alpha=0.5)
        self.ax.set_title(f'{self.preview_kind.title()} gene preview · {count} lanes')
        self.ax.axis('off')
        self.fig.tight_layout()
        self.canvas.draw()

    def change_preview(self, direction):
        kinds = ['target', 'reference']
        self.preview_kind = kinds[(kinds.index(self.preview_kind) + direction) % len(kinds)]
        self.show_preview()

    def export_pdf(self):
        if any(data['img'] is None for data in self.image_data.values()):
            messagebox.showinfo('Images missing', 'Open both the target and reference gene TIFF images first.')
            return
        if len(self.image_data['target']['lanes']) != len(self.image_data['reference']['lanes']):
            messagebox.showwarning(
                'Lane count mismatch',
                'The target and reference images must have the same number of lanes before exporting the PDF.',
            )
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension='.pdf',
            filetypes=[('PDF', '*.pdf')],
        )
        if not file_path:
            return

        try:
            export_pdf(
                file_path,
                target=self.image_data['target'],
                reference=self.image_data['reference'],
                background_level=self.background_level,
                sensitivity=self.prominence_level,
                min_lane_width=self.min_lane_width,
                min_lane_height=self.min_lane_height,
            )
            messagebox.showinfo('Saved', f'PDF saved to {file_path}')
        except Exception as exc:
            messagebox.showerror('Error', f'Failed to save PDF: {exc}')
        finally:
            plt.close('all')

    def export_json(self):
        if any(data['img'] is None for data in self.image_data.values()):
            messagebox.showinfo('Images missing', 'Open both the target and reference gene TIFF images first.')
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension='.json',
            filetypes=[('JSON', '*.json')],
        )
        if not file_path:
            return

        try:
            export_json(
                file_path,
                target=self.image_data['target'],
                reference=self.image_data['reference'],
                background_level=self.background_level,
                sensitivity=self.prominence_level,
                min_lane_width=self.min_lane_width,
                min_lane_height=self.min_lane_height,
            )
            messagebox.showinfo('Saved', f'JSON saved to {file_path}')
        except Exception as exc:
            messagebox.showerror('Error', f'Failed to save JSON: {exc}')


def main():
    root = ctk.CTk()
    app = WBApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()