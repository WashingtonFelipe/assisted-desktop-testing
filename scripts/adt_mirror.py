"""Live, view-only window on the user's desktop: the steps on the left, the app under test in the middle."""
import json, os, sys, tkinter as tk
from PIL import ImageTk
import adt_film, adt_proc

S = sys.argv[1]
root = tk.Tk()
root.title('Python - assisted test, live (view only)')
label = tk.Label(root, bd=0)
label.pack()
last = None


def tick():
    global last
    with open(os.path.join(S, 'state.json'), encoding='utf-8') as f:
        if adt_proc.started(json.load(f)['driver_pid']) is None:
            return root.destroy()
    try:
        recs = adt_film.records(S)
        if recs and len(recs) != last:
            last = len(recs)
            label.image = ImageTk.PhotoImage(adt_film.body(S, recs, recs[-1].get('shot'), 1180, 660))
            label.configure(image=label.image)
    except (OSError, ValueError):
        pass                                         # still being written; the next tick reads it
    root.after(300, tick)


tick()
root.mainloop()
