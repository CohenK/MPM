import tkinter as tk
from tkinter import ttk
from src.utils import helper
import pyperclip
from src.ui import colors

class Custom_Treeview(ttk.Treeview):
    def __init__(self, parent, **kw):
        super().__init__(parent, **kw)
        self.bind("<Button-2>", self.on_right_click)
        self.bind("<Button-3>", self.on_right_click)
        self.bind("<Double-Button-1>", self.on_double_click)

    def copy_cell(self, event, column, name):
        region_clicked = self.identify_region(event.x, event.y)
        if region_clicked != 'cell':
            return
        row = self.identify_row(event.y)
        self.selection_set(row)
        # .set() returns the cell as a string, .item()['values'] would turn values like "007" into the int 7
        value = self.set(row, column)
        if not value:
            Popup(self, notification="this record has no " + name)
            return
        pyperclip.copy(value)
        Popup(self, notification="copied "+value)

    def on_right_click(self, event):
        self.copy_cell(event, "Password", "password")

    def on_double_click(self, event):
        self.copy_cell(event, "User", "username")

class Tooltip:
    '''Shows a small window with text above a widget while the mouse is over it.'''
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.window = None
        self.widget.bind("<Enter>", self.show, add='+')
        self.widget.bind("<Leave>", self.hide, add='+')

    def show(self, event=None):
        if self.window:
            return
        self.window = tk.Toplevel(self.widget)
        self.window.overrideredirect(True)
        self.window.config(background=colors.text)
        label = tk.Label(self.window, text=self.text, font=['Calibri','11'], bg=colors.popup_background, fg=colors.text, justify=tk.LEFT, padx=10, pady=8, wraplength=520)
        label.pack(padx=1, pady=1)
        self.window.update_idletasks()
        # place the tooltip above the widget, kept inside the screen
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = min(self.widget.winfo_rootx(), self.widget.winfo_screenwidth() - width)
        y = self.widget.winfo_rooty() - height - 5
        if y < 0:
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        self.window.geometry(f"+{max(x, 0)}+{y}")

    def hide(self, event=None):
        if self.window:
            self.window.destroy()
            self.window = None

class Help_Icon(tk.Canvas):
    '''A question mark in a circle that explains something in a tooltip when hovered.'''
    def __init__(self, parent, text, size=20, bg=colors.background, **kw):
        super().__init__(parent, width=size, height=size, bg=bg, highlightthickness=0, cursor='question_arrow', **kw)
        # an outlined circle in the header color, it brightens while hovered
        self.circle = self.create_oval(2, 2, size - 2, size - 2, outline=colors.accent, width=2)
        self.mark = self.create_text(size / 2, size / 2, text="?", font=('Calibri', int(size * 0.55), 'bold'), fill=colors.accent)
        self.tooltip = Tooltip(self, text)
        self.bind("<Enter>", lambda event: self.set_color('white'), add='+')
        self.bind("<Leave>", lambda event: self.set_color(colors.accent), add='+')

    def set_color(self, color):
        self.itemconfigure(self.circle, outline=color)
        self.itemconfigure(self.mark, fill=color)

