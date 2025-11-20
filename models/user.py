from models.database import users_collection
from werkzeug.security import generate_password_hash, check_password_hash
from bson.objectid import ObjectId

class User:
    def __init__(self, username, email, password):
        self.username = username
        self.email = email
        self.password = generate_password_hash(password)

    @staticmethod
    def create_user(username, email, password):
        user = User(username, email, password)
        user_data = {
            'username': user.username,
            'email': user.email,
            'password': user.password
        }
        result = users_collection.insert_one(user_data)
        return str(result.inserted_id)

    @staticmethod
    def find_by_email(email):
        return users_collection.find_one({'email': email})

    @staticmethod
    def find_by_username(username):
        return users_collection.find_one({'username': username})

    @staticmethod
    def verify_password(stored_password, provided_password):
        return check_password_hash(stored_password, provided_password)
