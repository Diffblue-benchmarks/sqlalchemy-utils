import pytest
import sqlalchemy as sa
from sqlalchemy.orm import declarative_base, Session
from sqlalchemy.schema import ForeignKeyConstraint

from sqlalchemy_utils.functions.foreign_keys import (
    get_foreign_key_values,
    get_fk_constraint_for_columns,
    get_referencing_foreign_keys,
    group_foreign_keys,
    merge_references,
    dependent_objects,
    non_indexed_foreign_keys,
)


Base = declarative_base()


class User(Base):
    __tablename__ = 'user'
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(255))


class BlogPost(Base):
    __tablename__ = 'blog_post'
    id = sa.Column(sa.Integer, primary_key=True)
    title = sa.Column(sa.String(255))
    author_id = sa.Column(sa.Integer, sa.ForeignKey('user.id'))

    author = sa.orm.relationship(User)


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


@pytest.fixture
def users_and_posts(session):
    john = User(name='John')
    jack = User(name='Jack')
    post1 = BlogPost(title='Post 1', author=john)
    post2 = BlogPost(title='Post 2', author=jack)
    session.add_all([john, jack, post1, post2])
    session.commit()
    return john, jack, post1, post2


# ----- get_foreign_key_values -----

def test_get_foreign_key_values_returns_dict(session):
    john = User(name='John')
    post = BlogPost(title='Post', author=john)
    session.add_all([john, post])
    session.commit()

    fk = list(BlogPost.__table__.foreign_keys)[0]
    result = get_foreign_key_values(fk, post)
    assert isinstance(result, dict)
    assert len(result) == 1
    values = list(result.values())
    assert values[0] == john.id


# ----- group_foreign_keys -----

def test_group_foreign_keys_groups_by_table():
    fks = get_referencing_foreign_keys(User)
    groups = list(group_foreign_keys(fks))
    assert len(groups) >= 1
    table, keys = groups[0]
    assert table.name == 'blog_post'


def test_group_foreign_keys_empty():
    groups = list(group_foreign_keys([]))
    assert groups == []


# ----- get_referencing_foreign_keys -----

def test_get_referencing_foreign_keys_with_table():
    result = get_referencing_foreign_keys(User.__table__)
    assert isinstance(result, set)
    assert len(result) >= 1
    fk = next(iter(result))
    assert fk.references(User.__table__)


def test_get_referencing_foreign_keys_with_class():
    result = get_referencing_foreign_keys(User)
    assert isinstance(result, set)
    assert len(result) >= 1


def test_get_referencing_foreign_keys_no_refs():
    result = get_referencing_foreign_keys(BlogPost)
    assert isinstance(result, set)
    assert len(result) == 0


# ----- merge_references -----

def test_merge_references_different_tables_raises(session):
    john = User(name='John')
    post = BlogPost(title='Post', author=john)
    session.add_all([john, post])
    session.commit()

    with pytest.raises(TypeError, match='do not match'):
        merge_references(john, post)


def test_merge_references_same_table(session):
    john = User(name='John')
    jack = User(name='Jack')
    post = BlogPost(title='Post', author=john)
    session.add_all([john, jack, post])
    session.commit()

    merge_references(john, jack)
    session.commit()

    session.expire_all()
    updated_post = session.get(BlogPost, post.id)
    assert updated_post.author_id == jack.id


# ----- dependent_objects -----

def test_dependent_objects_returns_query_chain(session):
    john = User(name='John')
    post = BlogPost(title='Post', author=john)
    session.add_all([john, post])
    session.commit()

    result = dependent_objects(john)
    deps = list(result)
    assert any(isinstance(d, BlogPost) and d.author_id == john.id for d in deps)


def test_dependent_objects_with_explicit_foreign_keys(session):
    john = User(name='John')
    post = BlogPost(title='Post', author=john)
    session.add_all([john, post])
    session.commit()

    fks = get_referencing_foreign_keys(User)
    result = dependent_objects(john, foreign_keys=fks)
    deps = list(result)
    assert any(isinstance(d, BlogPost) for d in deps)


def test_dependent_objects_no_dependents(session):
    jack = User(name='Jack standalone')
    session.add(jack)
    session.commit()

    result = dependent_objects(jack)
    deps = [d for d in result if isinstance(d, BlogPost) and d.author_id == jack.id]
    assert deps == []


# ----- non_indexed_foreign_keys -----

def test_non_indexed_foreign_keys_raises_without_engine():
    metadata = sa.MetaData()
    with pytest.raises(Exception, match='Either pass a metadata object'):
        non_indexed_foreign_keys(metadata)


def test_non_indexed_foreign_keys_with_engine(engine):
    result = non_indexed_foreign_keys(Base.metadata, engine=engine)
    assert isinstance(result, dict)


# ----- get_fk_constraint_for_columns -----

def test_get_fk_constraint_for_columns_found():
    table = BlogPost.__table__
    author_id_col = table.c.author_id
    # Find the FK constraint that contains author_id
    result = get_fk_constraint_for_columns(table, author_id_col)
    assert result is not None
    assert isinstance(result, ForeignKeyConstraint)


def test_get_fk_constraint_for_columns_not_found():
    table = BlogPost.__table__
    result = get_fk_constraint_for_columns(table, table.c.title)
    assert result is None
