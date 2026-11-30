class Profile:
    '''A user's profile. Each record is a dict with the keys: site, email, username and password.
    A record is identified by its site, email and username, so two records cannot share all three.'''
    def __init__(self, user, password, records=None):
        self.user = user
        self.password = password
        self.records = []
        self.drive = None
        for record in records or []:
            self.add_record(record.get('site', ''), record.get('email', ''), record.get('username', ''), record.get('password', ''))

    def get_drive(self):
        return self.drive

    def set_drive(self, drive):
        self.drive = drive

    def get_user(self)->str:
        return self.user

    def get_password(self)->str:
        return self.password

    def set_user(self,user):
        self.user = user

    def set_password(self,password):
        self.password = password

    def find_record(self, site, email, username):
        for record in self.records:
            if record['site'] == site and record['email'] == email and record['username'] == username:
                return record
        return None

    def add_record(self, site, email, username, account_password)->bool:
        if self.find_record(str(site), str(email), str(username)):
            return False
        self.records.append({'site': str(site), 'email': str(email), 'username': str(username), 'password': str(account_password)})
        return True

    def update_password(self, site, email, username, new_password)->bool:
        record = self.find_record(site, email, username)
        if not record:
            return False
        record['password'] = str(new_password)
        return True

    def delete_record(self, site, email, username)->bool:
        record = self.find_record(site, email, username)
        if not record:
            return False
        self.records.remove(record)
        return True

    def get_records(self):
        '''Returns a copy of the records, sorted by site, then username, then email.'''
        return sorted((dict(record) for record in self.records), key=lambda r: (r['site'], r['username'], r['email']))

    def list_sites(self):
        return sorted({record['site'] for record in self.records})

    def get_usernames(self):
        return {record['username'] for record in self.records if record['username']}

    def get_emails(self):
        return {record['email'] for record in self.records if record['email']}

    def search(self, term):
        '''Returns the records whose username or email matches the given term exactly.'''
        return [record for record in self.get_records() if term in (record['username'], record['email'])]

    def to_dict(self):
        # the master password is never written to the file, a successful decryption already proves it is correct
        return {'user': self.user, 'records': self.get_records()}

    @classmethod
    def from_dict(cls, data, password):
        return cls(data['user'], password, data.get('records', []))
