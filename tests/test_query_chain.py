import pytest
from copy import copy

from sqlalchemy_utils.query_chain import QueryChain


class MockQuery:
    """A simple mock that mimics a SQLAlchemy Query object for testing purposes."""

    def __init__(self, items):
        self._items = list(items)
        self._limit = None
        self._offset = None

    def limit(self, value):
        q = copy(self)
        q._limit = value
        return q

    def offset(self, value):
        q = copy(self)
        q._offset = value
        return q

    def count(self):
        items = self._items
        if self._offset:
            items = items[self._offset:]
        if self._limit is not None:
            items = items[:self._limit]
        return len(items)

    def __iter__(self):
        items = self._items
        if self._offset:
            items = items[self._offset:]
        if self._limit is not None:
            items = items[:self._limit]
        return iter(items)

    def __copy__(self):
        q = MockQuery(self._items)
        q._limit = self._limit
        q._offset = self._offset
        return q


def test_query_chain_init():
    q1 = MockQuery([1, 2, 3])
    chain = QueryChain([q1])
    assert chain.queries == [q1]
    assert chain._limit is None
    assert chain._offset is None


def test_query_chain_init_with_limit_and_offset():
    q1 = MockQuery([1, 2, 3])
    chain = QueryChain([q1], limit=5, offset=2)
    assert chain._limit == 5
    assert chain._offset == 2


def test_query_chain_iter_basic():
    q1 = MockQuery([1, 2, 3])
    q2 = MockQuery([4, 5, 6])
    chain = QueryChain([q1, q2])
    assert list(chain) == [1, 2, 3, 4, 5, 6]


def test_query_chain_iter_empty():
    q1 = MockQuery([])
    chain = QueryChain([q1])
    assert list(chain) == []


def test_query_chain_iter_single_query():
    q1 = MockQuery([10, 20, 30])
    chain = QueryChain([q1])
    assert list(chain) == [10, 20, 30]


def test_query_chain_iter_with_limit():
    q1 = MockQuery([1, 2, 3])
    q2 = MockQuery([4, 5, 6])
    chain = QueryChain([q1, q2], limit=4)
    result = list(chain)
    assert result == [1, 2, 3, 4]


def test_query_chain_iter_with_offset():
    q1 = MockQuery([1, 2, 3])
    q2 = MockQuery([4, 5, 6])
    chain = QueryChain([q1, q2], offset=2)
    result = list(chain)
    # offset=2 applied to q1 ([1,2,3]) → [3]; then remaining offset=1 applied to q2 ([4,5,6]) → [5,6]
    assert result == [3, 5, 6]


def test_query_chain_limit():
    q1 = MockQuery([1, 2, 3])
    q2 = MockQuery([4, 5, 6])
    chain = QueryChain([q1, q2])
    limited = chain.limit(4)
    assert isinstance(limited, QueryChain)
    assert list(limited) == [1, 2, 3, 4]


def test_query_chain_offset():
    q1 = MockQuery([1, 2, 3])
    q2 = MockQuery([4, 5, 6])
    chain = QueryChain([q1, q2])
    offsetted = chain.offset(2)
    assert isinstance(offsetted, QueryChain)


def test_query_chain_count():
    q1 = MockQuery([1, 2, 3])
    q2 = MockQuery([4, 5, 6])
    chain = QueryChain([q1, q2])
    assert chain.count() == 6


def test_query_chain_count_single():
    q1 = MockQuery([10, 20])
    chain = QueryChain([q1])
    assert chain.count() == 2


def test_query_chain_getitem_slice():
    q1 = MockQuery([1, 2, 3])
    q2 = MockQuery([4, 5, 6])
    chain = QueryChain([q1, q2])
    sliced = chain[0:4]
    assert isinstance(sliced, QueryChain)
    assert sliced._limit == 4
    assert sliced._offset == 0


def test_query_chain_getitem_slice_stop_only():
    q1 = MockQuery([1, 2, 3])
    chain = QueryChain([q1])
    sliced = chain[:2]
    assert isinstance(sliced, QueryChain)
    assert sliced._limit == 2
    assert sliced._offset is None


def test_query_chain_getitem_slice_start_only():
    q1 = MockQuery([1, 2, 3])
    chain = QueryChain([q1])
    sliced = chain[1:]
    assert isinstance(sliced, QueryChain)
    assert sliced._offset == 1
    assert sliced._limit is None


def test_query_chain_getitem_single_index():
    q1 = MockQuery([10, 20, 30])
    chain = QueryChain([q1])
    result = chain[0]
    assert result == 10


def test_query_chain_repr():
    q1 = MockQuery([1, 2])
    chain = QueryChain([q1])
    r = repr(chain)
    assert r.startswith('<QueryChain at 0x')
    assert r.endswith('>')