class Popup(tk.Toplevel):
    '''A short notification that is centered on the app window and closes itself after a moment.'''
    def __init__(self,parent:tk.Tk,notification, duration=1200, **kw):
        super().__init__(parent, **kw)
        self.overrideredirect(True)
        # a gold border so the popup stands out from the dark window behind it
        self.config(background=colors.popup_background, highlightthickness=2, highlightbackground=colors.accent, highlightcolor=colors.accent)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        message_label = tk.Label(self, text=notification, font=['Calibri','16','bold'], bg=colors.popup_background, fg=colors.text, wraplength=600, padx=30, pady=18)
        message_label.grid(row=0, column=0)
        self.update_idletasks()

        # center on the app window rather than the screen
        window = parent.winfo_toplevel()
        width = self.winfo_reqwidth()
        height = self.winfo_reqheight()
        x = window.winfo_rootx() + (window.winfo_width() - width) // 2
        y = window.winfo_rooty() + (window.winfo_height() - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.lift()
        self.after(duration,self.destroy)

class Autocomplete_Combobox(ttk.Combobox):
    def set_list(self, completion_list):
        self.completion_list = sorted(completion_list) 
        self.hits = []
        self.hit_index = 0
        self.position = 0
        if not getattr(self, 'bound', False):
            self.bind('<KeyRelease>', self.on_keyrelease, add='+')
            self.bind('<FocusOut>', self.focus_out, add='+')
            self.bound = True
        self['values'] = self.completion_list

    def on_keyrelease(self, event):
        # keys that delete or move the cursor should not trigger autocomplete, or the deleted text comes straight back
        if event.keysym in ("BackSpace", "Delete", "Left", "Right", "Up", "Down", "Home", "End", "Tab",
                            "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Escape"):
            return
        
        text = self.get()
        self.position = len(text)

        # update list of matching strings
        if text == '':
            self.hits = []
            self['values'] = self.completion_list
        else:
            self.hits = [item for item in self.completion_list if item.startswith(text)]

        # reset the combobox values
        self['values'] = self.hits

        if len(self.hits) > 0:
            # Autocomplete the entry widget with the first hit
            self.hit_index = 0
            self.position = len(text)  # Position of the cursor
            self.set(self.hits[0])
            self.select_range(self.position, tk.END)

    def set(self, value):
        # override the Combobox set method to change its text
        self.delete(0, tk.END)
        self.insert(0, value)
        self.icursor(self.position)

    def focus_out(self, event):
        self.select_clear()
        self.icursor(tk.END)

class Message_Window(tk.Toplevel):
    '''A titled window with a message and an OK button. It blocks the rest of the app until it is closed.'''
    def __init__(self, message, title="MPM", font=("Calibri 16 bold"), justify=tk.CENTER, wraplength=500, **kw):
        super().__init__(**kw)
        self.config(bg=colors.popup_background)
        self.grid_rowconfigure(0,weight=1)
        self.grid_rowconfigure(1,weight=1)
        self.grid_columnconfigure(0,weight=1)
        self.max_width = self.winfo_screenwidth()
        self.max_height = self.winfo_screenheight()
        self.title(title)
        self.minsize(500,100)
        self.protocol("WM_DELETE_WINDOW", self.kill_window)
        message_label = tk.Label(self, text=message, font=font, bg=colors.popup_background, wraplength=wraplength, justify=justify, padx=10, pady=10)
        self.okButton = tk.Button(self, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text = "OK", padx=15 ,command =self.kill_window)
        message_label.grid(row=0, column=0)
        self.okButton.grid(row=1, column=0, sticky="N", pady=(0, 10))
        self.focus_set()
        self.bind("<Return>", self.kill_window)
        self.bind("<Escape>", self.kill_window)

        self.update_idletasks()
        # Set the window size based on the label and button size, with some padding
        width = message_label.winfo_reqwidth() + 20
        height = message_label.winfo_reqheight() + self.okButton.winfo_reqheight() + 30
        self.geometry(f"{width}x{height}")
        helper.window_centering(self,width,height,self.winfo_screenwidth(),self.winfo_screenheight())

        self.grab_set()
        self.transient(self.master)
        self.master.wait_window(self)

    def kill_window(self, event=None):
        self.grab_release()
        self.destroy()

class Error_Window(Message_Window):
    def __init__(self, error_message, **kw):
        super().__init__(error_message, title="MPM Error Detected", **kw)

    def kill_error_window(self, event=None):
        self.kill_window()

class Help_Window(Message_Window):
    '''Longer, left aligned help text in the same style of window as the error messages.'''
    def __init__(self, title, message, **kw):
        super().__init__(message, title="MPM Help - " + title, font=("Calibri", 13), justify=tk.LEFT, wraplength=700, **kw)

class Confirmation_Window(tk.Toplevel):
    def __init__(self,parent,message):
        super().__init__(master=parent)
        self.result = tk.BooleanVar()
        self.title("MPM Confirmation")
        self.geometry("750x100")
        self.config(bg=colors.popup_background)
        self.minsize(750,100)
        self.maxsize(750,100)
        self.grab_set()
        helper.window_centering(self, 750, 100, self.winfo_screenwidth(), self.winfo_screenheight())
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.focus_set()

        label = tk.Label(self, text=message, bg=colors.popup_background)
        label.config(font=('Calibri',14,'bold'))
        confirm_button= tk.Button(self, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text = "Confirm", padx=15 ,command=self.confirm)
        cancel_button= tk.Button(self, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text = "Cancel", padx=15 ,command=self.cancel)
        confirm_button.config(font=('Calibri',10,'bold'))
        cancel_button.config(font=('Calibri',10,'bold'))
        label.grid(row=0, column=0, columnspan=2, pady=10)
        confirm_button.grid(row=1, column=0, sticky='E',padx=10, pady=5)
        cancel_button.grid(row=1, column=1, sticky='W',padx=10, pady=5)

        self.grab_set()
        self.transient(self.master)
        self.master.wait_window(self)

    def confirm(self):
        self.grab_release()
        self.result.set(True)
        self.destroy()

    def cancel(self):
        self.grab_release()
        self.result.set(False)
        self.destroy() 