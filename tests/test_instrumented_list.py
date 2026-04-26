import pytest
from sqlalchemy_utils.types import InstrumentedList, instrumented_list


class Item:
    def __init__(self, active, value=None):
        self.active = active
        self.value = value


def test_any_returns_true_when_any_item_has_attr_truthy():
    lst = InstrumentedList([Item(True), Item(False)])
    assert lst.any('active') is True


def test_any_returns_false_when_no_item_has_attr_truthy():
    lst = InstrumentedList([Item(False), Item(False)])
    assert lst.any('active') is False


def test_any_returns_false_for_empty_list():
    lst = InstrumentedList([])
    assert lst.any('active') is False


def test_all_returns_true_when_all_items_have_attr_truthy():
    lst = InstrumentedList([Item(True), Item(True)])
    assert lst.all('active') is True


def test_all_returns_false_when_some_item_has_attr_falsy():
    lst = InstrumentedList([Item(True), Item(False)])
    assert lst.all('active') is False


def test_all_returns_true_for_empty_list():
    lst = InstrumentedList([])
    assert lst.all('active') is True


def test_instrumented_list_decorator_returns_instrumented_list():
    @instrumented_list
    def get_items():
        return [Item(True), Item(False)]

    result = get_items()
    assert isinstance(result, InstrumentedList)


def test_instrumented_list_decorator_preserves_items():
    @instrumented_list
    def get_items():
        return [Item(True), Item(False)]

    result = get_items()
    assert len(result) == 2


def test_instrumented_list_decorator_passes_args_and_kwargs():
    @instrumented_list
    def get_items(n, active=True):
        return [Item(active) for _ in range(n)]

    result = get_items(3, active=False)
    assert isinstance(result, InstrumentedList)
    assert len(result) == 3
    assert result.any('active') is False


def test_instrumented_list_decorator_preserves_function_name():
    @instrumented_list
    def my_func():
        return []

    assert my_func.__name__ == 'my_func'
