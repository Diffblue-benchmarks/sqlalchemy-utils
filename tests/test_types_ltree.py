import pytest
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from sqlalchemy_utils.types.ltree import (
    LtreeType,
    LQUERY,
    LTXTQUERY,
    visit_LTREE,
    visit_LQUERY,
    visit_LTXTQUERY,
)
from sqlalchemy_utils.primitives import Ltree


@pytest.fixture
def ltree_type():
    return LtreeType()


@pytest.fixture
def ltree_table():
    metadata = sa.MetaData()
    return sa.Table(
        'test_ltree',
        metadata,
        sa.Column('path', LtreeType()),
    )


class TestLtreeTypeBindProcessor:
    def setup_method(self):
        self.type = LtreeType()
        self.dialect = None

    def test_bind_processor_returns_callable(self):
        process = self.type.bind_processor(self.dialect)
        assert callable(process)

    def test_bind_processor_returns_path_string(self):
        process = self.type.bind_processor(self.dialect)
        ltree = Ltree('Countries.Finland')
        assert process(ltree) == 'Countries.Finland'

    def test_bind_processor_returns_none_for_none(self):
        process = self.type.bind_processor(self.dialect)
        assert process(None) is None

    def test_bind_processor_returns_none_for_empty_string(self):
        process = self.type.bind_processor(self.dialect)
        assert process('') is None


class TestLtreeTypeResultProcessor:
    def setup_method(self):
        self.type = LtreeType()
        self.dialect = None

    def test_result_processor_returns_callable(self):
        process = self.type.result_processor(self.dialect, None)
        assert callable(process)

    def test_result_processor_returns_ltree_instance(self):
        process = self.type.result_processor(self.dialect, None)
        result = process('Countries.Finland')
        assert isinstance(result, Ltree)
        assert result.path == 'Countries.Finland'

    def test_result_processor_returns_none_for_none(self):
        process = self.type.result_processor(self.dialect, None)
        assert process(None) is None


class TestLtreeTypeLiteralProcessor:
    def setup_method(self):
        self.type = LtreeType()
        self.dialect = None

    def test_literal_processor_returns_callable(self):
        process = self.type.literal_processor(self.dialect)
        assert callable(process)

    def test_literal_processor_wraps_value_in_single_quotes(self):
        process = self.type.literal_processor(self.dialect)
        assert process('Countries.Finland') == "'Countries.Finland'"

    def test_literal_processor_escapes_single_quotes(self):
        process = self.type.literal_processor(self.dialect)
        assert process("it's") == "'it''s'"


class TestLtreeTypeCoerce:
    def setup_method(self):
        self.type = LtreeType()

    def test_coerce_with_valid_string_returns_ltree(self):
        result = self.type._coerce('Countries.Finland')
        assert isinstance(result, Ltree)
        assert result.path == 'Countries.Finland'

    def test_coerce_with_none_returns_none(self):
        result = self.type._coerce(None)
        assert result is None

    def test_coerce_with_empty_string_returns_none(self):
        result = self.type._coerce('')
        assert result is None


class TestVisitFunctions:
    def test_visit_ltree_returns_ltree_string(self):
        result = visit_LTREE(None, None)
        assert result == 'LTREE'

    def test_visit_lquery_returns_lquery_string(self):
        result = visit_LQUERY(None, None)
        assert result == 'LQUERY'

    def test_visit_ltxtquery_returns_ltxtquery_string(self):
        result = visit_LTXTQUERY(None, None)
        assert result == 'LTXTQUERY'


class TestComparatorFactory:
    def setup_method(self):
        metadata = sa.MetaData()
        self.table = sa.Table(
            'test_comparator',
            metadata,
            sa.Column('path', LtreeType()),
        )
        self.col = self.table.c.path

    def test_ancestor_of_with_column(self):
        result = self.col.ancestor_of(self.col)
        assert result is not None

    def test_ancestor_of_with_list_produces_array_cast(self):
        result = self.col.ancestor_of([])
        compiled = result.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        assert '@>' in sql

    def test_descendant_of_with_column(self):
        result = self.col.descendant_of(self.col)
        assert result is not None

    def test_descendant_of_with_list_produces_array_cast(self):
        result = self.col.descendant_of([])
        compiled = result.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        assert '<@' in sql

    def test_lquery_with_column_uses_tilde_operator(self):
        result = self.col.lquery(self.col)
        compiled = result.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        assert '~' in sql

    def test_lquery_with_list_uses_question_mark_operator(self):
        result = self.col.lquery([])
        compiled = result.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        assert '?' in sql

    def test_ltxtquery_with_column(self):
        result = self.col.ltxtquery(self.col)
        compiled = result.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        assert '@' in sql
