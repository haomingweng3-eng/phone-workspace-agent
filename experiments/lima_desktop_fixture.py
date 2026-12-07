"""A local GUI fixture, not an autonomous agent or a real email application."""
from pathlib import Path
import tkinter as tk

root = tk.Tk()
root.title("Orca VM control probe")
root.geometry("700x380+100+100")
root.configure(bg="#f7f7f8")
tk.Label(root, text="Orca Linux workspace", font=("DejaVu Sans", 22),
         bg="#f7f7f8").pack(pady=(40, 12))
tk.Label(root, text="Type a test note, then save it inside this virtual machine.",
         bg="#f7f7f8").pack(pady=8)
entry = tk.Entry(root, font=("DejaVu Sans", 15), width=44)
entry.pack(pady=20, ipady=8)
status = tk.StringVar(value="Waiting for a note")


def save():
    output = Path.home() / "orca-workspace" / "fixture-note.txt"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(entry.get(), encoding="utf-8")
    status.set("Saved inside VM: fixture-note.txt")


tk.Button(root, text="Save note", command=save, font=("DejaVu Sans", 13),
          padx=28, pady=8).pack(pady=6)
tk.Label(root, textvariable=status, bg="#f7f7f8", fg="#337766").pack(pady=16)
root.mainloop()
