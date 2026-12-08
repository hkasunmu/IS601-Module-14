
import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Base, Calculation, User
from app.schemas import CalculationCreate, CalculationRead
from app.calculation_factory import CalculationFactory
from app.security import hash_password


@pytest.mark.parametrize(
    "operation,a,b,expected",
    [
        ("Add", 10, 5, 15),
        ("Sub", 10, 5, 5),
        ("Multiply", 10, 5, 50),
        ("Divide", 10, 5, 2),
    ],
)
def test_calculation_operations(operation, a, b, expected):
    calculation = CalculationCreate(
        a=a,
        b=b,
        type=operation,
    )

    result = CalculationFactory.calculate(calculation)

    assert result == pytest.approx(expected)


def test_division_by_zero():
    with pytest.raises(ValidationError):
        CalculationCreate(a=10, b=0, type="Divide")


def test_invalid_operation():
    with pytest.raises(ValidationError):
        CalculationCreate(a=10, b=5, type="Invalid")


def test_missing_fields():
    with pytest.raises(ValidationError):
        CalculationCreate(a=10, type="Add")


def test_calculation_read():
    calculation = CalculationRead(
        id=1,
        a=10,
        b=5,
        type="Add",
        result=15,
    )

    assert calculation.id == 1
    assert calculation.result == 15


def test_save_calculation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:

        user = User(
            username="calculation_test",
            email="calculation_test@example.com",
            password_hash=hash_password("TestPassword123!"),
        )

        session.add(user)
        session.flush()

        data = CalculationCreate(
            a=10,
            b=5,
            type="Add",
        )

        calculation = Calculation(
            user_id=user.id,
            a=data.a,
            b=data.b,
            type=data.type,
            result=CalculationFactory.calculate(data),
        )

        session.add(calculation)
        session.commit()
        session.refresh(calculation)

        assert calculation.id is not None
        assert calculation.user_id == user.id
        assert calculation.a == 10
        assert calculation.b == 5
        assert calculation.type == "Add"
        assert calculation.result == pytest.approx(15)

    engine.dispose()
