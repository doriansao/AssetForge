"""Tk front end for motion.py --edit. Tk stays optional for headless QA."""

import tkinter as tk
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

if __package__:
    from .motion import KINDS, analyze, save_track, validate
else:
    from motion import KINDS, analyze, save_track, validate


def edit(data, frames, track, output):
    root = tk.Tk()
    root.title("AssetForge  /  Contact editor")
    root.configure(bg="#142036")
    w, h = data["cell"]
    zoom = min(5, 560 / w, 460 / h)
    width, height = round(w * zoom), round(h * zoom)
    canvas = tk.Canvas(
        root, width=width, height=height, bg="#172943", highlightthickness=0
    )
    canvas.grid(row=0, column=0, padx=10, pady=10)
    sidebar = ttk.Frame(root, padding=12)
    sidebar.grid(row=0, column=1, rowspan=3, sticky="nsew")
    events = track["events"]
    position = tk.IntVar()
    end = tk.StringVar(value="0")
    stride = tk.StringVar(value=str(track["stride"]))
    kind = tk.StringVar(value="impact")
    status = tk.StringVar()
    play = tk.BooleanVar()
    lock = tk.BooleanVar()
    curve = {}
    point = [w // 2, h - 1]
    rows = tk.Listbox(sidebar, width=38, height=10, exportselection=False)
    rows.pack(fill="both", expand=True)

    def draw(*_):
        i = position.get()
        canvas.delete("all")
        for y in range(0, height, 24):
            canvas.create_line(0, y, width, y, fill="#253954")
        travel = i * track["stride"] * zoom / len(frames)
        if lock.get():
            travel = curve["distance"][i] * zoom
        for x in range(-round(travel % 24), width, 24):
            canvas.create_line(x, 0, x, height, fill="#253954")
        canvas.photo = ImageTk.PhotoImage(
            frames[i].resize((width, height), Image.Resampling.NEAREST)
        )
        shift = curve["x"][i] * zoom if lock.get() else 0
        rise = curve["y"][i] * zoom if lock.get() else 0
        canvas.create_image(shift, rise, anchor="nw", image=canvas.photo)
        active = []
        blade = {}
        for e in events:
            if e["frame"] <= i <= e["end"]:
                x, y = e["x"] * zoom + shift, e["y"] * zoom + rise
                tint = "#69ffc7"
                if e["kind"] in ("blade_base", "blade_tip"):
                    blade[e["kind"]] = (x, y)
                    tint = "#54daff" if e["kind"] == "blade_tip" else "#ff878d"
                canvas.create_oval(x - 6, y - 6, x + 6, y + 6, outline=tint, width=2)
                active.append(e["kind"])
        if len(blade) == 2:
            canvas.create_line(
                *blade["blade_base"],
                *blade["blade_tip"],
                fill="#54daff",
                width=2,
                arrow="last",
            )
        canvas.create_text(8, 8, anchor="nw", text="  /  ".join(active), fill="#69ffc7")
        x, y = [v * zoom for v in point]
        x += shift
        y += rise
        canvas.create_line(x - 8, y, x + 8, y, fill="#ffcb42", width=2)
        canvas.create_line(x, y - 8, x, y + 8, fill="#ffcb42", width=2)
        status.set(
            f"Frame {i}   /   source {data['frames'][i].get('source', i)}   /   {i / data['fps']:.3f} s   /   point {point[0]}, {point[1]}"
        )

    def click(e):
        play.set(False)
        shift = curve["x"][position.get()] if lock.get() else 0
        rise = curve["y"][position.get()] if lock.get() else 0
        point[:] = [
            min(w - 1, max(0, int(e.x / zoom - shift))),
            min(h - 1, max(0, int(e.y / zoom - rise))),
        ]
        draw()

    def refresh():
        curve.update(analyze(data, frames, track)["gait"])
        rows.delete(0, "end")
        for e in events:
            rows.insert(
                "end",
                f"{e['frame']:03}–{e['end']:03}   {e['kind']}   ({e['x']}, {e['y']})",
            )
        draw()

    def select(_):
        if rows.curselection():
            play.set(False)
            e = events[rows.curselection()[0]]
            position.set(e["frame"])
            kind.set(e["kind"])
            end.set(e["end"])
            point[:] = [e["x"], e["y"]]
            draw()

    def change(action):
        try:
            validate({**track, "stride": float(stride.get())}, data)
            track["stride"] = float(stride.get())
            if action == "save":
                save_track(output, track, data)
                root.destroy()
                return
            if action == "qa":
                review = analyze(data, frames, track)
                curve.update(review["gait"])
                issues = review["warnings"]
                draw()
                messagebox.showinfo(
                    "Review",
                    "\n".join(
                        f"{e['frame']}   {e['kind']}   {e['value']}"
                        for e in issues[:20]
                    )
                    or "No flags",
                )
                return
            index = rows.curselection()
            if action != "add" and not index:
                raise ValueError("Select an event first")
            if action == "delete":
                del events[index[0]]
            else:
                start = position.get()
                last = int(end.get())
                if not start <= last < len(frames):
                    raise ValueError(
                        "End must be within the clip and at or after start"
                    )
                event = {
                    "frame": start,
                    "end": last,
                    "kind": kind.get(),
                    "x": point[0],
                    "y": point[1],
                }
                if action == "add":
                    events.append(event)
                else:
                    events[index[0]] = event
                events.sort(key=lambda e: e["frame"])
            refresh()
        except (ValueError, OSError) as exc:
            messagebox.showerror("Check input", str(exc))

    def tick():
        if play.get():
            position.set((position.get() + 1) % len(frames))
            end.set(position.get())
            draw()
        duration = 1000 / data["fps"]
        if lock.get() and curve["stride"] and play.get():
            i = position.get()
            centers = curve["distance"]
            length = centers[(i + 1) % len(frames)] - centers[i]
            if i + 1 == len(frames):
                length += curve["stride"]
            duration *= length * len(frames) / curve["stride"]
        root.after(max(1, round(duration)), tick)

    def scrub(_):
        end.set(position.get())
        draw()

    canvas.bind("<Button-1>", click)
    rows.bind("<<ListboxSelect>>", select)
    tk.Scale(
        root,
        variable=position,
        from_=0,
        to=len(frames) - 1,
        orient="horizontal",
        command=scrub,
    ).grid(row=1, column=0, sticky="ew", padx=10)
    ttk.Label(root, textvariable=status, padding=6).grid(row=2, column=0, sticky="ew")
    ttk.Checkbutton(sidebar, text="Play loop", variable=play).pack(anchor="w")
    ttk.Checkbutton(
        sidebar, text="Preview foot correction", variable=lock, command=draw
    ).pack(anchor="w")
    ttk.Label(sidebar, text="Scrub to start, click a point, set end.").pack(anchor="w")
    ttk.Combobox(sidebar, textvariable=kind, values=KINDS, state="readonly").pack(
        fill="x"
    )
    for label, var in [
        ("End frame (inclusive)", end),
        ("Travel per cycle (cell pixels)", stride),
    ]:
        ttk.Label(sidebar, text=label).pack(anchor="w")
        ttk.Entry(sidebar, textvariable=var).pack(fill="x")
    for label, action in [
        ("Add event", "add"),
        ("Replace selected", "replace"),
        ("Delete selected", "delete"),
        ("Run QA", "qa"),
        ("Save and close", "save"),
    ]:
        ttk.Button(sidebar, text=label, command=lambda a=action: change(a)).pack(
            fill="x", pady=2
        )
    refresh()
    tick()
    root.mainloop()
