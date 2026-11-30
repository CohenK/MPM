import string
import tkinter as tk
from tkinter import ttk
from src.utils import helper
from src.classes import Profile
from src.ui.display_logic import Logic
import src.ui.custom_widget_classes as cw
from src.ui import colors
  
class Display:
    def __init__(self, root, user_profile: Profile, callback):
        #general properties and member variables 

        self.callback = callback
        self.profile = user_profile
        self.prev = None
        self.usernames = self.profile.get_usernames()
        self.emails = self.profile.get_emails()

        # some functions for bindings
        def select_all(event):
            event.widget.select_range(0,tk.END)
            event.widget.icursor(tk.END)
        def on_focus(entry):
            entry.delete(0,tk.END)
        def focus_out(entry, message):
            text = entry.get().strip()
            if text == '':
                entry.insert(0,message)

        #setting up root and its properties
        self.root = root
        self.root.protocol("WM_DELETE_WINDOW", self.exit_app)
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()

        #menu bar
        self.menu_bar = tk.Menu(self.root)
        self.root.config(menu=self.menu_bar)
        self.menu_bar.config(font=('Calibri 12'))

        self.settings_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="Settings", menu=self.settings_menu)
        self.settings_menu.add_command(label="Save", command=self.save_profile)
        self.settings_menu.add_command(label="Change Password", command=self.change_password)
        self.settings_menu.add_command(label="Change Username", command=self.change_username)
        self.settings_menu.add_separator()
        self.settings_menu.add_command(label="Logout", command=self.user_logout)

        self.help_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label='Help', menu=self.help_menu)
        self.help_menu.add_command(label="Editing an Account", command=self.edit_help)
        self.help_menu.add_command(label="Password Generator", command=self.password_help)
        self.help_menu.add_command(label="Other", command=self.other_help)

        self.backup_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label='Backup', menu=self.backup_menu)
        self.backup_menu.add_command(label="Backup Locally", command=self.local_backup)
        self.backup_menu.add_command(label="Google Drive Backup", command=self.drive_backup)
        self.backup_menu.add_command(label="Google Drive Reset",command=self.drive_reset)

        #setting up the styles for treeview
        self.style = ttk.Style()
        self.style.theme_use("default")
        self.style.configure('Treeview.Heading', background=colors.heading, foreground=colors.text, padding=(0,5))
        self.style.map('Treeview.Heading', background=[('active', colors.selected)])
        self.style.configure('TCombobox', fieldbackground=colors.input_background, foreground=colors.input_text, background=colors.heading, arrowcolor=colors.text, insertcolor=colors.input_text)
        self.style.map('TCombobox', fieldbackground=[('readonly', colors.input_background)], selectbackground=[('focus', colors.selected)], selectforeground=[('focus', colors.text)])
        self.style.configure('Treeview', font=('Calibri 13'), rowheight=30, background=colors.panel, foreground = colors.text, activeforeground=colors.text, fieldbackground = colors.panel)
        self.style.map("Treeview", background=[('selected', colors.selected)])

        #make display frame
        self.display_frame = tk.Frame(self.root, bg=colors.background)
        self.display_frame.grid(row=0, column=0, sticky='NSEW')
        self.display_frame.rowconfigure(0, weight=10)
        self.display_frame.rowconfigure(1, weight=1, minsize=60)
        self.display_frame.rowconfigure(2, weight=3, minsize=60)
        self.display_frame.rowconfigure(3, weight=1, minsize=60)
        self.display_frame.columnconfigure(0, weight=1)

        #setting up the treeview and scrollbar
        self.content=tk.Frame(self.display_frame, highlightbackground=colors.border, highlightthickness=2)
        self.content.grid(row=0, column=0, sticky='NSEW' ,padx=10, pady=10)
        self.content.parent = self.display_frame

        self.scroll = tk.Scrollbar(self.content, orient=tk.VERTICAL, highlightcolor=colors.border, activebackground=colors.selected, bg=colors.heading, troughcolor=colors.panel)
        self.tree = cw.Custom_Treeview(self.content, yscrollcommand=self.scroll.set, selectmode="browse")    
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=1)
        self.scroll.pack(side=tk.RIGHT, fill=tk.Y)    
        self.scroll.config(command=self.tree.yview)
        
        self.tree['columns'] = ("Site", "Email", "User", "Password")
        self.tree.column("#0", width = 0, stretch=tk.NO)
        self.tree.column("Site", anchor=tk.W, width= 200, minwidth=200)
        self.tree.column("Email", anchor=tk.W, width= 200, minwidth=200)
        self.tree.column("User", anchor=tk.W, width= 200, minwidth=200)
        self.tree.column("Password", anchor=tk.W, width= 200, minwidth=200)
        self.tree.heading('#0', text="", anchor=tk.W)
        self.tree.heading('Site', text="Site", anchor=tk.W)
        self.tree.heading('Email', text="Email", anchor=tk.W)
        self.tree.heading('User', text="User", anchor=tk.W)
        self.tree.heading('Password', text="Password", anchor=tk.W)
        self.tree.bind("<Button-1>", self.on_tree_left_click)

        #setting up search section
        self.look_up = tk.LabelFrame(self.display_frame, text="Search", padx=10, pady=10, bd=3, bg=colors.background)
        self.look_up.configure(font=("Calibri", 14, "bold"),foreground=colors.accent)
        self.look_up.grid(row=1, column=0, sticky='NSEW', padx=10, pady=5)
        self.look_up.grid_rowconfigure(0, weight=1)
        self.look_up.grid_columnconfigure(0, weight=3)
        self.look_up.grid_columnconfigure(1, weight=1)
        self.look_up.grid_columnconfigure(2, weight=1)

        self.search_entry = tk.Entry(self.look_up, font=('Calibri 16'), justify=tk.LEFT,bd=2)
        self.search_button = tk.Button(self.look_up, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text='SEARCH', width=12, command=self.query)
        self.back_button = tk.Button(self.look_up, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text='BACK', width=12, command=self.display_current_records)
        
        self.search_entry.grid(row=0,column=0,sticky='NSEW', padx=5)
        helper.entry_QOF(self.search_entry, self.query, '(username or email)')

        self.search_button.grid(row=0, column=1, sticky='NSEW', padx=5)
        self.back_button.grid(row=0, column=2, sticky='NSEW', padx=5)

        #setting up command section
        self.commands = tk.LabelFrame(self.display_frame, text="Commands", padx=10, pady=10, bd=3, bg=colors.background)
        self.commands.configure(font=("Calibri", 14, "bold"),foreground=colors.accent)
        self.commands.grid(row=2, column=0, sticky='NSEW', padx=10, pady=5)
        self.commands.grid_rowconfigure(0, weight=0)
        self.commands.grid_rowconfigure(1, weight=1)
        self.commands.grid_rowconfigure(2, weight=1)
        self.commands.grid_columnconfigure(0, weight=3)
        self.commands.grid_columnconfigure(1, weight=3)
        self.commands.grid_columnconfigure(2, weight=3)
        self.commands.grid_columnconfigure(3, weight=3)
        self.commands.grid_columnconfigure(4, weight=1)

        # labels above each input so it is clear which field is which
        for column, text in enumerate(("Website", "Email", "Username", "Password")):
            label = tk.Label(self.commands, text=text, font=("Calibri", 12, "bold"), bg=colors.background, fg=colors.accent, anchor=tk.W)
            label.grid(row=0, column=column, sticky='NSEW', padx=5)

        self.current_site = tk.Entry(self.commands, font=('Calibri 16'), justify=tk.LEFT,bd=2)
        self.current_email = cw.Autocomplete_Combobox(self.commands, font=('Calibri 16'), justify=tk.LEFT)
        self.current_user = cw.Autocomplete_Combobox(self.commands, font=('Calibri 16'), justify=tk.LEFT)
        self.current_pass = tk.Entry(self.commands, font=('Calibri 16'), justify=tk.LEFT,bd=2)
        self.clear_button = tk.Button(self.commands, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text='CLEAR', command=self.clear_current_selected, width=12, height=1)
        
        self.edit_button = tk.Button(self.commands, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text='EDIT', command=self.edit_account, width=12, height=1)
        self.delete_button = tk.Button(self.commands, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text='DELETE', command=self.delete_record, width=12, height=1)
        self.add_button = tk.Button(self.commands, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text='ADD', command=self.add_record, width=12, height=1)
    
        
        self.current_site.grid(row=1, column=0, sticky='NSEW', padx=5, pady=5)
        self.current_email.grid(row=1, column=1, sticky='NSEW', padx=5, pady=5)
        self.current_user.grid(row=1, column=2, sticky='NSEW', padx=5, pady=5)
        self.current_pass.grid(row=1, column=3, sticky='NSEW', padx=5, pady=5)
        self.clear_button.grid(row=1, column=4, sticky='NSEW', padx=5, pady=5)
        self.edit_button.grid(row=2, column=0, sticky='NSEW', padx=5, pady=5)
        self.delete_button.grid(row=2, column=1, sticky='NSEW', padx=5, pady=5)
        self.add_button.grid(row=2, column=2, sticky='NSEW', padx=5, pady=5)
        helper.add_placeholder(self.current_site, '(website)')
        helper.add_placeholder(self.current_email, '(email)')
        helper.add_placeholder(self.current_user, '(username)')
        helper.add_placeholder(self.current_pass, '(password)')
        # assigning all emails and usernames to their comboboxes for autofill
        self.current_email.set_list(self.emails)
        self.current_email.bind("<Control-a>", select_all)
        self.current_user.set_list(self.usernames)
        self.current_user.bind("<Control-a>", select_all)

        #setting up password generator section
        # the header is a label plus a help icon, so it is passed to the LabelFrame as its labelwidget
        self.generator_header = tk.Frame(self.display_frame, bg=colors.background)
        tk.Label(self.generator_header, text="Password Generator", font=("Calibri", 14, "bold"), bg=colors.background, fg=colors.accent).pack(side=tk.LEFT)
        generator_help = ("Type how many of each kind of character you want, then click GENERATE.\n\n"
                          "(lower): lower case letters a-z\n"
                          "(upper): upper case letters A-Z\n"
                          "(number): digits 0-9\n"
                          "(special): symbols " + string.punctuation + "\n\n"
                          "Leave a box empty to leave that kind out. Leave all four empty for a random password "
                          "8-15 characters long with at least one of each kind. Passwords can be up to 128 characters long.\n"
                          "The generated password is also copied to your clipboard.")
        self.generator_help_icon = cw.Help_Icon(self.generator_header, generator_help)
        self.generator_help_icon.pack(side=tk.LEFT, padx=(6, 0))
        self.password_generator = tk.LabelFrame(self.display_frame, labelwidget=self.generator_header, padx=10, pady=10, bd=3, bg=colors.background)
        self.password_generator.grid(row=3, column=0, sticky='NSEW', padx=10, pady=5)
        self.password_generator.grid_rowconfigure(0, weight=1)
        self.password_generator.grid_columnconfigure(0, weight=5)
        self.password_generator.grid_columnconfigure(1, weight=5)
        self.password_generator.grid_columnconfigure(2, weight=5)
        self.password_generator.grid_columnconfigure(3, weight=5)
        self.password_generator.grid_columnconfigure(4, weight=1)
        self.password_generator.grid_columnconfigure(5, weight=5)
        
        self.lower_chars = tk.Entry(self.password_generator, font=('Calibri','16'), justify=tk.LEFT,bd=2)
        self.upper_chars = tk.Entry(self.password_generator, font=('Calibri','16'), justify=tk.LEFT,bd=2)
        self.num_chars = tk.Entry(self.password_generator, font=('Calibri','16'), justify=tk.LEFT,bd=2)
        self.special_chars = tk.Entry(self.password_generator, font=('Calibri','16'), justify=tk.LEFT,bd=2)
        self.generate_button = tk.Button(self.password_generator, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text='GENERATE', width=12, command=self.password_generation)
        self.new_password = tk.Entry(self.password_generator, font=('Calibri','16'), justify=tk.LEFT,bd=2)

        self.lower_chars.grid(row=0, column=0, sticky='NSEW', padx=5, pady=5)
        self.upper_chars.grid(row=0, column=1, sticky='NSEW', padx=5, pady=5)
        self.num_chars.grid(row=0, column=2, sticky='NSEW', padx=5, pady=5)
        self.special_chars.grid(row=0, column=3, sticky='NSEW', padx=5, pady=5)
        self.generate_button.grid(row=0, column=4, sticky='NSEW', padx=5, pady=5)
        self.new_password.grid(row=0, column=5, sticky='NSEW', padx=5, pady=5)

        self.lower_chars.insert(0,'(lower)')
        self.upper_chars.insert(0,'(upper)')
        self.num_chars.insert(0,'(number)')
        self.special_chars.insert(0,'(special)')
        self.lower_chars.bind("<FocusIn>",lambda event: on_focus(self.lower_chars))
        self.upper_chars.bind("<FocusIn>",lambda event: on_focus(self.upper_chars))
        self.num_chars.bind("<FocusIn>",lambda event: on_focus(self.num_chars))
        self.special_chars.bind("<FocusIn>",lambda event: on_focus(self.special_chars))
        self.lower_chars.bind("<FocusOut>",lambda event: focus_out(self.lower_chars, '(lower)'))
        self.upper_chars.bind("<FocusOut>",lambda event: focus_out(self.upper_chars, '(upper)'))
        self.num_chars.bind("<FocusOut>",lambda event: focus_out(self.num_chars, '(number)'))
        self.special_chars.bind("<FocusOut>",lambda event: focus_out(self.special_chars,'(special)'))
        self.lower_chars.bind_class("Entry", "<Control-a>", select_all)

        self.display_frame.bind_all("<Button-1>", self.determine_focus)
        # bind_all applies to every window, so remove it on logout before the login screen is shown
        self.display_frame.bind("<Destroy>", lambda event: self.root.unbind_all("<Button-1>") if event.widget is self.display_frame else None)

        
        self.logic = Logic(self.root, self.display_frame,self.menu_bar, self.tree,self.search_entry,self.search_button,self.back_button,
                           self.current_site, self.current_email, self.current_user, self.current_pass, self.clear_button,self.edit_button,self.delete_button,self.add_button,
                           self.lower_chars,self.upper_chars,self.num_chars,self.special_chars,self.generate_button,self.new_password,
                           self.callback, self.profile, self.prev, self.screen_width, self.screen_height)

    def insert_records(self, records):
        self.logic.insert_records(records)
    
    def determine_focus(self, event):
        self.logic.determine_focus()
    
    def display_current_records(self):
        self.logic.display_current_records()
    
    def password_generation(self):
        helper.generate_pass(self.lower_chars, self.upper_chars, self.num_chars, self.special_chars, self.new_password, 500, 300)
        self.display_frame.focus()
    
    def add_record(self):
            self.logic.add_record()
    
    def on_tree_left_click(self,event):
        self.logic.on_tree_left_click(event)
    
    def clear_current_selected(self):
        self.logic.clear_current_selected()
    
    def edit_account(self):
        self.logic.edit_account()
    
    def destroy_all_records(self):
        self.logic.destroy_all_records()
    
    def query(self):
        self.logic.query()

    def delete_record(self):
        self.logic.delete_record()

    def copy_account_password(self):
        self.logic.copy_account_password()
    
    def user_logout(self):
        self.logic.user_logout()
    
    def change_password(self):
        self.logic.change_password()
    
    def change_username(self):
        self.logic.change_username()
    
    def save_profile(self):
        self.logic.save_profile()
    
    def exit_app(self):
        self.logic.exit_app()
    
    def local_backup(self):
        self.logic.local_backup()
    
    def drive_backup(self):
        self.logic.drive_backup()

    def drive_reset(self):
        self.logic.drive_reset()
    
    def edit_help(self):
        self.logic.edit_help()
    
    def password_help(self):
        self.logic.password_help()
    
    def other_help(self):
        self.logic.other_help()

    def run(self):
        self.logic.run()