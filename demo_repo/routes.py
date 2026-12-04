from auth import authenticate

def login(payload, users):
    if authenticate(payload['username'], payload['password'], users):
        return {'status': 200}
    return {'status': 401}
