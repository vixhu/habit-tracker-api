from fastapi import APIRouter

router = APIRouter(prefix="/habit-completion", tags=["Habit Completion API"])

@router.post("/")
