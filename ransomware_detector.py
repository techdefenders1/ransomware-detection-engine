import os
import math
import time
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from datetime import datetime
from PIL import Image, ImageTk

# ---------------- CONFIG ----------------
RANSOMWARE_EXTENSIONS = [
    ".locked", ".enc", ".crypt", ".crypto", ".ransom",
    ".lockbit", ".wannacry", ".cerber", ".ryuk", ".bat", ".nat"
]

SAFE_EXTENSIONS = [
    ".txt", ".jpg", ".jpeg", ".png", ".gif",
    ".mp3", ".mp4", ".avi", ".mkv",
    ".pdf", ".docx", ".xlsx", ".pptx",
    ".zip", ".rar", ".7z", ".iso"
]

ENTROPY_THRESHOLD = 7.6
MIN_FILE_SIZE = 1024 * 1024
SCAN_TIMEOUT = 30

running = False
detected_files = []
start_time = 0

# ---------------- ENTROPY CHECK ----------------
def calculate_entropy(file_path):
    try:
        with open(file_path, "rb") as f:
            data = f.read(2048)
        if not data:
            return 0

        entropy = 0
        for b in set(data):
            p = data.count(b) / len(data)
            entropy -= p * math.log2(p)
        return entropy
    except:
        return 0

# ---------------- SCAN ENGINE ----------------
def scan_path(path):
    global running

    for root_dir, _, files in os.walk(path):
        if not running or (time.time() - start_time) >= SCAN_TIMEOUT:
            break

        for file in files:
            if not running or (time.time() - start_time) >= SCAN_TIMEOUT:
                break

            full_path = os.path.join(root_dir, file)
            file_lower = file.lower()

            # Confirmed ransomware
            if any(file_lower.endswith(ext) for ext in RANSOMWARE_EXTENSIONS):
                detected_files.append(full_path)
                output_box.insert(tk.END, f"[CONFIRMED] {full_path}\n")
                continue

            # Skip safe files
            if any(file_lower.endswith(ext) for ext in SAFE_EXTENSIONS):
                continue

            # Skip small files
            try:
                if os.path.getsize(full_path) < MIN_FILE_SIZE:
                    continue
            except:
                continue

            # Entropy check
            entropy = calculate_entropy(full_path)
            if entropy >= ENTROPY_THRESHOLD:
                detected_files.append(full_path)
                output_box.insert(
                    tk.END,
                    f"[SUSPICIOUS] {full_path} | Entropy: {entropy:.2f}\n"
                )

    stop_monitoring()

# ---------------- TIMER ----------------
def update_timer():
    while running:
        elapsed = int(time.time() - start_time)
        timer_label.config(text=f"Scan Time: {elapsed} sec")
        time.sleep(1)

# ---------------- PDF REPORT ----------------
def generate_pdf_report():
    downloads = os.path.join(os.path.expanduser("~"), "Downloads")
    filename = f"TechDefenders_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    report_path = os.path.join(downloads, filename)

    c = canvas.Canvas(report_path, pagesize=A4)
    width, height = A4

    margin_x = 50
    y = height - 50
    line_height = 16

    def new_page():
        nonlocal y
        c.showPage()
        draw_header()
        y = height - 120

    def draw_header():
        # Logo
        try:
            c.drawImage("logos1.png", margin_x, height - 90, width=50, height=50)
        except:
            pass

        # Title
        c.setFont("Helvetica-Bold", 16)
        c.drawString(margin_x + 60, height - 60, "TechDefenders")

        c.setFont("Helvetica", 12)
        c.drawString(margin_x + 60, height - 78, "Ransomware Behaviour Detection Report")

        # Line separator
        c.setLineWidth(1)
        c.line(margin_x, height - 100, width - margin_x, height - 100)

    # Draw header first time
    draw_header()
    y = height - 120

    # Date
    c.setFont("Helvetica", 10)
    c.drawString(margin_x, y, f"Scan Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    y -= line_height * 2

    # Section Title
    c.setFont("Helvetica-Bold", 12)
    c.drawString(margin_x, y, "Detected Files:")
    y -= line_height

    c.setFont("Helvetica", 10)

    if detected_files:
        for i, fpath in enumerate(detected_files, start=1):
            if y <= 50:
                new_page()

            # Wrap long paths
            max_chars = 90
            lines = [fpath[i:i+max_chars] for i in range(0, len(fpath), max_chars)]

            c.drawString(margin_x, y, f"{i}. {lines[0]}")
            y -= line_height

            for line in lines[1:]:
                c.drawString(margin_x + 20, y, line)
                y -= line_height

            y -= 4
    else:
        c.drawString(margin_x, y, "No ransomware activity detected.")

    c.save()
    return report_path

# ---------------- CONTROL ----------------
def start_monitoring():
    global running, start_time, detected_files

    path = path_entry.get()
    if not os.path.isdir(path):
        messagebox.showerror("Error", "Invalid folder path")
        return

    detected_files.clear()
    output_box.delete(1.0, tk.END)

    running = True
    start_time = time.time()
    timer_label.config(text="Scan Time: 0 sec")

    threading.Thread(target=scan_path, args=(path,), daemon=True).start()
    threading.Thread(target=update_timer, daemon=True).start()

def stop_monitoring():
    global running
    if not running:
        return

    running = False
    timer_label.config(text="Scan Completed")

    report_path = generate_pdf_report()
    messagebox.showinfo("Scan Finished", f"Report saved to:\n{report_path}")

# ---------------- GUI ----------------
root = tk.Tk()
root.title("TechDefenders – Ransomware Behaviour Detection Engine")
root.geometry("760x580")

# Logo
try:
    logo_img = Image.open("logos1.png")
    logo_img = logo_img.resize((110, 110))
    logo_photo = ImageTk.PhotoImage(logo_img)

    tk.Label(root, image=logo_photo).pack(pady=8)
except:
    pass

# Header
tk.Label(
    root,
    text="Ransomware Behaviour Detection Engine",
    font=("Arial", 16, "bold")
).pack()


# Input
tk.Label(root, text="Select Folder to Scan").pack()
path_entry = tk.Entry(root, width=90)
path_entry.pack(pady=5)

tk.Button(
    root,
    text="Browse",
    command=lambda: path_entry.insert(0, filedialog.askdirectory())
).pack()

# Timer
timer_label = tk.Label(root, text="Scan Time: 0 sec", font=("Arial", 12))
timer_label.pack(pady=10)

# Buttons
tk.Button(
    root,
    text="Start Monitoring",
    bg="green",
    fg="white",
    width=20,
    command=start_monitoring
).pack(pady=5)

tk.Button(
    root,
    text="Stop",
    bg="red",
    fg="white",
    width=20,
    command=stop_monitoring
).pack(pady=5)

# Output
output_box = tk.Text(root, height=18)
output_box.pack(fill=tk.BOTH, expand=True, pady=10)

root.mainloop()