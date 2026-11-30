from tkinter import *
import sys
from os import path, getcwd
import string
import secrets
import pyperclip
from src.utils import storage
from src.ui.custom_widget_classes import Error_Window

def entry_QOF(input, executed_function, message):
    input.insert(0, message)
    def clear_entry(event):
        if input.get() == message:
            input.delete(0, END)
    def unfocused_entry(event):
        if input.get() == "":
            input.insert(0, message)
    def entry_enter(event):
        executed_function()
    input.bind("<FocusOut>", unfocused_entry)
    input.bind("<FocusIn>", clear_entry)
    input.bind("<Return>", entry_enter)

def add_placeholder(entry, message):
    '''Shows message in an empty entry until it gets focus. Use get_entry_value and set_entry_value
    so the placeholder is never mistaken for real input.'''
    entry.placeholder = message
    def clear_placeholder(event):
        if entry.get() == message:
            entry.delete(0, END)
    def restore_placeholder(event):
        if entry.get() == "":
            entry.insert(0, message)
    entry.bind("<FocusIn>", clear_placeholder, add='+')
    entry.bind("<FocusOut>", restore_placeholder, add='+')
    entry.insert(0, message)

def get_entry_value(entry) -> str:
    value = entry.get().strip()
    if value == getattr(entry, 'placeholder', None):
        return ''
    return value

def set_entry_value(entry, value=''):
    '''Replaces the entry's text, putting the placeholder back when value is empty and the entry is not focused.'''
    entry.delete(0, END)
    if value != '':
        entry.insert(0, value)
    elif hasattr(entry, 'placeholder') and entry.focus_get() != entry:
        entry.insert(0, entry.placeholder)
    
def generate_password(lower, upper, numbers, special):
    lower_chars = string.ascii_lowercase
    upper_chars = string.ascii_uppercase
    number_chars = string.digits
    special_chars = string.punctuation
    password_chars = []

    if lower != 0 or upper != 0 or numbers != 0 or special != 0:
        password_chars = (  [secrets.choice(lower_chars) for n in range(lower)] + 
                            [secrets.choice(upper_chars) for n in range(upper)] + 
                            [secrets.choice(number_chars) for n in range(numbers)] + 
                            [secrets.choice(special_chars) for n in range(special)])
    else:
        fill = secrets.SystemRandom().randint(8,15)
        all_chars = lower_chars + upper_chars + number_chars + special_chars
        password_chars = ([secrets.choice(lower_chars) for n in range(1)] + 
                        [secrets.choice(upper_chars) for n in range(1)] + 
                        [secrets.choice(number_chars) for n in range(1)] + 
                        [secrets.choice(special_chars) for n in range(1)] +
                        [ secrets.choice(all_chars) for n in range(fill-4)])

    secrets.SystemRandom().shuffle(password_chars)
    return ''.join(password_chars)

MAX_GENERATED_LENGTH = 128

def generate_pass(numLower, numUpper, numNumber, numSpecial, newPass, screen_width, screen_height):
    too_long_message = ("MPM does not support generating passwords longer than " + str(MAX_GENERATED_LENGTH) +
                        " characters. Please enter smaller numbers.")
    # check the size before converting, very long numbers would freeze the app while building the password
    for entry in (numLower, numUpper, numNumber, numSpecial):
        text = entry.get().strip()
        if text.isdigit() and len(text) > len(str(MAX_GENERATED_LENGTH)):
            Error_Window(too_long_message)
            return
    lower = 0
    upper = 0
    num = 0
    special = 0
    def reset_entry(entry, message):
        entry.delete(0,END)
        entry.insert(0,message)

    if numLower.get() == '(lower)':
        pass
    else:
        if numLower.get().strip().isdigit():
            lower = int(numLower.get())
            reset_entry(numLower,'(lower)')
        else:
            Error_Window("One or more inputs are not positive integers.")
            reset_entry(numLower,'(lower)')
            return
    if numUpper.get() == '(upper)':
        pass
    else:
        if numUpper.get().strip().isdigit():
            upper = int(numUpper.get())
            reset_entry(numUpper,'(upper)')
        else:
            Error_Window("One or more inputs are not positive integers.")
            reset_entry(numUpper,'(upper)')
            return
    if numNumber.get() == '(number)':
        pass
    else:
        if numNumber.get().strip().isdigit():
            num = int(numNumber.get())
            reset_entry(numNumber,'(number)')
        else:
            Error_Window("One or more inputs are not positive integers.")
            reset_entry(numNumber,'(number)')
            return
    if numSpecial.get() == '(special)':
        pass
    else:
        if numSpecial.get().strip().isdigit():
            special = int(numSpecial.get())
            reset_entry(numSpecial,'(special)')
        else:
            Error_Window("One or more inputs are not positive integers.")
            reset_entry(numSpecial,'(special)')
            return
    if lower + upper + num + special > MAX_GENERATED_LENGTH:
        Error_Window(too_long_message)
        return
    generatedPassword = generate_password(lower, upper, num, special)
    newPass.delete(0, END)
    newPass.insert(0, generatedPassword)
    pyperclip.copy(generatedPassword)

def window_centering(window, ww, wh, sw, sh):
    window_x=(sw/2)-(ww/2)
    window_y=(sh/2)-(wh/2)
    window.geometry(f'{ww}x{wh}+{int(window_x)}+{int(window_y)}')

def unfocus_entry(window, entry):

    def clickOutside(event):
        x,y = window.winfo_pointerxy()
        currentWidget = window.winfo_containing(x,y)
        if not currentWidget == entry:
            window.focus_set()
    
    window.bind("<Button-1>", clickOutside)

def resource_path(file_name):
    if getattr(sys, 'frozen', False):
        application_path = path.dirname(sys.executable)
    else:
        try:
            app_full_path = path.realpath(__file__)
            application_path = path.dirname(path.dirname(app_full_path))
        except NameError:
            application_path = getcwd()

    full_path = path.join(application_path, file_name)
    return full_path

def app_directory() -> str:
    '''The folder the app runs from: the folder holding MPM.exe, or the project folder holding MPM.py.'''
    if getattr(sys, 'frozen', False):
        return path.dirname(sys.executable)
    return path.dirname(path.dirname(path.dirname(path.realpath(__file__))))

def profiles_directory() -> str:
    '''Profiles are saved in a profiles folder inside the app's own folder.'''
    return path.join(app_directory(), "profiles")

def valid_username(user: str) -> bool:
    '''Profile names become file names, so only allow characters that cannot leave the profiles folder.'''
    forbidden = set('<>:"/\\|?*')
    return (0 < len(user) <= 64 and not user.startswith(".") and not user.endswith((".", " "))
            and not any(c in forbidden or ord(c) < 32 for c in user))

def profile_path(user: str) -> str:
    if not valid_username(user):
        raise ValueError("Invalid profile name.")
    return path.join(profiles_directory(), user + ".enc")

def write_encrypt_file(file_path: str, profile, password: str) -> bool:
    try:
        storage.save_profile_file(file_path, profile, password)
        return True
    except OSError:
        Error_Window("Unable to save the profile, please check that the profiles folder is writable.")
        return False

def read_decrypt_file(file_path: str, password: str):
    try:
        return storage.load_profile_file(file_path, password)
    except storage.Profile_Decrypt_Error as e:
        Error_Window(str(e))
    except OSError:
        Error_Window("Unable to read the profile file.")
    return None
