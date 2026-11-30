import builtins
import collections
import datetime
import io
import json
import os
import pickle
import struct
import tempfile
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives import padding
from src.classes import Profile

'''
Profile file format (version 2):

    MAGIC (4 bytes) | iterations (4 bytes, big endian) | salt (16 bytes) | nonce (12 bytes) | AES-GCM ciphertext

The key is derived from the master password with PBKDF2-HMAC-SHA256. The header is passed to AES-GCM as
associated data, so any change to the header or the ciphertext makes decryption fail instead of returning
corrupted data. The plaintext is the profile serialized as JSON and it only ever exists in memory.
'''

MAGIC = b'MPM2'
ITERATIONS = 600_000
LEGACY_ITERATIONS = 100_000
SALT_SIZE = 16
NONCE_SIZE = 12
HEADER_SIZE = len(MAGIC) + 4 + SALT_SIZE + NONCE_SIZE
FORMAT_VERSION = 2

class Profile_Decrypt_Error(Exception):
    '''Raised when a profile cannot be decrypted, either because of a wrong password or a damaged file.'''
    pass

def derive_key(password: str, salt: bytes, iterations: int = ITERATIONS) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    return kdf.derive(password.encode())

def encrypt_profile(profile: Profile, password: str, iterations: int = ITERATIONS) -> bytes:
    data = json.dumps({'version': FORMAT_VERSION, 'profile': profile.to_dict()}).encode('utf-8')
    salt = os.urandom(SALT_SIZE)
    nonce = os.urandom(NONCE_SIZE)
    header = MAGIC + struct.pack('>I', iterations) + salt + nonce
    key = derive_key(password, salt, iterations)
    return header + AESGCM(key).encrypt(nonce, data, header)

def decrypt_profile(blob: bytes, password: str) -> Profile:
    if not blob.startswith(MAGIC):
        return decrypt_legacy_profile(blob, password)

    if len(blob) < HEADER_SIZE:
        raise Profile_Decrypt_Error("Profile file is damaged.")
    header = blob[:HEADER_SIZE]
    iterations = struct.unpack('>I', header[len(MAGIC):len(MAGIC) + 4])[0]
    salt = header[len(MAGIC) + 4:len(MAGIC) + 4 + SALT_SIZE]
    nonce = header[len(MAGIC) + 4 + SALT_SIZE:]
    key = derive_key(password, salt, iterations)
    try:
        data = AESGCM(key).decrypt(nonce, blob[HEADER_SIZE:], header)
    except InvalidTag:
        raise Profile_Decrypt_Error("Incorrect password, or the profile file is damaged.")
    try:
        content = json.loads(data.decode('utf-8'))
        return Profile.from_dict(content['profile'], password)
    except (ValueError, KeyError, TypeError):
        raise Profile_Decrypt_Error("Profile file is damaged.")

def is_legacy_file(file_path: str) -> bool:
    with open(file_path, 'rb') as f:
        return f.read(len(MAGIC)) != MAGIC

def save_profile_file(file_path: str, profile: Profile, password: str):
    '''Encrypts in memory and atomically replaces the file, so a crash never leaves plaintext or a half written file.'''
    blob = encrypt_profile(profile, password)
    directory = os.path.dirname(os.path.abspath(file_path))
    os.makedirs(directory, exist_ok=True)
    fd, temp_path = tempfile.mkstemp(dir=directory, prefix='.mpm-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, file_path)
    except BaseException:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise

def load_profile_file(file_path: str, password: str) -> Profile:
    '''Loads a profile. Profiles saved by older versions of MPM are converted to the new format, and the
    original file is kept next to it with a .v1.bak extension.'''
    with open(file_path, 'rb') as f:
        blob = f.read()
    profile = decrypt_profile(blob, password)
    if not blob.startswith(MAGIC):
        backup_path = file_path + '.v1.bak'
        if not os.path.exists(backup_path):
            with open(backup_path, 'wb') as f:
                f.write(blob)
        save_profile_file(file_path, profile, password)
    return profile

# ---------------------------------------------------------------------------------------------------------
# Legacy (version 1) profiles: AES-CBC with a PBKDF2 key (100,000 iterations) over a pickled Profile object.
# ---------------------------------------------------------------------------------------------------------

class _Legacy_Object:
    '''Stand-in for any class found in an old profile. It only keeps the attributes, so no code from the file runs.'''
    def __init__(self, *args, **kwargs):
        pass

    def __setstate__(self, state):
        if isinstance(state, dict):
            self.__dict__.update(state)

class _Legacy_Unpickler(pickle.Unpickler):
    '''Only allows the plain data types an old profile is made of. Anything else is replaced by an inert object
    (for example the Google Drive client that older versions saved inside the profile).'''
    safe_builtins = {'dict', 'list', 'set', 'tuple', 'str', 'int', 'float', 'bool', 'bytes', 'frozenset', 'object'}

    def find_class(self, module, name):
        if module == 'collections' and name in ('defaultdict', 'OrderedDict'):
            return getattr(collections, name)
        if module == 'builtins' and name in self.safe_builtins:
            return getattr(builtins, name)
        if module == 'datetime' and name in ('datetime', 'date', 'timedelta', 'timezone'):
            return getattr(datetime, name)
        if module.startswith('src.') or module.startswith('google') or module.startswith('googleapiclient'):
            return _Legacy_Object
        raise pickle.UnpicklingError(f"Unexpected type in profile file: {module}.{name}")

def decrypt_legacy_profile(blob: bytes, password: str) -> Profile:
    if len(blob) < 48 or (len(blob) - 32) % 16 != 0:
        raise Profile_Decrypt_Error("Profile file is damaged.")
    salt, iv, encrypted_data = blob[:16], blob[16:32], blob[32:]
    key = derive_key(password, salt, LEGACY_ITERATIONS)
    try:
        decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        decrypted_padded_data = decryptor.update(encrypted_data) + decryptor.finalize()
        unpadder = padding.PKCS7(algorithms.AES.block_size).unpadder()
        decrypted_data = unpadder.update(decrypted_padded_data) + unpadder.finalize()
        legacy = _Legacy_Unpickler(io.BytesIO(decrypted_data)).load()
    except Exception:
        raise Profile_Decrypt_Error("Incorrect password, or the profile file is damaged.")

    user = getattr(legacy, 'user', None)
    accounts = getattr(legacy, 'accounts', None)
    if getattr(legacy, 'password', None) != password or not isinstance(user, str) or not isinstance(accounts, dict):
        raise Profile_Decrypt_Error("Incorrect password, or the profile file is damaged.")

    profile = Profile(user, password)
    for site, credentials in accounts.items():
        for username, account_password in credentials.items():
            profile.add_record(str(site), '', str(username), str(account_password))
    return profile
