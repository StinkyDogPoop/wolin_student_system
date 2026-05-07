from sqlalchemy.orm import Session
from models.envent import Envent
from datetime import datetime
def add_envent(db: Session, envent_content: str,envent_time:str):
    try:
        envent=Envent(envent_content=envent_content,envent_time=envent_time)
        db.add(envent)
        db.commit()
        db.refresh(envent)
        return envent
    except Exception as e:
        return False