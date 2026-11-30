import os
import tkinter as tk
import PIL.Image, PIL.ImageTk
from src.utils import helper
from src.ui.login_ui import Login
from src.ui.display_ui import Display
from src.ui import colors

class Main_Window():
    def __init__(self):
        # make sure the profiles folder exists, it is not committed to the repository
        os.makedirs(helper.profiles_directory(), exist_ok=True)
        self.root = tk.Tk()
        self.root.geometry("1200x800")
        self.root.config(bg=colors.background)
        # default colors for widgets that do not set their own, so the dark palette applies everywhere
        self.root.option_add('*Label.foreground', colors.text)
        self.root.option_add('*Entry.background', colors.input_background)
        self.root.option_add('*Entry.foreground', colors.input_text)
        self.root.option_add('*Entry.insertBackground', colors.input_text)
        self.root.option_add('*Entry.selectBackground', colors.selected)
        self.root.option_add('*Entry.selectForeground', colors.text)
        self.root.option_add('*TCombobox*Listbox.background', colors.input_background)
        self.root.option_add('*TCombobox*Listbox.foreground', colors.input_text)
        self.root.option_add('*TCombobox*Listbox.selectBackground', colors.selected)
        self.root.option_add('*TCombobox*Listbox.selectForeground', colors.text)
        programIconPath = helper.resource_path("assets/Icons/logo.png")
        programIcon = PIL.Image.open(programIconPath)
        rProgramIcon = PIL.ImageTk.PhotoImage(programIcon)
        self.root.tk.call('wm', 'iconphoto', self.root._w, rProgramIcon)
        self.root.title("MY PASSWORD MANAGER")
        self.root.minsize(1200,800)
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        '''Making app centered'''
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()
        helper.window_centering(self.root, 1200, 800, self.root.winfo_screenwidth(), self.root.winfo_screenheight())

    def show_login(self):
        self.login = Login(self.root, self.show_display)
        self.login.run()

    def show_display(self, profile):
        if profile:
            del self.login
            self.display = Display(self.root, profile, self.show_login)
            self.display.run()
        else:
            self.show_login()
    
    def run(self):
        self.show_login()
        self.root.mainloop()