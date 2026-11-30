import tkinter as tk
from tkinter import filedialog
from src.utils import helper
from src.utils.google_drive_util import GoogleDriveClient
import pyperclip
from src.classes import Profile
import os
from src.ui.custom_widget_classes import Popup, Error_Window, Confirmation_Window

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
        self.primary_color = '#226666'
        self.primary_lighter = "#407F7F"
        self.primary_light = '#669999'
        self.primary_darker = '#0D4D4D'
        self.primary_dark = '#003333'

        self.secondary_color = '#2E4172'
        self.secondary_light = '#7887AB'
        self.secondary_lighter = '#4F628E'
        self.secondary_darker = '#162955'
        self.secondary_dark = '#061539'

        self.thirtiary_color = '#AA6C39'
        self.thirtiary_light = '#D49A6A'
        self.thirtiary_dark = '#804515'
        self.insert_records(self.profile.get_records())

    def get_current_fields(self):
        return (self.current_site.get().strip(), self.current_email.get().strip(),
                self.current_user.get().strip(), self.current_pass.get().strip())

    def set_current_fields(self, site, email, username, password):
        self.current_site.insert(0, site)
        self.current_email.insert(0, email)
        self.current_user.insert(0, username)
        self.current_pass.insert(0, password)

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
            self.current_site.delete(0, tk.END)
            self.current_email.delete(0, tk.END)
            self.current_user.delete(0, tk.END)
            self.current_pass.delete(0, tk.END)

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
        self.current_site.delete(0, tk.END)
        self.current_email.delete(0, tk.END)
        self.current_user.delete(0, tk.END)
        self.current_pass.delete(0, tk.END)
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
        self.current_site.delete(0,tk.END)
        self.current_email.delete(0,tk.END)
        self.current_user.delete(0,tk.END)
        self.current_pass.delete(0,tk.END)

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
    
    def user_logout(self):
        self.root.config(menu=None)
        self.menu_bar.destroy()
        self.save_profile()
        self.display_frame.destroy()
        print("logging out")
        self.callback()

    def save_profile(self):
        filepath = helper.profile_path(self.profile.get_user())
        password = self.profile.get_password()
        return helper.write_encrypt_file(filepath, self.profile ,password)
    
    def exit_app(self):
        print("exiting")
        self.save_profile()
        self.root.destroy()

    def change_password(self):
        new_password_window = tk.Toplevel(padx=5, pady=7)
        new_password_window.config(bg=self.primary_color)
        new_password_window.geometry("550x150")
        new_password_window.minsize(550, 150)
        new_password_window.maxsize(550, 150)
        helper.window_centering(new_password_window, 550, 150, new_password_window.winfo_screenwidth(), new_password_window.winfo_screenheight())
        new_password_window.focus_set()
        new_password_window.rowconfigure(0, weight=1)
        new_password_window.columnconfigure(0, weight=1)
        new_password_window.columnconfigure(1, weight=1)

        def change_password_window():
            dialog = Confirmation_Window(self.root, 'Are you sure you want to make this change?')
            self.root.wait_window(dialog)
            if dialog.result.get():
                password = new_pass_entry.get().strip()
                if password != '(New Password)' and password != '':
                    self.profile.set_password(password)
                    filepath = helper.profile_path(self.profile.get_user())
                    helper.write_encrypt_file(filepath, self.profile, password)
                    new_password_window.destroy() 
                else:
                    Error_Window("Password cannot be empty.")
        
        new_pass_entry = tk.Entry(new_password_window, font=('Calibri 16'), justify=tk.LEFT, bd=2)
        helper.entry_QOF(new_pass_entry, change_password_window, "(New Password)")
        new_pass_entry.grid(row=0, column=0, sticky='NEWS',padx=5,pady=30)
            
        edit_button = tk.Button(new_password_window, bg=self.thirtiary_light, fg='black', activebackground=self.thirtiary_color, activeforeground='black', text='Edit', command=change_password_window, width=7)
        edit_button.grid(row=0, column=1, sticky='NEWS',padx=5,pady=30)

        def focusRoot(event):
            x,y = new_password_window.winfo_pointerxy()
            currentWidget = new_password_window.winfo_containing(x,y)
            if not currentWidget == new_pass_entry:
                new_password_window.focus_set()
    
        new_password_window.bind("<Button-1>", focusRoot)
        new_password_window.mainloop()

    def change_username(self):
        new_user_window = tk.Toplevel(padx=5, pady=7)
        new_user_window.config(bg=self.primary_color)
        new_user_window.geometry("550x150")
        new_user_window.minsize(550, 150)
        new_user_window.maxsize(550, 150)
        helper.window_centering(new_user_window, 550, 150, new_user_window.winfo_screenwidth(), new_user_window.winfo_screenheight())
        new_user_window.focus_set()
        new_user_window.rowconfigure(0, weight=1)
        new_user_window.columnconfigure(0, weight=1)
        new_user_window.columnconfigure(1, weight=1)

        def change_username_window():
            dialog = Confirmation_Window(self.root, 'Are you sure you want to make this change?')
            self.root.wait_window(dialog)
            if dialog.result.get():
                user = new_pass_entry.get().strip()
                if user == '(New Username)' or user == '':
                    Error_Window("Username cannot be empty.")
                elif not helper.valid_username(user):
                    Error_Window("Usernames cannot contain any of < > : \" / \\ | ? *, start with '.', or end with '.' or a space.")
                elif os.path.exists(helper.profile_path(user)):
                    Error_Window("This user already exists.")
                else:
                    old = helper.profile_path(self.profile.get_user())
                    new = helper.profile_path(user)
                    self.profile.set_user(user)
                    os.rename(old, new)
                    helper.write_encrypt_file(new, self.profile, self.profile.get_password())
                    new_user_window.destroy() 
        
        new_pass_entry = tk.Entry(new_user_window, font=('Calibri 16'), justify=tk.LEFT, bd=2)
        helper.entry_QOF(new_pass_entry, change_username_window, "(New Username)")
        new_pass_entry.grid(row=0, column=0, sticky='NEWS',padx=5,pady=30)
            
        edit_button = tk.Button(new_user_window, bg=self.thirtiary_light, fg='black', activebackground=self.thirtiary_color, activeforeground='black', text='Edit', command=change_username_window, width=7)
        edit_button.grid(row=0, column=1, sticky='NEWS',padx=5,pady=30)

        def focusRoot(event):
            x,y = new_user_window.winfo_pointerxy()
            currentWidget = new_user_window.winfo_containing(x,y)
            if not currentWidget == new_pass_entry:
                new_user_window.focus_set()
    
        new_user_window.bind("<Button-1>", focusRoot)
        new_user_window.mainloop()

    def local_backup(self):
        profile_dir = helper.resource_path('profiles/')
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
            Popup(self.root, "There is currently no Google Drive associated with this profile.", width=650)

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
        help = tk.Toplevel()
        help.overrideredirect(True)
        help.config(background=self.primary_light)
        help.minsize(750,500)
        help.maxsize(750,500)
        helper.window_centering(help,500,75,help.winfo_screenwidth(),help.winfo_screenheight())
        help.grid_rowconfigure(0, weight=1)
        help.grid_rowconfigure(1,weight=1)
        help.grid_columnconfigure(0, weight=1)
        message = ("To edit your main account go to Settings > Edit Password or Settings > Edit Username, \n " +
                   "To edit each individual site, email, username and/or password, please select them from the list and this will \n" + 
                   "auto populate the commands section where you can make edits and/or deletion by clicking the respective buttons. \n" + 
                   "You can also type in a brand new site, email and/or username, and password and use the \"add\" button to add a brand new record. \n" +
                   "Right click a row to copy its password, or double click a row to copy its username.")
        tk.Label(help, text=message, bg=self.primary_light, fg=self.secondary_dark).grid(row=0, column=0)
        tk.Button(help, text="OK", font=['Calibri','12'], bg=self.thirtiary_light, fg='black', activebackground=self.thirtiary_color, activeforeground='black',command=lambda event: help.destroy()).grid(row=1, column=0)
    
    def password_help(self):
        help = tk.Toplevel()
        help.overrideredirect(True)
        help.config(background=self.primary_light)
        help.minsize(750,500)
        help.maxsize(750,500)
        helper.window_centering(help,500,75,help.winfo_screenwidth(),help.winfo_screenheight())
        help.grid_rowconfigure(0, weight=1)
        help.grid_rowconfigure(1,weight=1)
        help.grid_columnconfigure(0, weight=1)
        message = ("Included in this application is a password generation feature located at the bottom, \n " +
                   "passwords generated from this tool are cryptographically secure and automatically added \n" + 
                   "to your clipboard, so you can just paste this into the password field in the above section \n" +
                   "to use them. There are three optional fields in the password generation tool section labeled: \n" + 
                   "lower, upper, number, and special. These corresponds to the number of these respective characters \n" + 
                   "that you would like to include in the password that you generate. \n \n" + 
                   "For example if at the time of the generate button being clicked there is a: \n" +
                   " 1, 2, 3 and 4 in the respective fields, the generated password will have: \n" + 
                   "1 lower case, 2 upper case, 3 numbers and 4 special characters. \n" +
                   "If no input is present the generator will randomly generate a password that \n" + 
                   "is 8-15 characters long and include at least 1 of each type of character.")
        tk.Label(help, text=message, bg=self.primary_light, fg=self.secondary_dark).grid(row=0, column=0)
        tk.Button(help, text="OK", font=['Calibri','12'], bg=self.thirtiary_light, fg='black', activebackground=self.thirtiary_color, activeforeground='black',command=lambda event: help.destroy()).grid(row=1, column=0)
    
    def other_help(self):
        help = tk.Toplevel()
        help.overrideredirect(True)
        help.config(background=self.primary_light)
        help.minsize(750,500)
        help.maxsize(750,500)
        helper.window_centering(help,500,75,help.winfo_screenwidth(),help.winfo_screenheight())
        help.grid_rowconfigure(0, weight=1)
        help.grid_rowconfigure(1,weight=1)
        help.grid_columnconfigure(0, weight=1)
        message = ("If there are any other questions that have not been answered in the other help sections \n" + 
                   "please visit https://github.com/CohenK/PassMan for a more detailed explanation guide on how \n" + 
                   "to use this application or email the developer at kangcohen@gmail.com, thank you for using MPM.")
        tk.Label(help, text=message, bg=self.primary_light, fg=self.secondary_dark).grid(row=0, column=0)
        tk.Button(help, text="OK", font=['Calibri','12'], bg=self.thirtiary_light, fg='black', activebackground=self.thirtiary_color, activeforeground='black',command=lambda event: help.destroy()).grid(row=1, column=0)

    def run(self):
        self.root.mainloop()