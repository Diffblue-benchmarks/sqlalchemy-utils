import sys
import types as builtin_types
from unittest.mock import MagicMock, patch

import pytest

from sqlalchemy_utils.exceptions import ImproperlyConfigured


def make_colour_module():
    """Create a fake colour module with a Color class."""
    colour_mod = builtin_types.ModuleType("colour")

    class FakeColor:
        def __init__(self, value):
            self._value = value
            self.hex = value if value.startswith("#") else "#" + value

        def __str__(self):
            return self.hex

    colour_mod.Color = FakeColor
    return colour_mod, FakeColor


class TestColorTypeInit:
    def test_init_raises_when_colour_not_available(self):
        with patch.dict("sys.modules", {"colour": None}):
            import importlib
            import sqlalchemy_utils.types.color as color_module

            with patch.object(color_module, "colour", None):
                from sqlalchemy_utils.types.color import ColorType

                with pytest.raises(ImproperlyConfigured):
                    ColorType()

    def test_init_creates_instance_with_colour_available(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType
            from sqlalchemy import types

            ct = ColorType(max_length=30)
            assert isinstance(ct.impl, types.Unicode)

    def test_init_default_max_length(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType

            ct = ColorType()
            assert ct.impl.length == 20


class TestColorTypeProcessBindParam:
    def test_process_bind_param_with_color_object(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType

            ct = ColorType()
            color_value = FakeColor("#ff0000")
            result = ct.process_bind_param(color_value, dialect=None)
            assert result == "#ff0000"

    def test_process_bind_param_with_none(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType

            ct = ColorType()
            result = ct.process_bind_param(None, dialect=None)
            assert result is None

    def test_process_bind_param_with_non_color_value(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType

            ct = ColorType()
            result = ct.process_bind_param("#abc123", dialect=None)
            assert result == "#abc123"


class TestColorTypeProcessResultValue:
    def test_process_result_value_with_value(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType

            ct = ColorType()
            result = ct.process_result_value("#ff0000", dialect=None)
            assert isinstance(result, FakeColor)

    def test_process_result_value_with_none(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType

            ct = ColorType()
            result = ct.process_result_value(None, dialect=None)
            assert result is None

    def test_process_result_value_with_empty_string(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType

            ct = ColorType()
            result = ct.process_result_value("", dialect=None)
            assert result == ""


class TestColorTypeCoerce:
    def test_coerce_with_non_color_value(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType

            ct = ColorType()
            result = ct._coerce("#ff0000")
            assert isinstance(result, FakeColor)

    def test_coerce_with_color_object(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType

            ct = ColorType()
            color_value = FakeColor("#ff0000")
            result = ct._coerce(color_value)
            assert result is color_value

    def test_coerce_with_none(self):
        colour_mod, FakeColor = make_colour_module()

        import sqlalchemy_utils.types.color as color_module

        with patch.object(color_module, "colour", colour_mod):
            from sqlalchemy_utils.types.color import ColorType

            ct = ColorType()
            result = ct._coerce(None)
            assert result is None
