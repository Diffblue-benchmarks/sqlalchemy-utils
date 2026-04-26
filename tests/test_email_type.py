import pytest
import sqlalchemy as sa

from sqlalchemy_utils.types.email import EmailType


def test_email_type_init_default_length():
    email_type = EmailType()
    assert email_type.impl.length == 255


def test_email_type_init_custom_length():
    email_type = EmailType(length=100)
    assert email_type.impl.length == 100


def test_process_bind_param_lowercases_value():
    email_type = EmailType()
    result = email_type.process_bind_param('John.Smith@Example.COM', None)
    assert result == 'john.smith@example.com'


def test_process_bind_param_returns_none_for_none():
    email_type = EmailType()
    result = email_type.process_bind_param(None, None)
    assert result is None


def test_python_type():
    email_type = EmailType()
    assert email_type.python_type == str
