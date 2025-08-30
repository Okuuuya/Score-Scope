import tkinter as tk

class Tooltip:
    """Reusable tooltip for CustomTkinter/Canvas widgets."""
    def __init__(self, widget):
        self.widget = widget
        self.tipwindow = None
        self.text = ''

    def show(self, text, x, y):
        if self.tipwindow or not text:
            self.hide()
        self.tipwindow = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{self.widget.winfo_rootx() + int(x) + 10}+{self.widget.winfo_rooty() + int(y) + 10}")
        label = tk.Label(tw, text=text, background="#ffffe0", relief="solid", borderwidth=1, font=(None, 10))
        label.pack(ipadx=4)
        self.text = text

    def hide(self):
        if self.tipwindow:
            self.tipwindow.destroy()
            self.tipwindow = None
