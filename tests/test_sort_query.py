import sqlalchemy as sa
import pytest
from sqlalchemy.orm import declarative_base, Session

from sqlalchemy_utils.functions.sort_query import make_order_by_deterministic


Base = declarative_base()


class User(Base):
    __tablename__ = 'user_sort_query_test'
    id = sa.Column(sa.Integer, primary_key=True)
    email = sa.Column(sa.String, unique=True)
    name = sa.Column(sa.String)


@pytest.fixture(scope='module')
def engine():
    eng = sa.create_engine('sqlite://')
    Base.metadata.create_all(eng)
    return eng


@pytest.fixture
def session(engine):
    with Session(engine) as s:
        yield s


def test_no_order_by_adds_primary_key_asc(session):
    query = session.query(User)
    result = make_order_by_deterministic(query)
    sql = str(result)
    assert 'ORDER BY' in sql
    assert 'user_sort_query_test.id ASC' in sql


def test_order_by_unique_column_returns_unchanged(session):
    query = session.query(User).order_by(User.email)
    result = make_order_by_deterministic(query)
    sql = str(result)
    assert 'user_sort_query_test.email' in sql
    # The result should be the same query object (early return)
    assert result is query


def test_order_by_primary_key_returns_unchanged(session):
    query = session.query(User).order_by(User.id)
    result = make_order_by_deterministic(query)
    sql = str(result)
    assert 'user_sort_query_test.id' in sql
    # The query should only have a single order-by clause (the pk itself)
    assert sql.count('ORDER BY') == 1


def test_order_by_non_unique_column_asc_adds_primary_key_asc(session):
    query = session.query(User).order_by(sa.asc(User.name))
    result = make_order_by_deterministic(query)
    sql = str(result)
    assert 'user_sort_query_test.name ASC' in sql
    assert 'user_sort_query_test.id ASC' in sql


def test_order_by_non_unique_column_desc_adds_primary_key_desc(session):
    query = session.query(User).order_by(sa.desc(User.name))
    result = make_order_by_deterministic(query)
    sql = str(result)
    assert 'user_sort_query_test.name DESC' in sql
    assert 'user_sort_query_test.id DESC' in sql


def test_order_by_plain_column_non_unique_adds_primary_key(session):
    # Plain column reference (not a UnaryExpression)
    query = session.query(User).order_by(User.name)
    result = make_order_by_deterministic(query)
    sql = str(result)
    assert 'user_sort_query_test.name' in sql
    assert 'user_sort_query_test.id ASC' in sql


def test_order_by_subquery_column_triggers_type_error_handling(session):
    # Column from subquery has .table = Subquery (not sa.Table),
    # so has_unique_index raises TypeError which should be caught gracefully.
    subq = session.query(User.name).subquery()
    query = session.query(User).order_by(subq.c.name)
    result = make_order_by_deterministic(query)
    sql = str(result)
    assert 'user_sort_query_test.id ASC' in sql


def test_returns_query_object(session):
    query = session.query(User)
    result = make_order_by_deterministic(query)
    assert result is not None
    assert 'SELECT' in str(result)


def test_order_by_email_unique_result_is_same_query_object(session):
    query = session.query(User).order_by(User.email)
    result = make_order_by_deterministic(query)
    assert result is query
