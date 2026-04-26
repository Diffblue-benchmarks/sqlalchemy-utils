import pytest
from decimal import Decimal
from unittest.mock import patch

import sqlalchemy as sa
from sqlalchemy.orm import Session
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.dialects.postgresql import ARRAY

try:
    from sqlalchemy.orm import DeclarativeBase as _DeclarativeBase

    class Base(_DeclarativeBase):
        pass

except ImportError:
    from sqlalchemy.orm import declarative_base

    Base = declarative_base()

import sqlalchemy_utils.asserts as asserts_module
from sqlalchemy_utils.asserts import (
    _repeated_value,
    _expected_exception,
    assert_nullable,
    assert_non_nullable,
    assert_max_length,
    assert_min_value,
    assert_max_value,
)


class User(Base):
    __tablename__ = "assert_test_user"
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(200), nullable=True)
    email = sa.Column(sa.String(255), nullable=False)
    score = sa.Column(sa.Integer, nullable=True)


@pytest.fixture(scope="module")
def engine():
    e = sa.create_engine("sqlite://")
    Base.metadata.create_all(e)
    yield e
    Base.metadata.drop_all(e)


@pytest.fixture
def db_session(engine):
    session = Session(engine)
    yield session
    session.rollback()
    session.query(User).delete()
    session.commit()
    session.close()


@pytest.fixture
def user(db_session):
    u = User(id=1, name="John", email="john@example.com", score=10)
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)
    return u


class TestRepeatedValue:
    def test_returns_string_for_non_array_string_type(self):
        assert _repeated_value(sa.String()) == "a"

    def test_returns_string_for_non_array_integer_type(self):
        assert _repeated_value(sa.Integer()) == "a"

    def test_returns_list_with_zero_for_array_of_integer(self):
        assert _repeated_value(ARRAY(sa.Integer)) == [0]

    def test_returns_list_with_string_for_array_of_string(self):
        assert _repeated_value(ARRAY(sa.String)) == ["a"]

    def test_returns_list_with_decimal_for_array_of_numeric(self):
        assert _repeated_value(ARRAY(sa.Numeric)) == [Decimal("0")]

    def test_raises_type_error_for_unknown_array_item_type(self):
        with pytest.raises(TypeError, match="Unknown array item type"):
            _repeated_value(ARRAY(sa.Date))


class TestExpectedExceptionType:
    def test_returns_data_error_for_string_type(self):
        assert _expected_exception(sa.String()) is DataError

    def test_returns_integrity_error_for_array_type(self):
        assert _expected_exception(ARRAY(sa.String)) is IntegrityError


class TestUpdateField:
    def test_updates_field_value(self, user, db_session):
        asserts_module._update_field(user, "name", "Jane")
        result = db_session.execute(
            sa.text("SELECT name FROM assert_test_user WHERE id=1")
        ).fetchone()
        assert result[0] == "Jane"


class TestExpectSuccessfulUpdate:
    def test_does_not_raise_for_valid_update(self, user):
        asserts_module._expect_successful_update(user, "name", "New Name", IntegrityError)

    def test_asserts_false_when_update_raises_reraise_exc(self, user):
        with patch.object(
            asserts_module,
            "_update_field",
            side_effect=IntegrityError("stmt", {}, Exception("orig")),
        ):
            with pytest.raises(AssertionError):
                asserts_module._expect_successful_update(user, "name", None, IntegrityError)


class TestExpectFailingUpdate:
    def test_passes_when_expected_exception_is_raised(self, user):
        with patch.object(
            asserts_module,
            "_update_field",
            side_effect=IntegrityError("stmt", {}, Exception("orig")),
        ):
            asserts_module._expect_failing_update(user, "name", None, IntegrityError)

    def test_raises_assertion_error_when_no_exception_raised(self, user):
        with pytest.raises(AssertionError, match="Expected update to raise"):
            asserts_module._expect_failing_update(user, "name", "value", IntegrityError)


class TestAssertNullable:
    def test_passes_for_nullable_column(self, user):
        assert_nullable(user, "name")

    def test_fails_for_non_nullable_column(self, user):
        with pytest.raises(AssertionError):
            assert_nullable(user, "email")


class TestAssertNonNullable:
    def test_passes_for_non_nullable_column(self, user):
        assert_non_nullable(user, "email")

    def test_fails_for_nullable_column(self, user):
        with pytest.raises(AssertionError):
            assert_non_nullable(user, "name")


class TestAssertMaxLength:
    def test_calls_successful_and_failing_updates(self, user):
        with patch.object(asserts_module, "_expect_successful_update") as mock_success, \
             patch.object(asserts_module, "_expect_failing_update") as mock_fail:
            assert_max_length(user, "name", 200)
            assert mock_success.call_count == 1
            assert mock_fail.call_count == 1

    def test_inspects_column_type_for_email(self, user):
        with patch.object(asserts_module, "_expect_successful_update") as mock_success, \
             patch.object(asserts_module, "_expect_failing_update") as mock_fail:
            assert_max_length(user, "email", 255)
            assert mock_success.call_count == 1
            assert mock_fail.call_count == 1


class TestAssertMinValue:
    def test_calls_successful_and_failing_updates(self, user):
        with patch.object(asserts_module, "_expect_successful_update") as mock_success, \
             patch.object(asserts_module, "_expect_failing_update") as mock_fail:
            assert_min_value(user, "score", 0)
            assert mock_success.call_count == 1
            assert mock_fail.call_count == 1


class TestAssertMaxValue:
    def test_calls_successful_and_failing_updates(self, user):
        with patch.object(asserts_module, "_expect_successful_update") as mock_success, \
             patch.object(asserts_module, "_expect_failing_update") as mock_fail:
            assert_max_value(user, "score", 100)
            assert mock_success.call_count == 1
            assert mock_fail.call_count == 1
