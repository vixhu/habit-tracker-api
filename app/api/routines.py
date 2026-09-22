from fastapi import APIRouter, Depends, Query

from app.schemas.routines import RoutineCreate, RoutineUpdate
from app.services.routine_service import RoutineService, get_routine_service
from app.services.token_service import get_bearer_token


router = APIRouter(prefix="/routines", tags=["Routines API"])


@router.get("/")
async def get_all_routines(
    page: int | None = Query(default=None, ge=1),
    limit: int | None = Query(default=None, ge=1, le=100),
    token: str = Depends(get_bearer_token),
    routine_service: RoutineService = Depends(get_routine_service),
):
    return await routine_service.get_all_routines(token, page=page, limit=limit)


@router.post("/")
async def create_routine(
    routine_data: RoutineCreate,
    token: str = Depends(get_bearer_token),
    routine_service: RoutineService = Depends(get_routine_service),
):
    return await routine_service.create_routine(routine_data, token)


@router.put("/{routine_id}")
async def update_routine(
    routine_id: int,
    routine_data: RoutineUpdate,
    token: str = Depends(get_bearer_token),
    routine_service: RoutineService = Depends(get_routine_service),
):
    return await routine_service.update_routine(routine_id, routine_data, token)


@router.delete("/{routine_id}")
async def delete_routine(
    routine_id: int,
    token: str = Depends(get_bearer_token),
    routine_service: RoutineService = Depends(get_routine_service),
):
    return await routine_service.delete_routine(routine_id, token)
