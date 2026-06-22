"""
Display test.

Launches a fullscreen window and cycles through solid colors so you
can visually check for dead pixels and backlight bleed. This test is
interactive - it returns a result, but the actual pass/fail judgment
is made by you (the human) looking at the screen, since dead pixels
require visual inspection.

Resolution and refresh rate are reported automatically; the color
sweep needs you to click through it and confirm.
"""

import tkinter as tk

COLORS = ["#FFFFFF", "#FF0000", "#00FF00", "#0000FF", "#000000"]
COLOR_NAMES = ["white", "red", "green", "blue", "black"]


def _run_color_sweep():
    """Show a fullscreen window cycling through colors, advanced by spacebar."""
    root = tk.Tk()
    root.attributes("-fullscreen", True)
    state = {"index": 0}

    canvas = tk.Canvas(root, highlightthickness=0)
    canvas.pack(fill="both", expand=True)

    label = tk.Label(
        root,
        text="",
        font=("Arial", 16),
        bg="black",
        fg="white",
    )
    label.place(x=10, y=10)

    def show_color(index):
        canvas.configure(bg=COLORS[index])
        label.configure(
            text=f"{COLOR_NAMES[index]}  -  space: next   esc: finish",
            bg=COLORS[index],
            fg="white" if COLOR_NAMES[index] in ("black", "blue") else "black",
        )

    def next_color(event=None):
        state["index"] += 1
        if state["index"] >= len(COLORS):
            root.destroy()
            return
        show_color(state["index"])

    def quit_early(event=None):
        root.destroy()

    root.bind("<space>", next_color)
    root.bind("<Escape>", quit_early)

    show_color(0)
    root.mainloop()


def run():
    result = {
        "name": "Display",
        "status": "ok",
        "data": {},
        "notes": [],
    }

    try:
        probe = tk.Tk()
        width = probe.winfo_screenwidth()
        height = probe.winfo_screenheight()
        probe.destroy()

        result["data"]["resolution"] = f"{width}x{height}"
        result["notes"].append(f"Detected resolution: {width}x{height}")

    except Exception as e:
        result["notes"].append(f"Could not detect resolution: {str(e)}")
        result["status"] = "warning"
        return result

    result["notes"].append(
        "Color sweep test is interactive - run display.run_visual_test() separately, "
        "look for dead pixels or backlight bleed on each color, press space to advance"
    )

    return result


def run_visual_test():
    """Entry point for the interactive part - call this directly when you're ready to look at the screen."""
    _run_color_sweep()


if __name__ == "__main__":
    run_visual_test()
