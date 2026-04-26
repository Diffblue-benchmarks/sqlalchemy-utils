import pytest
import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from sqlalchemy_utils.operators import (
    CaseInsensitiveComparator,
    inspect_type,
    is_case_insensitive,
)


class CaseInsensitiveUnicode(sa.Unicode):
    comparator_factory = CaseInsensitiveComparator


class Base(DeclarativeBase):
    pass


class Article(Base):
    __tablename__ = "article"
    id: Mapped[int] = mapped_column(sa.Integer, primary_key=True)
    name: Mapped[str] = mapped_column(CaseInsensitiveUnicode(255))
    title: Mapped[str] = mapped_column(sa.Unicode(255))


# ---- inspect_type ----


def test_inspect_type_with_column():
    col = sa.Column("name", sa.Unicode(255))
    result = inspect_type(col)
    assert isinstance(result, sa.Unicode)


def test_inspect_type_with_instrumented_attribute():
    result = inspect_type(Article.name)
    assert isinstance(result, CaseInsensitiveUnicode)


def test_inspect_type_with_column_property():
    mapper = sa.inspect(Article)
    prop = mapper.attrs["name"]
    result = inspect_type(prop)
    assert isinstance(result, CaseInsensitiveUnicode)


def test_inspect_type_returns_none_for_unknown():
    result = inspect_type("not_a_column")
    assert result is None


# ---- is_case_insensitive ----


def test_is_case_insensitive_with_case_insensitive_column():
    assert is_case_insensitive(Article.name) is True


def test_is_case_insensitive_with_regular_column():
    assert is_case_insensitive(Article.title) is False


def test_is_case_insensitive_with_plain_column():
    col = sa.Column("x", sa.Unicode(255))
    assert is_case_insensitive(col) is False


def test_is_case_insensitive_with_non_column():
    assert is_case_insensitive("not_a_column") is False


# ---- CaseInsensitiveComparator.lowercase_arg / operation ----


def test_lowercase_arg_wraps_none():
    # When other is None, operator is called directly without lowercasing
    col = Article.name
    result = col == None  # noqa: E711
    compiled = str(result.compile(compile_kwargs={"literal_binds": True}))
    assert "IS NULL" in compiled or "NULL" in compiled


def test_lowercase_arg_lowercases_non_case_insensitive():
    col = Article.name
    result = col == "Hello"
    compiled = str(result.compile(compile_kwargs={"literal_binds": True}))
    assert "lower" in compiled.lower()


def test_lowercase_arg_does_not_double_lowercase_case_insensitive():
    # When comparing two CaseInsensitiveComparator columns, no extra lower() wrapping
    col1 = Article.name
    result = col1 == Article.name
    compiled = str(result.compile())
    # Both sides should be the same column reference (no extra lower())
    assert "article.name" in compiled


# ---- CaseInsensitiveComparator.in_ ----


def test_in_with_list():
    col = Article.name
    result = col.in_(["Hello", "World"])
    compiled = str(result.compile(compile_kwargs={"literal_binds": True}))
    assert "lower" in compiled.lower()


def test_in_with_tuple():
    col = Article.name
    result = col.in_(("foo", "bar"))
    compiled = str(result.compile(compile_kwargs={"literal_binds": True}))
    assert "lower" in compiled.lower()


def test_in_with_non_list():
    # Passing a subquery or other iterable should not be lowercased
    col = Article.name
    subq = sa.select(Article.name).scalar_subquery()
    result = col.in_(subq)
    compiled = str(result.compile())
    assert "IN" in compiled.upper()


# ---- CaseInsensitiveComparator.notin_ ----


def test_notin_with_list():
    col = Article.name
    result = col.notin_(["Hello", "World"])
    compiled = str(result.compile(compile_kwargs={"literal_binds": True}))
    assert "NOT IN" in compiled.upper()


def test_notin_with_tuple():
    col = Article.name
    result = col.notin_(("foo", "bar"))
    compiled = str(result.compile(compile_kwargs={"literal_binds": True}))
    assert "NOT IN" in compiled.upper()


def test_notin_with_non_list():
    col = Article.name
    subq = sa.select(Article.name).scalar_subquery()
    result = col.notin_(subq)
    compiled = str(result.compile())
    assert "NOT IN" in compiled.upper()
