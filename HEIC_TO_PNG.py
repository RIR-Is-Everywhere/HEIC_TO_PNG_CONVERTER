import os
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image
import pillow_heif

class HeicConverterApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Window Setup ---
        self.title("HEIC Converter")
        self.geometry("550x450")
        ctk.set_appearance_mode("System")  # Can be "System", "Dark", "Light"
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # --- State Variables ---
        self.input_paths = []
        self.output_folder = ""
        
        # Register the HEIF opener with Pillow
        pillow_heif.register_heif_opener()

        # --- UI Widgets ---

        # 1. Title
        self.title_label = ctk.CTkLabel(self, text="HEIC to PNG/JPG Converter", font=ctk.CTkFont(size=20, weight="bold"))
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")

        # 2. Input Selection Frame
        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.input_frame.grid_columnconfigure(0, weight=1)
        
        self.select_files_button = ctk.CTkButton(self.input_frame, text="Select HEIC File(s)", command=self.select_files)
        self.select_files_button.grid(row=0, column=0, padx=10, pady=10)

        self.select_folder_button = ctk.CTkButton(self.input_frame, text="Select Folder with HEIC Files", command=self.select_folder)
        self.select_folder_button.grid(row=0, column=1, padx=10, pady=10)

        self.input_path_label = ctk.CTkLabel(self, text="No files selected", text_color="gray", wraplength=500)
        self.input_path_label.grid(row=2, column=0, padx=20, pady=(0, 10))
        
        # 3. Output & Options Frame
        self.output_frame = ctk.CTkFrame(self)
        self.output_frame.grid(row=3, column=0, padx=20, pady=10, sticky="nsew")
        self.output_frame.grid_columnconfigure(0, weight=1)

        self.output_label = ctk.CTkLabel(self.output_frame, text="Output Options", font=ctk.CTkFont(size=14))
        self.output_label.grid(row=0, column=0, columnspan=2, padx=10, pady=(10,0))
        
        self.format_label = ctk.CTkLabel(self.output_frame, text="Convert to:")
        self.format_label.grid(row=1, column=0, padx=(20, 5), pady=10, sticky="w")
        self.format_var = ctk.StringVar(value="PNG")
        self.format_menu = ctk.CTkSegmentedButton(self.output_frame, values=["PNG", "JPG"], variable=self.format_var)
        self.format_menu.grid(row=1, column=1, padx=(5, 20), pady=10, sticky="e")

        self.output_folder_button = ctk.CTkButton(self.output_frame, text="Choose Output Folder", command=self.select_output_folder)
        self.output_folder_button.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="ew")
        
        self.output_path_label = ctk.CTkLabel(self.output_frame, text="Output will be saved in the input folder", text_color="gray", wraplength=500)
        self.output_path_label.grid(row=3, column=0, columnspan=2, padx=20, pady=(0, 10))

        # 4. Action Buttons & Progress
        self.convert_button = ctk.CTkButton(self, text="Convert", height=40, font=ctk.CTkFont(size=16), command=self.start_conversion_thread)
        self.convert_button.grid(row=4, column=0, padx=20, pady=10, sticky="ew")

        self.progressbar = ctk.CTkProgressBar(self)
        self.progressbar.set(0)
        self.progressbar.grid(row=5, column=0, padx=20, pady=(0, 20), sticky="ew")
        
    def select_files(self):
        self.input_paths = filedialog.askopenfilenames(
            title="Select HEIC files",
            filetypes=[("HEIC files", "*.heic")]
        )
        if self.input_paths:
            self.input_path_label.configure(text=f"{len(self.input_paths)} file(s) selected")

    def select_folder(self):
        folder_path = filedialog.askdirectory(title="Select folder containing HEIC files")
        if folder_path:
            self.input_paths = [os.path.join(folder_path, f) for f in os.listdir(folder_path) if f.lower().endswith('.heic')]
            self.input_path_label.configure(text=f"Selected folder: {os.path.basename(folder_path)} ({len(self.input_paths)} files found)")

    def select_output_folder(self):
        self.output_folder = filedialog.askdirectory(title="Select Output Folder")
        if self.output_folder:
            self.output_path_label.configure(text=f"Output Folder: {self.output_folder}")

    def start_conversion_thread(self):
        if not self.input_paths:
            messagebox.showerror("Error", "No input files or folder selected.")
            return

        # Set a default output folder if none is chosen
        if not self.output_folder:
            # Use the directory of the first file or the selected folder
            base_dir = os.path.dirname(self.input_paths[0])
            self.output_folder = os.path.join(base_dir, "converted")
            self.output_path_label.configure(text=f"Default Output: {self.output_folder}")
        
        # Run conversion in a separate thread to not freeze the GUI
        conversion_thread = threading.Thread(target=self.run_conversion)
        conversion_thread.start()

    def run_conversion(self):
        self.convert_button.configure(state="disabled", text="Converting...")
        self.progressbar.set(0)
        
        output_format = self.format_var.get().lower()
        os.makedirs(self.output_folder, exist_ok=True)
        
        total_files = len(self.input_paths)
        for i, file_path in enumerate(self.input_paths):
            try:
                filename = os.path.basename(file_path)
                base_filename = os.path.splitext(filename)[0]
                output_path = os.path.join(self.output_folder, f"{base_filename}.{output_format}")
                
                # Update status in the GUI
                self.input_path_label.configure(text=f"Converting: {filename}...")

                # Open and save logic
                heif_file = pillow_heif.read_heif(file_path)
                image = Image.frombytes(heif_file.mode, heif_file.size, heif_file.data, "raw")

                if output_format == 'jpg':
                    if image.mode != "RGB":
                        image = image.convert("RGB")

                image.save(output_path, format=output_format.upper())
            
            except Exception as e:
                print(f"Failed to convert {file_path}: {e}") # Log error to console
            
            # Update progress bar
            progress = (i + 1) / total_files
            self.progressbar.set(progress)

        self.convert_button.configure(state="normal", text="Convert")
        self.input_path_label.configure(text=f"Conversion complete! {total_files} file(s) processed.")
        messagebox.showinfo("Success", f"Conversion finished!\nFiles are saved in:\n{self.output_folder}")

if __name__ == "__main__":
    app = HeicConverterApp()
    app.mainloop()