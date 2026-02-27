from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from services.history_service import HistoryService

router = APIRouter(prefix="/api/history", tags=["History"])
service = HistoryService()

@router.get("")
def get_history(username: str = "guest", limit: int = 10, cursor: Optional[int] = Query(None)):
    try:
        result = service.get_history_list(username, limit, cursor)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{id}")
def get_history_detail(id: int):
    try:
        result = service.get_history_detail(id)
        if not result:
            raise HTTPException(status_code=404, detail="Not found")
        return result
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))
