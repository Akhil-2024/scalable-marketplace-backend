import os
from datetime import datetime, timedelta, timezone
import bcrypt
import jwt


def secret():
    value=os.getenv("JWT_SECRET","")
    if len(value.encode())<32:
        raise RuntimeError("JWT_SECRET must have at least 32 bytes")
    return value


def hash_password(password):
    data=password.encode()
    if not 12<=len(data)<=72:
        raise ValueError("password must be 12..72 UTF-8 bytes")
    return bcrypt.hashpw(data,bcrypt.gensalt()).decode()


def verify_password(password, hashed):
    try:
        return bcrypt.checkpw(password.encode(),hashed.encode())
    except ValueError:
        return False


def issue(user_id):
    now=datetime.now(timezone.utc)
    return jwt.encode({"sub":str(user_id),"iat":now,"exp":now+timedelta(hours=2),"iss":"marketplace"},secret(),algorithm="HS256")


def subject(token):
    claims=jwt.decode(token,secret(),algorithms=["HS256"],issuer="marketplace",
                      options={"require":["exp","sub","iat","iss"]})
    return int(claims["sub"])
