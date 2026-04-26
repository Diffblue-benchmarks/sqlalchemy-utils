import pytest
from sqlalchemy_utils.types.scalar_coercible import ScalarCoercible


class TestScalarCoercible:
    def test_coerce_raises_not_implemented(self):
        sc = ScalarCoercible()
        with pytest.raises(NotImplementedError):
            sc._coerce("value")

    def test_coercion_listener_calls_coerce(self):
        class ConcreteCoercible(ScalarCoercible):
            def _coerce(self, value):
                return value.upper() if isinstance(value, str) else value

        sc = ConcreteCoercible()
        result = sc.coercion_listener(None, "hello", None, None)
        assert result == "HELLO"

    def test_coercion_listener_passes_value_to_coerce(self):
        received = []

        class ConcreteCoercible(ScalarCoercible):
            def _coerce(self, value):
                received.append(value)
                return value

        sc = ConcreteCoercible()
        sc.coercion_listener(None, 42, None, None)
        assert received == [42]
