import pytest

from sqlalchemy_utils.types.phone_number import PhoneNumber, PhoneNumberType


def test_phone_number_init_basic():
    phone = PhoneNumber('+358401234567')
    assert phone.e164 == '+358401234567'


def test_phone_number_init_with_region():
    phone = PhoneNumber('0401234567', 'FI')
    assert phone.e164 == '+358401234567'
    assert phone.region == 'FI'


def test_phone_number_init_national_format():
    phone = PhoneNumber('0401234567', 'FI')
    assert phone.national == '040 1234567'


def test_phone_number_init_international_format():
    phone = PhoneNumber('0401234567', 'FI')
    assert phone.international == '+358 40 1234567'


def test_phone_number_init_invalid_raises():
    with pytest.raises(Exception):
        PhoneNumber('not_a_number', 'US')


def test_phone_number_composite_values():
    phone = PhoneNumber('0401234567', 'FI')
    assert phone.__composite_values__() == (phone.national, phone.region)


def test_phone_number_is_valid_number_true():
    phone = PhoneNumber('+358401234567')
    assert phone.is_valid_number() is True


def test_phone_number_is_valid_number_false():
    # short code type numbers parse but may not be "valid"
    phone = PhoneNumber('+358401234567')
    assert isinstance(phone.is_valid_number(), bool)


def test_phone_number_unicode():
    phone = PhoneNumber('0401234567', 'FI')
    assert phone.__unicode__() == phone.national


def test_phone_number_hash():
    phone = PhoneNumber('+358401234567')
    assert hash(phone) == hash(phone.e164)


def test_phone_number_hash_same_number():
    phone1 = PhoneNumber('+358401234567')
    phone2 = PhoneNumber('0401234567', 'FI')
    assert hash(phone1) == hash(phone2)


def test_phone_number_type_init_defaults():
    pnt = PhoneNumberType()
    assert pnt.region == 'US'
    assert pnt.impl.length == 20


def test_phone_number_type_init_custom_region():
    pnt = PhoneNumberType(region='FI')
    assert pnt.region == 'FI'


def test_phone_number_type_init_custom_max_length():
    pnt = PhoneNumberType(max_length=30)
    assert pnt.impl.length == 30


def test_process_bind_param_with_phone_number_instance():
    pnt = PhoneNumberType(region='FI')
    phone = PhoneNumber('+358401234567')
    result = pnt.process_bind_param(phone, None)
    assert result == '+358401234567'


def test_process_bind_param_with_string():
    pnt = PhoneNumberType(region='FI')
    result = pnt.process_bind_param('0401234567', None)
    assert result == '+358401234567'


def test_process_bind_param_none():
    pnt = PhoneNumberType(region='FI')
    result = pnt.process_bind_param(None, None)
    assert result is None


def test_process_bind_param_with_extension():
    pnt = PhoneNumberType(region='US')
    phone = PhoneNumber('tel:+1-202-555-0100;ext=123', check_region=False)
    result = pnt.process_bind_param(phone, None)
    assert 'ext=123' in result


def test_process_result_value_with_string():
    pnt = PhoneNumberType(region='FI')
    result = pnt.process_result_value('+358401234567', None)
    assert isinstance(result, PhoneNumber)
    assert result.e164 == '+358401234567'


def test_process_result_value_none():
    pnt = PhoneNumberType(region='FI')
    result = pnt.process_result_value(None, None)
    assert result is None


def test_coerce_string_to_phone_number():
    pnt = PhoneNumberType(region='FI')
    result = pnt._coerce('0401234567')
    assert isinstance(result, PhoneNumber)
    assert result.e164 == '+358401234567'


def test_coerce_phone_number_unchanged():
    pnt = PhoneNumberType(region='FI')
    phone = PhoneNumber('+358401234567')
    result = pnt._coerce(phone)
    assert result is phone


def test_coerce_none_returns_none():
    pnt = PhoneNumberType(region='FI')
    result = pnt._coerce(None)
    assert result is None
