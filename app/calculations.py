
from math import isfinite

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.calculation_factory import CalculationFactory
from app.models import Calculation
from app.schemas import CalculationCreate, CalculationRead
from app.users import get_session
from app.jwt_routes import get_current_user


router = APIRouter(
    prefix="/calculations",
    tags=["Calculations"]
)


def get_owned_calculation(
    calculation_id: int,
    user_id: int,
    session: Session,
):
    calculation = session.scalar(
        select(Calculation).where(
            Calculation.id == calculation_id,
            Calculation.user_id == user_id,
        )
    )

    if calculation is None:
        raise HTTPException(
            status_code=404,
            detail="Calculation not found",
        )

    return calculation


def calculate_result(data: CalculationCreate):
    try:
        result = CalculationFactory.calculate(data)
    except (ArithmeticError, ValueError):
        raise HTTPException(
            status_code=422,
            detail="Invalid calculation",
        )

    if not isfinite(result):
        raise HTTPException(
            status_code=422,
            detail="Calculation result is too large",
        )

    return result


# BROWSE: Retrieve all calculations for the logged-in user
@router.get("", response_model=list[CalculationRead])
def browse_calculations(
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
):
    return session.scalars(
        select(Calculation)
        .where(Calculation.user_id == current_user["id"])
        .order_by(Calculation.id)
    ).all()


# READ: Retrieve one calculation
@router.get("/{calculation_id}", response_model=CalculationRead)
def read_calculation(
    calculation_id: int,
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
):
    return get_owned_calculation(
        calculation_id,
        current_user["id"],
        session,
    )


# ADD: Create a new calculation
@router.post(
    "",
    response_model=CalculationRead,
    status_code=status.HTTP_201_CREATED,
)
def add_calculation(
    data: CalculationCreate,
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
):
    result = calculate_result(data)

    calculation = Calculation(
        user_id=current_user["id"],
        a=data.a,
        b=data.b,
        type=data.type,
        result=result,
    )

    session.add(calculation)
    session.commit()
    session.refresh(calculation)

    return calculation


# EDIT: Update an existing calculation
@router.put(
    "/{calculation_id}",
    response_model=CalculationRead,
)
def edit_calculation(
    calculation_id: int,
    data: CalculationCreate,
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
):
    calculation = get_owned_calculation(
        calculation_id,
        current_user["id"],
        session,
    )

    result = calculate_result(data)

    calculation.a = data.a
    calculation.b = data.b
    calculation.type = data.type
    calculation.result = result

    session.commit()
    session.refresh(calculation)

    return calculation


# DELETE: Remove an existing calculation
@router.delete(
    "/{calculation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_calculation(
    calculation_id: int,
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
):
    calculation = get_owned_calculation(
        calculation_id,
        current_user["id"],
        session,
    )

    session.delete(calculation)
    session.commit()

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )
