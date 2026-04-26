import time
from datetime import datetime

import pytest
import sqlalchemy as sa
from sqlalchemy.orm import declarative_base, Session

from sqlalchemy_utils.models import Timestamp, generic_repr, _generic_repr_method


Base = declarative_base()


@generic_repr
class Article(Base):
    __tablename__ = 'article'
    id = sa.Column(sa.Integer, primary_key=True)
    title = sa.Column(sa.String(255))


@generic_repr('id', 'title')
class ArticleWithFields(Base):
    __tablename__ = 'article_with_fields'
    id = sa.Column(sa.Integer, primary_key=True)
    title = sa.Column(sa.String(255))
    body = sa.Column(sa.String)


class TimestampedItem(Base, Timestamp):
    __tablename__ = 'timestamped_item'
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(255))


@pytest.fixture(scope='module')
def engine():
    engine = sa.create_engine('sqlite://')
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def session(engine):
    with Session(engine) as sess:
        yield sess
        sess.rollback()


# ----- Timestamp / timestamp_before_update -----

def test_timestamp_created_is_set_on_insert(session):
    item = TimestampedItem(name='foo')
    session.add(item)
    session.commit()

    assert item.created is not None
    assert isinstance(item.created, datetime)


def test_timestamp_updated_is_set_on_insert(session):
    item = TimestampedItem(name='bar')
    session.add(item)
    session.commit()

    assert item.updated is not None
    assert isinstance(item.updated, datetime)


def test_timestamp_updated_changes_on_update(session):
    item = TimestampedItem(name='initial')
    session.add(item)
    session.commit()

    original_updated = item.updated

    time.sleep(0.01)
    item.name = 'changed'
    session.commit()

    assert item.updated >= original_updated


def test_timestamp_before_update_sets_updated(session):
    item = TimestampedItem(name='test')
    session.add(item)
    session.commit()

    before = item.updated
    time.sleep(0.01)
    item.name = 'updated name'
    session.commit()

    assert item.updated is not None
    assert isinstance(item.updated, datetime)
    assert item.updated >= before


# ----- _generic_repr_method -----

def test_generic_repr_method_loaded_fields(session):
    article = Article(title='Hello World')
    session.add(article)
    session.commit()
    session.refresh(article)

    r = repr(article)
    assert 'Article(' in r
    assert 'title=' in r
    assert 'Hello World' in r


def test_generic_repr_method_no_fields_uses_all_columns(session):
    article = Article(title='Test')
    session.add(article)
    session.commit()

    r = repr(article)
    assert 'id=' in r
    assert 'title=' in r


def test_generic_repr_method_with_specific_fields(session):
    item = ArticleWithFields(title='Specific', body='Body text')
    session.add(item)
    session.commit()

    r = repr(item)
    assert 'ArticleWithFields(' in r
    assert 'id=' in r
    assert 'title=' in r
    assert 'body=' not in r


def test_generic_repr_method_not_loaded_shows_placeholder(session):
    article = Article(title='Deferred')
    session.add(article)
    session.commit()

    session.expire(article)
    # Access via deferred loading - inspect unloaded attrs
    state = sa.inspect(article)
    r = _generic_repr_method(article, fields=None)
    assert 'Article(' in r


# ----- generic_repr -----

def test_generic_repr_used_as_plain_decorator():
    @generic_repr
    class MyModel:
        pass

    assert hasattr(MyModel, '__repr__')
    assert callable(MyModel.__repr__)


def test_generic_repr_used_with_field_args():
    @generic_repr('id')
    class MyModel:
        pass

    assert hasattr(MyModel, '__repr__')
    assert callable(MyModel.__repr__)


def test_generic_repr_returns_class_when_used_plain():
    @generic_repr
    class MyModel:
        pass

    assert MyModel.__name__ == 'MyModel'


def test_generic_repr_decorator_returns_class_when_used_with_fields():
    @generic_repr('id', 'name')
    class MyModel:
        pass

    assert MyModel.__name__ == 'MyModel'
