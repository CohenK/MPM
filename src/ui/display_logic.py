import tkinter as tk
from tkinter import filedialog
from src.utils import helper
from src.utils.google_drive_util import GoogleDriveClient
import pyperclip
from src.classes import Profile
import os
from src.ui.custom_widget_classes import Popup, Error_Window, Confirmation_Window, Help_Window, Message_Window
from src.ui import colors

class Logic:
    def __init__(self, root:tk.Tk, display_frame, menu_bar, tree,search_entry,search_button,back_button,
                current_site, current_email, current_user, current_pass, clear_button,edit_button,delete_button,add_button,
                lower_chars,upper_chars,num_chars,special_chars,generate_button,new_password,
                callback, profile: Profile, prev, screen_width, screen_height):
    
        self.root = root
        self.display_frame = display_frame
        self.menu_bar = menu_bar
        self.tree = tree
        self.search_entry = search_entry
        self.search_button = search_button
        self.back_button = back_button
        self.current_site = current_site
        self.current_email = current_email
        self.current_user = current_user
        self.current_pass = current_pass
        self.clear_button = clear_button
        self.edit_button = edit_button
        self.delete_button = delete_button
        self.add_button = add_button
        self.lower_chars = lower_chars
        self.upper_chars = upper_chars
        self.num_chars = num_chars
        self.special_chars = special_chars
        self.generate_button = generate_button
        self.new_password = new_password
        self.callback = callback
        self.profile = profile
        self.prev = prev
        self.screen_width = screen_width
        self.screen_height = screen_height

        self.insert_records(self.profile.get_records())

    def get_current_fields(self):
        return (helper.get_entry_value(self.current_site), helper.get_entry_value(self.current_email),
                helper.get_entry_value(self.current_user), helper.get_entry_value(self.current_pass))

    def set_current_fields(self, site, email, username, password):
        helper.set_entry_value(self.current_site, site)
        helper.set_entry_value(self.current_email, email)
        helper.set_entry_value(self.current_user, username)
        helper.set_entry_value(self.current_pass, password)

    def missing_fields(self, site, email, username, password):
        # a record needs a site, a password and at least one of an email or a username
        return site == '' or password == '' or (email == '' and username == '')

    def record_error(self, site, email, username, password):
        '''Returns the message to show when a record cannot be saved, or None when it is valid.'''
        if email == '' and username == '':
            return "Please fill in the email, the username, or both."
        if site == '' or password == '':
            return "Please fill in the website and the password."
        return None

    def refresh_autofill(self):
        # get all emails and usernames again and refresh the comboboxes' lists for autofill
        self.current_email.set_list(self.profile.get_emails())
        self.current_user.set_list(self.profile.get_usernames())

    def display_current_records(self):
        self.destroy_all_records()
        self.insert_records(self.profile.get_records())
    
    def add_record(self):
            site, email, user, password = self.get_current_fields()
            # keep what was typed when something is missing so the user can fix it
            error = self.record_error(site, email, user, password)
            if error:
                Error_Window(error)
                return 
            self.set_current_fields('', '', '', '')

            if self.profile.add_record(site, email, user, password):
                self.display_current_records()
                self.prev = None
                self.refresh_autofill()
            else:
                Error_Window("Record already exists.")

    def on_tree_left_click(self,event):
        row = self.tree.identify_row(event.y)
        if not row:
            self.clear_current_selected()
            self.tree.selection_remove(self.tree.selection())
            self.display_frame.focus()
        else:
            self.clear_current_selected()
            self.tree.focus(row)
            # .set() keeps every cell as a string, .item()['values'] would turn values like "007" into the int 7
            values = self.tree.set(row)
            record = (values['Site'], values['Email'], values['User'], values['Password'])
            self.prev = record
            self.set_current_fields(*record)
            
    def clear_current_selected(self):
        self.set_current_fields('', '', '', '')
        self.prev = None
        self.tree.selection_remove(self.tree.selection())
    
    def edit_account(self):
        if not self.prev:
            Error_Window("No record was selected.")
            return
        prev_site, prev_email, prev_username, prev_password = self.prev
        site, email, username, password = self.get_current_fields()

        # keep what was typed and the selected record when something is missing so the user can fix it
        error = self.record_error(site, email, username, password)
        if error:
            Error_Window(error)
            return
        self.clear_current_selected()

        dialog = Confirmation_Window(self.root, 'Are you sure you want to make this change?')
        if dialog.result.get():
            if site == prev_site and email == prev_email and username == prev_username:
                self.profile.update_password(site, email, username, password)
            else:
                if self.profile.add_record(site, email, username, password):
                    self.profile.delete_record(prev_site, prev_email, prev_username)
                    self.prev = None
                else:
                    self.set_current_fields(prev_site, prev_email, prev_username, prev_password)
                    Error_Window("Record already exists.")
            self.display_current_records()
            self.refresh_autofill()
    
    def destroy_all_records(self):
        for row in self.tree.get_children():
                self.tree.delete(row)
    
    def insert_records(self, records):
        count=0
        for record in records:
            self.tree.insert(parent='', index='end', iid=count, text='Parent', values=(record['site'], record['email'], record['username'], record['password']))
            count += 1
    
    def query(self):
        term = self.search_entry.get()
        results = self.profile.search(term)
        message = ""
        if term == "(username or email)":
            message = "Nothing entered"
            Error_Window(message)
            return

        if len(results) == 0:
            if len(term)==0:
                message = "Nothing entered"
            else:
                message = "No such username or email is in this database"
            Error_Window(message)    
            return
        self.search_entry.delete(0, tk.END)
        self.search_entry.insert(0, "(username or email)")
        self.destroy_all_records()
        self.insert_records(results)
        self.root.focus()

    def delete_record(self):
        site, email, username, password = self.get_current_fields()
        self.set_current_fields('', '', '', '')

        if self.missing_fields(site, email, username, password):
            Error_Window("Incomplete record information.")
            return
        dialog = Confirmation_Window(self.root, 'Are you sure you want to make this change?')
        if dialog.result.get():
            if self.profile.delete_record(site, email, username):
                self.prev = None
                self.display_current_records()
                self.refresh_autofill()
            else:
                Error_Window("No such record exists.")

    def copy_account_password(self):
        if len(self.tree.selection()) == 0:
            return
        password = self.tree.set(self.tree.focus(), 'Password')
        pyperclip.copy(password)
    
    def save_before_leaving(self, action):
        '''Saves the profile, and if that fails asks before leaving so changes are not lost without warning.'''
        if self.save_profile():
            return True
        dialog = Confirmation_Window(self.root, 'Your changes could not be saved. ' + action + ' anyway and lose them?')
        return dialog.result.get()

    def user_logout(self):
        if not self.save_before_leaving('Log out'):
            return
        self.root.config(menu='')
        self.menu_bar.destroy()
        self.display_frame.destroy()
        self.callback()

    def save_profile(self):
        filepath = helper.profile_path(self.profile.get_user())
        password = self.profile.get_password()
        return helper.write_encrypt_file(filepath, self.profile ,password)
    
    def exit_app(self):
        if not self.save_before_leaving('Exit'):
            return
        self.root.destroy()

    def change_password(self):
        new_password_window = tk.Toplevel(padx=5, pady=7)
        new_password_window.config(bg=colors.background)
        new_password_window.geometry("550x150")
        new_password_window.minsize(550, 150)
        new_password_window.maxsize(550, 150)
        helper.window_centering(new_password_window, 550, 150, new_password_window.winfo_screenwidth(), new_password_window.winfo_screenheight())
        new_password_window.focus_set()
        new_password_window.rowconfigure(0, weight=1)
        new_password_window.columnconfigure(0, weight=1)
        new_password_window.columnconfigure(1, weight=1)

        def change_password_window():
            # Confirmation_Window already waits until it is closed, so its result is ready here
            dialog = Confirmation_Window(new_password_window, 'Are you sure you want to make this change?')
            if dialog.result.get():
                password = new_pass_entry.get().strip()
                if password != '(New Password)' and password != '':
                    old_password = self.profile.get_password()
                    self.profile.set_password(password)
                    filepath = helper.profile_path(self.profile.get_user())
                    if helper.write_encrypt_file(filepath, self.profile, password):
                        new_password_window.destroy()
                        Message_Window("Your password has been changed.", title="MPM")
                    else:
                        # keep the password that still opens the file on disk
                        self.profile.set_password(old_password)
                else:
                    Error_Window("Password cannot be empty.")
        
        new_pass_entry = tk.Entry(new_password_window, font=('Calibri 16'), justify=tk.LEFT, bd=2)
        helper.entry_QOF(new_pass_entry, change_password_window, "(New Password)")
        # hide what is typed, but keep the placeholder readable
        def mask_password(event):
            new_pass_entry.config(show="" if new_pass_entry.get() == "(New Password)" else "*")
        new_pass_entry.bind("<FocusIn>", mask_password, add='+')
        new_pass_entry.bind("<FocusOut>", mask_password, add='+')
        new_pass_entry.grid(row=0, column=0, sticky='NEWS',padx=5,pady=30)
            
        edit_button = tk.Button(new_password_window, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text='Edit', command=change_password_window, width=7)
        edit_button.grid(row=0, column=1, sticky='NEWS',padx=5,pady=30)

        def focusRoot(event):
            x,y = new_password_window.winfo_pointerxy()
            currentWidget = new_password_window.winfo_containing(x,y)
            if not currentWidget == new_pass_entry:
                new_password_window.focus_set()
    
        new_password_window.bind("<Button-1>", focusRoot)

    def change_username(self):
        new_user_window = tk.Toplevel(padx=5, pady=7)
        new_user_window.config(bg=colors.background)
        new_user_window.geometry("550x150")
        new_user_window.minsize(550, 150)
        new_user_window.maxsize(550, 150)
        helper.window_centering(new_user_window, 550, 150, new_user_window.winfo_screenwidth(), new_user_window.winfo_screenheight())
        new_user_window.focus_set()
        new_user_window.rowconfigure(0, weight=1)
        new_user_window.columnconfigure(0, weight=1)
        new_user_window.columnconfigure(1, weight=1)

        def username_problem(user):
            '''Returns why the new username cannot be used, or None when it is fine.'''
            if user == '(New Username)' or user == '':
                return "Username cannot be empty."
            if not helper.valid_username(user):
                return ("The name \"" + user + "\" is invalid. Usernames cannot contain any of < > : \" / \\ | ? *, " +
                        "start with '.', or end with '.' or a space.")
            if user == self.profile.get_user():
                return "\"" + user + "\" is already your username."
            old = helper.profile_path(self.profile.get_user())
            new = helper.profile_path(user)
            # on Windows "cohen" and "Cohen" are the same file, so changing only the capitals is not a conflict
            if os.path.exists(new) and not os.path.samefile(old, new):
                return "The name \"" + user + "\" already exists. Please choose a different username."
            return None

        def change_username_window():
            user = new_pass_entry.get().strip()
            problem = username_problem(user)
            if problem:
                # leave the current name unchanged and clear what was typed
                Error_Window(problem)
                new_pass_entry.delete(0, tk.END)
                new_pass_entry.insert(0, '(New Username)')
                new_user_window.focus_set()
                return
            # Confirmation_Window already waits until it is closed, so its result is ready here
            dialog = Confirmation_Window(new_user_window, 'Are you sure you want to make this change?')
            if dialog.result.get():
                old = helper.profile_path(self.profile.get_user())
                new = helper.profile_path(user)
                self.profile.set_user(user)
                os.rename(old, new)
                if helper.write_encrypt_file(new, self.profile, self.profile.get_password()):
                    new_user_window.destroy()
                    Message_Window("Your username has been changed to " + user + ".", title="MPM")
        
        new_pass_entry = tk.Entry(new_user_window, font=('Calibri 16'), justify=tk.LEFT, bd=2)
        helper.entry_QOF(new_pass_entry, change_username_window, "(New Username)")
        new_pass_entry.grid(row=0, column=0, sticky='NEWS',padx=5,pady=30)
            
        edit_button = tk.Button(new_user_window, bg=colors.accent, fg=colors.button_text, activebackground=colors.accent_active, activeforeground=colors.button_text, text='Edit', command=change_username_window, width=7)
        edit_button.grid(row=0, column=1, sticky='NEWS',padx=5,pady=30)

        def focusRoot(event):
            x,y = new_user_window.winfo_pointerxy()
            currentWidget = new_user_window.winfo_containing(x,y)
            if not currentWidget == new_pass_entry:
                new_user_window.focus_set()
    
        new_user_window.bind("<Button-1>", focusRoot)

    def local_backup(self):
        profile_dir = helper.profiles_directory()
        filepath = filedialog.asksaveasfilename(title="MPM Backup", initialdir=profile_dir, defaultextension=".enc")
        if filepath:
            helper.write_encrypt_file(filepath,self.profile,self.profile.get_password())

    def drive_backup(self):
        if not self.profile.get_drive():
            self.profile.set_drive(GoogleDriveClient())

        # save first so the backup matches what is on screen
        if not self.save_profile():
            return None
        filepath = helper.profile_path(self.profile.get_user())
        drive = self.profile.get_drive()
        file_id = drive.upload_file(root=self.root, file_path=filepath)
        return file_id
    
    def drive_reset(self):
        if self.profile.get_drive():
            self.profile.set_drive(None)
        else:
            Popup(self.root, "There is currently no Google Drive associated with this profile.")

    def determine_focus(self):
        try:
            x,y = self.root.winfo_pointerxy()
            currentWidget = self.root.winfo_containing(x,y)
            if currentWidget not in (self.search_entry,self.current_site,self.current_user,self.current_pass,self.lower_chars,self.upper_chars,self.num_chars,self.special_chars, self.new_password, self.menu_bar):
                self.display_frame.focus_set()
        except Exception as error:
            print("determine_focus: ")
            print(error)

    def edit_help(self):
        message = ("To change the username or password you log in with, go to Settings > Change Username or Settings > Change Password.\n\n" +
                   "To edit or delete a record, click it in the list. This fills in the Commands section, where you can change the " +
                   "website, email, username and password and click EDIT, or click DELETE to remove it.\n\n" +
                   "To add a new record, type a website, an email and/or a username, and a password, then click ADD. " +
                   "A record needs either an email or a username, or both.\n\n" +
                   "Right click a row to copy its password, or double click a row to copy its username.")
        Help_Window("Editing an Account", message)
    
    def password_help(self):
        message = ("The password generator at the bottom of the window creates cryptographically secure passwords. " +
                   "Each generated password is also copied to your clipboard, so you can paste it straight into the password field.\n\n" +
                   "The four optional boxes, (lower), (upper), (number) and (special), set how many lower case letters, upper case letters, " +
                   "numbers and special characters the password should have.\n\n" +
                   "For example, entering 1, 2, 3 and 4 gives a password with 1 lower case letter, 2 upper case letters, " +
                   "3 numbers and 4 special characters.\n\n" +
                   "If all four boxes are left empty, the generator creates a password 8-15 characters long " +
                   "with at least one of each type of character. Generated passwords can be up to 128 characters long.")
        Help_Window("Password Generator", message)
    
    def other_help(self):
        message = ("If your question is not answered in the other help sections, please visit https://github.com/CohenK/MPM " +
                   "for a more detailed guide on how to use this application, or email the developer at kangcohen@gmail.com.\n\n" +
                   "Thank you for using MPM.")
        Help_Window("Other", message)

    def run(self):
        self.root.mainloop()