import pytest

import sqlalchemy_utils.types.arrow as arrow_module
from sqlalchemy_utils.exceptions import ImproperlyConfigured
from sqlalchemy_utils.types.arrow import ArrowType


class TestArrowTypeInit:
    def test_raises_when_arrow_not_installed(self):
        original = arrow_module.arrow
        arrow_module.arrow = None
        try:
            with pytest.raises(ImproperlyConfigured):
                ArrowType()
        finally:
            arrow_module.arrow = original

    @pytest.mark.skip(reason="'arrow' package is not installed in this environment")
    def test_init_succeeds_when_arrow_installed(self):
        import arrow as arrow_lib
        original = arrow_module.arrow
        arrow_module.arrow = arrow_lib
        try:
            instance = ArrowType()
            assert instance is not None
        finally:
            arrow_module.arrow = original
