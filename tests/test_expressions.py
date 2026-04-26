import pytest
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from sqlalchemy_utils.expressions import (
    array_get,
    row_to_json,
    json_array_length,
    Asterisk,
)


@pytest.fixture
def metadata():
    return sa.MetaData()


@pytest.fixture
def sample_table(metadata):
    return sa.Table(
        'article',
        metadata,
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('tags', postgresql.ARRAY(sa.Text)),
    )


def test_compile_array_get_valid(sample_table):
    expr = array_get(sample_table.c.tags, sa.literal(0))
    compiled = expr.compile(dialect=postgresql.dialect())
    result = str(compiled)
    assert 'article.tags' in result
    assert '[' in result


def test_compile_array_get_wrong_arg_count():
    expr = array_get(sa.literal('x'))
    with pytest.raises(Exception, match="expects two arguments"):
        expr.compile(dialect=postgresql.dialect())


def test_compile_array_get_second_arg_not_integer():
    expr = array_get(sa.literal('x'), sa.literal('not_int'))
    with pytest.raises(Exception, match="Second argument should be an integer"):
        expr.compile(dialect=postgresql.dialect())


def test_compile_row_to_json(sample_table):
    expr = row_to_json(sample_table.c.id)
    compiled = expr.compile(dialect=postgresql.dialect())
    result = str(compiled)
    assert 'row_to_json' in result
    assert 'article.id' in result


def test_compile_json_array_length(sample_table):
    expr = json_array_length(sample_table.c.tags)
    compiled = expr.compile(dialect=postgresql.dialect())
    result = str(compiled)
    assert 'json_array_length' in result
    assert 'article.tags' in result


def test_asterisk_init(sample_table):
    asterisk = Asterisk(sample_table)
    assert asterisk.selectable is sample_table


def test_compile_asterisk(sample_table):
    asterisk = Asterisk(sample_table)
    compiled = asterisk.compile(dialect=postgresql.dialect())
    result = str(compiled)
    assert 'article.*' in result
