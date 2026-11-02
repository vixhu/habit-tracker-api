from app.schemas.habit_schedule import HabitScheduleCreate
from app.schemas.habit_schedule import HabitScheduleReplace
from app.schemas.habit_schedule import HabitScheduleUpdate
from app.services.validation_service import get_validation_service
from app.services.validation_service import ValidationService
from app.services.habit_service import get_habit_service
from app.services.habit_service import HabitService
from app.models.habit_schedules import HabitSchedule
from app.models.habits import Habit
from app.schemas.habits import HabitUpdate
from fastapi import HTTPException
from app.services.user_service import get_user_service
from fastapi import Depends
from database import get_db
from datetime import datetime
from datetime import timezone
from app.services.user_service import UserService
from sqlalchemy import or_
from sqlalchemy.orm import Session

class HabitScheduleService:
    def __init__(self, 
        db : Session,
        user_service : UserService,
        habit_service : HabitService,
        validation_service : ValidationService):

        self.db = db
        self.user_service = user_service
        self.habit_service = habit_service
        self.validation_service = validation_service

    def create_habit_schedule(self, habit_schedule : HabitScheduleCreate, token):
        user_id = self.user_service.token_service.verify_access_token(token)
        user = self.user_service.get_user_by_id(int(user_id))
        self.validation_service.validate_schedule_days(habit_schedule.day_of_week)
        self.validation_service.validate_schedule_time(habit_schedule.target_time)
        habit = self.validation_service.check_if_user_habit_exists(habit_schedule.habit_id, token)

        now = datetime.now(timezone.utc)
        new_habit_schedule = HabitSchedule(
            habit_id = habit.id,
            day_of_week = habit_schedule.day_of_week,
            target_time = habit_schedule.target_time,
            is_active = True,
            created_at = now,
            created_by = user.id,
            updated_at = now,
            updated_by = user.id,
        )
        self.db.add(new_habit_schedule)
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit schedule created successfully"
        }

    def get_all_habit_schedules(self, token):
        user = self.user_service.get_user_from_token(token)
        habit_schedules = self.db.query(HabitSchedule).filter(HabitSchedule.user_id == user.id).all()
        if habit_schedules is None:
            raise HTTPException(status_code=404, detail="No habit schedules found")
        return habit_schedules
    
    def get_habit_schedule_by_id(self, id, token):
        user = self.user_service.get_user_from_token(token)
        habit_schedule = self.validation_service.check_if_user_habit_schedule_exists(id, token)
        return habit_schedule
        
    def update_schedule(self, habit_schedule : HabitScheduleUpdate, token):
        user = self.user_service.get_user_from_token(token)
        self.validation_service.validate_schedule(habit_schedule)
        self.validation_service.check_if_user_habit_exists(habit_schedule.habit_id, token)
        habit_schedule_data = self.validation_service.check_if_user_habit_schedule_exists(habit_schedule.id, token)

        habit_schedule_data.id = habit_schedule.id
        habit_schedule_data.day_of_week = habit_schedule.day_of_week
        habit_schedule_data.target_time = habit_schedule.target_time
        habit_schedule_data.is_active = habit_schedule.is_active
        habit_schedule_data.updated_at = datetime.now(timezone.utc)
        habit_schedule_data.updated_by = user.id

        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit schedule updated successfully"
        }

    def replace_habit_schedules(self, habit_schedule: HabitScheduleReplace, token):
        user = self.user_service.get_user_from_token(token)

        try:
            habit = self.validation_service.check_if_user_habit_exists(habit_schedule.habit_id, token)

            seen_slots = set()

            for schedule in habit_schedule.schedules:
                self.validation_service.validate_schedule(schedule)

                slot = (schedule.day_of_week, schedule.target_time)

                if slot in seen_slots:
                    raise HTTPException(status_code=400,detail="Duplicate habit schedule")

                seen_slots.add(slot)

            self.db.query(HabitSchedule).filter(HabitSchedule.habit_id == habit.id).delete(synchronize_session=False)

            now = datetime.now(timezone.utc)

            for schedule in habit_schedule.schedules:
                self.db.add(
                    HabitSchedule(
                        habit_id=habit.id,
                        day_of_week=schedule.day_of_week,
                        target_time=schedule.target_time,
                        is_active=schedule.is_active,
                        created_at=now,
                        created_by=user.id,
                        updated_at=now,
                        updated_by=user.id
                    )
                )

            self.db.commit()

        except Exception:
            self.db.rollback()
            raise

        return {
            "status": "success",
            "message": "Habit schedule replaced successfully"
        }
        
    def delete_schedule(self, id, token):
        user = self.user_service.get_user_from_token(token)
        self.validation_service.check_if_user_habit_schedule_exists(id, token)
        habit_schedule_data = self.validation_service.check_if_user_habit_schedule_exists(id, token)
        self.db.delete(habit_schedule_data)
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit schedule deleted successfully"
        }
        
    def get_schedules_habits_for_a_date(self, date : datetime, token):
        user = self.user_service.get_user_from_token(token)
        schedule_date = self.validation_service.validate_schedule_date(date)

        habit_schedules = self.db.query(HabitSchedule).join(
            Habit, Habit.id == HabitSchedule.habit_id
        ).filter(
            Habit.user_id == user.id,
            Habit.is_active == True,
            Habit.is_archived == False,
            Habit.start_date <= schedule_date,
            or_(Habit.end_date.is_(None), Habit.end_date >= schedule_date),
            HabitSchedule.day_of_week == schedule_date.weekday(),
            HabitSchedule.is_active == True,
        ).all()

        if not habit_schedules:
            raise HTTPException(status_code=404, detail="No habit schedules found")

        return habit_schedules

def get_habit_schedule_service(
    db : Session = Depends(get_db),
    user_service : UserService = Depends(get_user_service),
    habit_service : HabitService = Depends(get_habit_service),
    validation_service : ValidationService = Depends(get_validation_service)) -> HabitScheduleService:
    
    return HabitScheduleService(db, user_service, habit_service, validation_service)