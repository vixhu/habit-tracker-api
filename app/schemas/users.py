from pydantic import BaseModel

class UserCreate(BaseModel):
    username : str
    email : str
    password : str
    
class UserUpdate(BaseModel):
    id : int
    username : str
    email : str
    first_name : str
    last_name : str
    avatar_url : str
    timezone : str