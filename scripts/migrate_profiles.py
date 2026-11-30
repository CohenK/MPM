'''
Converts profiles saved by older versions of MPM (AES-CBC + pickle) to the current format (AES-GCM + JSON).

By default the original files are never touched: converted copies are written to a separate folder,
which you can then copy into the app's profiles folder once you have checked them.

Usage (run from the MPM project folder):

    python scripts/migrate_profiles.py C:\\ProgramData\\MPM\\profiles
    python scripts/migrate_profiles.py C:\\ProgramData\\MPM\\profiles --out C:\\Users\\me\\Desktop\\converted
    python scripts/migrate_profiles.py C:\\ProgramData\\MPM\\profiles\\Cohen.enc --in-place

You are asked for each profile's password (it is not shown while you type). Press Enter on an empty
password to skip a profile.
'''
import argparse
import getpass
import os
import sys

# let the script import the app's code when run from anywhere
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.utils import storage

def find_profiles(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += sorted(os.path.join(p, f) for f in os.listdir(p) if f.endswith('.enc'))
        elif os.path.isfile(p):
            files.append(p)
        else:
            print(f"Not found, skipping: {p}")
    return files

def convert(file_path, out_dir, in_place):
    name = os.path.basename(file_path)
    if not storage.is_legacy_file(file_path):
        print(f"{name}: already in the new format, nothing to do.")
        return 'skipped'

    if not in_place and os.path.exists(os.path.join(out_dir, name)):
        print(f"{name}: {os.path.join(out_dir, name)} already exists, not overwriting it.")
        return 'failed'

    for attempt in range(3):
        password = getpass.getpass(f"Password for {name} (Enter to skip): ")
        if password == '':
            print(f"{name}: skipped.")
            return 'skipped'
        try:
            with open(file_path, 'rb') as f:
                profile = storage.decrypt_profile(f.read(), password)
            break
        except storage.Profile_Decrypt_Error as e:
            print(f"{name}: {e}")
    else:
        print(f"{name}: giving up after 3 attempts.")
        return 'failed'

    if in_place:
        # same as logging in with the new app: keeps the original next to it as .v1.bak
        storage.load_profile_file(file_path, password)
        target = file_path
    else:
        target = os.path.join(out_dir, name)
        storage.save_profile_file(target, profile, password)

    # check the converted file opens with the same password and holds the same records
    check = storage.load_profile_file(target, password)
    if check.get_records() != profile.get_records():
        print(f"{name}: the converted file does not match the original, please keep the original.")
        return 'failed'

    sites = len({r['site'] for r in profile.get_records()})
    print(f"{name}: converted {len(profile.get_records())} records across {sites} sites -> {target}")
    return 'converted'

def main():
    parser = argparse.ArgumentParser(description="Convert old MPM profiles to the current format.")
    parser.add_argument('paths', nargs='+', help="profile files (.enc) or folders containing them")
    parser.add_argument('--out', default='converted_profiles',
                        help="folder for the converted copies (default: converted_profiles)")
    parser.add_argument('--in-place', action='store_true',
                        help="convert the files where they are, keeping each original as <name>.enc.v1.bak")
    args = parser.parse_args()

    files = find_profiles(args.paths)
    if not files:
        print("No .enc profiles found.")
        return 1
    if not args.in_place:
        os.makedirs(args.out, exist_ok=True)

    results = [convert(f, args.out, args.in_place) for f in files]
    print(f"\nDone: {results.count('converted')} converted, {results.count('skipped')} skipped, "
          f"{results.count('failed')} failed.")
    if not args.in_place and results.count('converted'):
        print(f"Check the files in {os.path.abspath(args.out)}, then copy them into the app's profiles folder.")
    return 0 if results.count('failed') == 0 else 1

if __name__ == '__main__':
    sys.exit(main())
