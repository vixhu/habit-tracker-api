from datetime import date

from fastapi import APIRouter, Depends

from app.schemas.habit_completions import (
    HabitCompletionCreate,
    HabitCompletionResponse,
    HabitCompletionUpdate,
)
from app.schemas.users import MessageResponse
from app.services.habit_completion_service import (
    HabitCompletionService,
    get_habit_completion_service,
)
from app.services.token_service import get_bearer_token

router = APIRouter(tags=["Habit Completions"])


@router.post("/habit-completions", response_model=MessageResponse, status_code=201)
async def complete_habit(
    habit_completion_data: HabitCompletionCreate,
    token: str = Depends(get_bearer_token),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.complete_habit(habit_completion_data, token)


@router.delete("/habit-completions/{completion_id}", response_model=MessageResponse)
async def undo_habit_completion(
    completion_id: int,
    token: str = Depends(get_bearer_token),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.undo_habit_completion(completion_id, token)


@router.put("/habit-completions/{completion_id}", response_model=MessageResponse)
async def update_habit_completion(
    completion_id: int,
    habit_completion_data: HabitCompletionUpdate,
    token: str = Depends(get_bearer_token),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    payload = habit_completion_data.model_copy(update={"id": completion_id})
    return await habit_completion_service.update_habit_completion(payload, token)


@router.get(
    "/habit-completions/date/{completion_date}",
    response_model=list[HabitCompletionResponse],
)
async def list_completions_by_date(
    completion_date: date,
    token: str = Depends(get_bearer_token),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.list_completions_by_date(
        completion_date, token
    )


@router.get(
    "/habit-completions/daily/{completion_date}",
    response_model=list[HabitCompletionResponse],
    include_in_schema=False,
)
async def list_daily_completions(
    completion_date: date,
    token: str = Depends(get_bearer_token),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.get_daily_completions(completion_date, token)


@router.get(
    "/habits/{habit_id}/completions", response_model=list[HabitCompletionResponse]
)
async def list_habit_completions(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.list_habit_completions(habit_id, token)


@router.get("/habit-completions", response_model=list[HabitCompletionResponse])
async def list_completions_by_date_range(
    from_date: date,
    to_date: date,
    token: str = Depends(get_bearer_token),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.get_completions_by_date_range(
        from_date, to_date, token
    )
