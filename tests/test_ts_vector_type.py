import pytest
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from sqlalchemy_utils.types.ts_vector import TSVectorType


class TestTSVectorTypeInit:
    def test_init_no_args(self):
        ts_type = TSVectorType()
        assert ts_type.columns == ()
        assert ts_type.options == {}

    def test_init_with_columns(self):
        ts_type = TSVectorType('name', 'content')
        assert ts_type.columns == ('name', 'content')
        assert ts_type.options == {}

    def test_init_with_options(self):
        ts_type = TSVectorType(regconfig='pg_catalog.simple')
        assert ts_type.columns == ()
        assert ts_type.options == {'regconfig': 'pg_catalog.simple'}

    def test_init_with_columns_and_options(self):
        ts_type = TSVectorType('name', regconfig='pg_catalog.english')
        assert ts_type.columns == ('name',)
        assert ts_type.options == {'regconfig': 'pg_catalog.english'}


class TestTSVectorTypeComparator:
    def setup_method(self):
        self.ts_type_with_regconfig = TSVectorType(regconfig='pg_catalog.simple')
        self.ts_type_no_regconfig = TSVectorType()
        self.table = sa.Table(
            'article',
            sa.MetaData(),
            sa.Column('id', sa.Integer, primary_key=True),
            sa.Column('search_vector', self.ts_type_with_regconfig),
            sa.Column('content_vector', self.ts_type_no_regconfig),
        )

    def test_match_uses_regconfig_from_type_options(self):
        col = self.table.c.search_vector
        result = col.comparator.match('finland')
        compiled = result.compile(dialect=postgresql.dialect())
        assert 'pg_catalog.simple' in str(compiled)

    def test_match_respects_postgresql_regconfig_kwarg(self):
        col = self.table.c.search_vector
        result = col.comparator.match('finland', postgresql_regconfig='english')
        compiled = result.compile(dialect=postgresql.dialect())
        assert 'english' in str(compiled)
        assert 'pg_catalog.simple' not in str(compiled)

    def test_match_without_regconfig_in_type_options(self):
        col = self.table.c.content_vector
        result = col.comparator.match('finland')
        compiled = result.compile(dialect=postgresql.dialect())
        assert '@@' in str(compiled)
        assert 'finland' in compiled.params.get('content_vector_1', '')

    def test_or_operator_produces_concat(self):
        col1 = self.table.c.search_vector
        col2 = self.table.c.content_vector
        result = col1.comparator.__or__(col2)
        compiled = result.compile(dialect=postgresql.dialect())
        assert '||' in str(compiled)
