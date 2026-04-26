import enum

import pytest
from sqlalchemy import types

from sqlalchemy_utils.exceptions import ImproperlyConfigured
from sqlalchemy_utils.types.choice import Choice, ChoiceType, ChoiceTypeImpl, EnumTypeImpl


CHOICES = [
    ('admin', 'Admin'),
    ('regular', 'Regular User'),
]


class UserType(enum.Enum):
    admin = 1
    regular = 2


class TestChoice:
    def test_init_sets_code_and_value(self):
        choice = Choice('admin', 'Admin')
        assert choice.code == 'admin'
        assert choice.value == 'Admin'

    def test_eq_with_another_choice_same_code(self):
        c1 = Choice('admin', 'Admin')
        c2 = Choice('admin', 'Different Label')
        assert c1 == c2

    def test_eq_with_another_choice_different_code(self):
        c1 = Choice('admin', 'Admin')
        c2 = Choice('regular', 'Regular User')
        assert not (c1 == c2)

    def test_eq_with_string_code(self):
        c = Choice('admin', 'Admin')
        assert c == 'admin'

    def test_eq_with_non_matching_string(self):
        c = Choice('admin', 'Admin')
        assert not (c == 'regular')

    def test_hash(self):
        c = Choice('admin', 'Admin')
        assert hash(c) == hash('admin')

    def test_hash_in_set(self):
        c1 = Choice('admin', 'Admin')
        c2 = Choice('admin', 'Admin')
        assert len({c1, c2}) == 1

    def test_ne_with_different_choice(self):
        c1 = Choice('admin', 'Admin')
        c2 = Choice('regular', 'Regular User')
        assert c1 != c2

    def test_ne_with_same_choice(self):
        c1 = Choice('admin', 'Admin')
        c2 = Choice('admin', 'Admin')
        assert not (c1 != c2)

    def test_str(self):
        c = Choice('admin', 'Admin')
        assert str(c) == 'Admin'

    def test_repr(self):
        c = Choice('admin', 'Admin')
        assert repr(c) == 'Choice(code=admin, value=Admin)'


class TestChoiceTypeWithList:
    def test_init_with_list_choices(self):
        ct = ChoiceType(CHOICES)
        assert ct.choices == tuple(CHOICES)
        assert isinstance(ct.type_impl, ChoiceTypeImpl)

    def test_init_with_enum_class(self):
        ct = ChoiceType(UserType, impl=types.Integer())
        assert isinstance(ct.type_impl, EnumTypeImpl)

    def test_init_with_custom_impl(self):
        impl = types.Integer()
        ct = ChoiceType(CHOICES, impl=impl)
        assert ct.impl is impl

    def test_python_type(self):
        ct = ChoiceType(CHOICES)
        assert ct.python_type == str

    def test_coerce_delegates_to_type_impl(self):
        ct = ChoiceType(CHOICES)
        result = ct._coerce('admin')
        assert isinstance(result, Choice)
        assert result.code == 'admin'

    def test_process_bind_param_with_choice(self):
        ct = ChoiceType(CHOICES)
        choice = Choice('admin', 'Admin')
        assert ct.process_bind_param(choice, None) == 'admin'

    def test_process_bind_param_with_none(self):
        ct = ChoiceType(CHOICES)
        assert ct.process_bind_param(None, None) is None

    def test_process_result_value_returns_choice(self):
        ct = ChoiceType(CHOICES)
        result = ct.process_result_value('admin', None)
        assert isinstance(result, Choice)
        assert result.code == 'admin'

    def test_process_result_value_with_none(self):
        ct = ChoiceType(CHOICES)
        result = ct.process_result_value(None, None)
        assert result is None


class TestChoiceTypeImpl:
    def test_init_with_valid_choices(self):
        impl = ChoiceTypeImpl(CHOICES)
        assert impl.choices_dict == {'admin': 'Admin', 'regular': 'Regular User'}

    def test_init_with_empty_choices_raises(self):
        with pytest.raises(ImproperlyConfigured):
            ChoiceTypeImpl([])

    def test_coerce_none_returns_none(self):
        impl = ChoiceTypeImpl(CHOICES)
        assert impl._coerce(None) is None

    def test_coerce_choice_returns_same(self):
        impl = ChoiceTypeImpl(CHOICES)
        choice = Choice('admin', 'Admin')
        result = impl._coerce(choice)
        assert result is choice

    def test_coerce_string_returns_choice(self):
        impl = ChoiceTypeImpl(CHOICES)
        result = impl._coerce('admin')
        assert isinstance(result, Choice)
        assert result.code == 'admin'
        assert result.value == 'Admin'

    def test_process_bind_param_with_choice(self):
        impl = ChoiceTypeImpl(CHOICES)
        choice = Choice('admin', 'Admin')
        assert impl.process_bind_param(choice, None) == 'admin'

    def test_process_bind_param_with_string(self):
        impl = ChoiceTypeImpl(CHOICES)
        assert impl.process_bind_param('admin', None) == 'admin'

    def test_process_bind_param_with_none(self):
        impl = ChoiceTypeImpl(CHOICES)
        assert impl.process_bind_param(None, None) is None

    def test_process_result_value_with_value(self):
        impl = ChoiceTypeImpl(CHOICES)
        result = impl.process_result_value('admin', None)
        assert isinstance(result, Choice)
        assert result.code == 'admin'

    def test_process_result_value_with_none(self):
        impl = ChoiceTypeImpl(CHOICES)
        result = impl.process_result_value(None, None)
        assert result is None


class TestEnumTypeImpl:
    def test_init_with_valid_enum(self):
        impl = EnumTypeImpl(UserType)
        assert impl.enum_class is UserType

    def test_init_with_non_enum_raises(self):
        with pytest.raises(ImproperlyConfigured):
            EnumTypeImpl(str)

    def test_coerce_none_returns_none(self):
        impl = EnumTypeImpl(UserType)
        assert impl._coerce(None) is None

    def test_coerce_value_returns_enum(self):
        impl = EnumTypeImpl(UserType)
        result = impl._coerce(1)
        assert result == UserType.admin

    def test_process_bind_param_with_none(self):
        impl = EnumTypeImpl(UserType)
        assert impl.process_bind_param(None, None) is None

    def test_process_bind_param_with_enum_member(self):
        impl = EnumTypeImpl(UserType)
        result = impl.process_bind_param(UserType.admin, None)
        assert result == 1

    def test_process_bind_param_with_value(self):
        impl = EnumTypeImpl(UserType)
        result = impl.process_bind_param(1, None)
        assert result == 1

    def test_process_result_value_with_value(self):
        impl = EnumTypeImpl(UserType)
        result = impl.process_result_value(1, None)
        assert result == UserType.admin

    def test_process_result_value_with_none(self):
        impl = EnumTypeImpl(UserType)
        result = impl.process_result_value(None, None)
        assert result is None
