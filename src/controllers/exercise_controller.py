from fastapi import APIRouter, HTTPException
from exercises.models import ExerciseGenerationRequest
from services.exercise_service import ExerciseService

router = APIRouter(prefix="/api/exercises", tags=["Exercises"])
service = ExerciseService()

@router.post("/generate")
async def generate_exercises(req: ExerciseGenerationRequest):
    """
    同步生成习题。
    """
    try:
        config = req.model_dump()
        result = await service.generate_exercises(config)
        if result:
            return result
        else:
            raise HTTPException(status_code=500, detail="Generation failed - no output produced")
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))
