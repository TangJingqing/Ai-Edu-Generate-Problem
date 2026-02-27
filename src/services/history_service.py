from typing import List, Optional
from sqlalchemy import desc
from sqlalchemy.orm import Session
from exercises.db import SessionLocal
from exercises.persistence import ExerciseHistory

class HistoryService:
    def get_history_list(self, username: str, limit: int, cursor: Optional[int] = None):
        db: Session = SessionLocal()
        try:
            query = db.query(ExerciseHistory).filter(ExerciseHistory.username == username)
            
            if cursor:
                query = query.filter(ExerciseHistory.id < cursor)
                
            history = query.order_by(desc(ExerciseHistory.id))\
                .limit(limit)\
                .all()
            
            res = []
            for h in history:
                res.append({
                    "id": h.id,
                    "topic": h.topic,
                    "created_at": h.created_at.isoformat(),
                    "status": h.status,
                    "summary": h.config_snapshot
                })
            return res
        finally:
            db.close()

    def get_history_detail(self, history_id: int):
        db: Session = SessionLocal()
        try:
            h = db.query(ExerciseHistory).filter(ExerciseHistory.id == history_id).first()
            if not h:
                return None
            
            return {
                "id": h.id,
                "topic": h.topic,
                "config": h.config_snapshot,
                "content": h.generated_content,
                "status": h.status,
                "created_at": h.created_at.isoformat()
            }
        finally:
            db.close()
