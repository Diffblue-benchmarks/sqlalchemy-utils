"""
Unit tests for sqlalchemy_utils/functions/orm.py
"""
import pytest
import sqlalchemy as sa
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import DeclarativeBase, Session, relationship

from sqlalchemy_utils.functions.orm import (
    _get_class_registry,
    _get_query_compile_state,
    cast_if,
    get_all_descriptors,
    get_bind,
    get_class_by_table,
    get_column_key,
    get_columns,
    get_declarative_base,
    get_descriptor,
    get_hybrid_properties,
    get_mapper,
    get_polymorphic_mappers,
    get_primary_keys,
    get_tables,
    get_type,
    getattrs,
    getdotattr,
    has_changes,
    identity,
    is_deleted,
    is_loaded,
    naturally_equivalent,
    quote,
    table_name,
)


# ---- Fixtures ----------------------------------------------------------------


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'user'
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(50))
    age = sa.Column(sa.Integer)
    articles = relationship('Article', back_populates='author')

    @hybrid_property
    def name_upper(self):
        return self.name.upper()

    @name_upper.expression
    def name_upper(cls):
        return sa.func.upper(cls.name)


class Article(Base):
    __tablename__ = 'article'
    id = sa.Column(sa.Integer, primary_key=True)
    title = sa.Column(sa.String(100))
    author_id = sa.Column(sa.Integer, sa.ForeignKey('user.id'))
    author = relationship('User', back_populates='articles')


# Single-table inheritance
class Entity(Base):
    __tablename__ = 'entity'
    id = sa.Column(sa.Integer, primary_key=True)
    type = sa.Column(sa.String(50))
    name = sa.Column(sa.String(50))
    __mapper_args__ = {
        'polymorphic_on': type,
        'polymorphic_identity': 'entity',
    }


class SpecialEntity(Entity):
    __mapper_args__ = {
        'polymorphic_identity': 'special',
    }


@pytest.fixture(scope='module')
def engine():
    engine = sa.create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as sess:
        yield sess


# ---- get_class_by_table ------------------------------------------------------


def test_get_class_by_table_returns_class(engine):
    result = get_class_by_table(Base, User.__table__)
    assert result is User


def test_get_class_by_table_returns_none_for_unknown_table(engine):
    metadata = sa.MetaData()
    unknown_table = sa.Table('nonexistent', metadata, sa.Column('id', sa.Integer))
    result = get_class_by_table(Base, unknown_table)
    assert result is None


def test_get_class_by_table_polymorphic_with_data(engine):
    result = get_class_by_table(Base, Entity.__table__, {'type': 'entity'})
    assert result is Entity


def test_get_class_by_table_polymorphic_special_with_data(engine):
    result = get_class_by_table(Base, Entity.__table__, {'type': 'special'})
    assert result is SpecialEntity


def test_get_class_by_table_polymorphic_no_data_raises(engine):
    with pytest.raises(ValueError, match='Multiple declarative classes'):
        get_class_by_table(Base, Entity.__table__)


def test_get_class_by_table_polymorphic_bad_data_raises(engine):
    with pytest.raises(ValueError, match='does not match any polymorphic identity'):
        get_class_by_table(Base, Entity.__table__, {'type': 'unknown_type'})


# ---- get_type ----------------------------------------------------------------


def test_get_type_from_column():
    col = User.__table__.c.name
    result = get_type(col)
    assert isinstance(result, sa.String)


def test_get_type_from_instrumented_attribute():
    result = get_type(User.name)
    assert isinstance(result, sa.String)


def test_get_type_from_column_property():
    result = get_type(User.name.property)
    assert isinstance(result, sa.String)


def test_get_type_from_relationship():
    result = get_type(Article.author)
    assert result is User


def test_get_type_raises_on_unsupported():
    with pytest.raises(TypeError, match="Couldn't inspect type"):
        get_type('not_a_column')


# ---- cast_if -----------------------------------------------------------------


def test_cast_if_no_cast_when_same_type():
    result = cast_if(User.id, sa.Integer)
    # Should return the column as-is (no cast wrapping)
    assert 'CAST' not in str(result.compile(dialect=sa.dialects.sqlite.dialect()))


def test_cast_if_casts_when_different_type():
    result = cast_if(User.id, sa.String)
    compiled = str(result.compile(dialect=sa.dialects.sqlite.dialect()))
    assert 'CAST' in compiled


def test_cast_if_scalar_same_type():
    result = cast_if(1, sa.Integer)
    assert result == 1


def test_cast_if_scalar_different_type():
    result = cast_if(1, sa.String)
    compiled = str(result.compile(dialect=sa.dialects.sqlite.dialect()))
    assert 'CAST' in compiled


# ---- get_column_key ----------------------------------------------------------


def test_get_column_key_basic():
    key = get_column_key(User, User.__table__.c.name)
    assert key == 'name'


def test_get_column_key_id():
    key = get_column_key(User, User.__table__.c.id)
    assert key == 'id'


def test_get_column_key_unknown_raises():
    other_metadata = sa.MetaData()
    other_table = sa.Table('other', other_metadata, sa.Column('foo', sa.Integer))
    with pytest.raises(sa.orm.exc.UnmappedColumnError):
        get_column_key(User, other_table.c.foo)


# ---- get_mapper --------------------------------------------------------------


def test_get_mapper_from_class():
    mapper = get_mapper(User)
    assert mapper.class_ is User


def test_get_mapper_from_instance():
    user = User()
    mapper = get_mapper(user)
    assert mapper.class_ is User


def test_get_mapper_from_table():
    mapper = get_mapper(User.__table__)
    assert mapper.class_ is User


def test_get_mapper_from_sa_mapper():
    mapper = get_mapper(User.__mapper__)
    assert mapper.class_ is User


def test_get_mapper_from_aliased():
    aliased = sa.orm.aliased(User)
    mapper = get_mapper(aliased)
    assert mapper.class_ is User


def test_get_mapper_from_instrumented_attribute():
    mapper = get_mapper(User.name)
    assert mapper.class_ is User


def test_get_mapper_unknown_table_raises():
    metadata = sa.MetaData()
    unknown_table = sa.Table('nope', metadata, sa.Column('id', sa.Integer))
    with pytest.raises(ValueError, match="Could not get mapper"):
        get_mapper(unknown_table)


def test_get_mapper_from_column():
    # Covers line 269: isinstance(mixed, sa.Column) branch
    col = User.__table__.c.id
    mapper = get_mapper(col)
    assert mapper.class_ is User


def test_get_mapper_from_table_alias():
    # Covers line 278: isinstance(mixed, sa.sql.selectable.Alias) branch
    alias = User.__table__.alias('user_alias')
    mapper = get_mapper(alias)
    assert mapper.class_ is User


def test_get_mapper_multiple_mappers_raises():
    # Covers line 292: multiple mappers found for a table
    from unittest.mock import patch, MagicMock
    from sqlalchemy.orm import mapperlib

    fake_mapper1 = MagicMock()
    fake_mapper1.tables = [User.__table__]
    fake_mapper2 = MagicMock()
    fake_mapper2.tables = [User.__table__]

    if hasattr(mapperlib, '_all_registries'):
        fake_registry = MagicMock()
        fake_registry.mappers = {fake_mapper1, fake_mapper2}
        with patch.object(mapperlib, '_all_registries', return_value=[fake_registry]):
            with pytest.raises(ValueError, match="Multiple mappers found"):
                get_mapper(User.__table__)
    else:
        with patch.object(mapperlib, '_mapper_registry', [fake_mapper1, fake_mapper2]):
            with pytest.raises(ValueError, match="Multiple mappers found"):
                get_mapper(User.__table__)


# ---- get_bind ----------------------------------------------------------------


def test_get_bind_from_connection(engine):
    with engine.connect() as conn:
        result = get_bind(conn)
        assert result is conn


def test_get_bind_from_invalid_raises():
    with pytest.raises(TypeError, match='This method accepts only'):
        get_bind('not_a_valid_object')


# ---- get_primary_keys --------------------------------------------------------


def test_get_primary_keys_class():
    pks = get_primary_keys(User)
    assert 'id' in pks
    assert pks['id'].primary_key


def test_get_primary_keys_instance():
    user = User()
    pks = get_primary_keys(user)
    assert 'id' in pks


def test_get_primary_keys_table():
    pks = get_primary_keys(User.__table__)
    assert 'id' in pks


# ---- get_tables --------------------------------------------------------------


def test_get_tables_from_class():
    tables = get_tables(User)
    assert User.__table__ in tables


def test_get_tables_from_instance():
    user = User()
    tables = get_tables(user)
    assert User.__table__ in tables


def test_get_tables_from_mapper():
    tables = get_tables(User.__mapper__)
    assert User.__table__ in tables


def test_get_tables_from_sa_table():
    tables = get_tables(User.__table__)
    assert User.__table__ in tables


def test_get_tables_from_column():
    tables = get_tables(User.__table__.c.id)
    assert User.__table__ in tables


def test_get_tables_from_instrumented_attribute():
    tables = get_tables(User.id)
    assert User.__table__ in tables


# ---- get_columns -------------------------------------------------------------


def test_get_columns_from_class():
    columns = get_columns(User)
    assert 'id' in columns
    assert 'name' in columns


def test_get_columns_from_instance():
    user = User()
    columns = get_columns(user)
    assert 'id' in columns


def test_get_columns_from_table():
    columns = get_columns(User.__table__)
    assert 'id' in [c.key for c in columns]


def test_get_columns_from_mapper():
    columns = get_columns(User.__mapper__)
    assert 'id' in columns


def test_get_columns_from_aliased():
    aliased = sa.orm.aliased(User)
    columns = get_columns(aliased)
    assert 'id' in columns


def test_get_columns_from_instrumented_attribute():
    columns = get_columns(User.name)
    assert len(list(columns)) >= 1


def test_get_columns_from_column_property():
    columns = get_columns(User.name.property)
    assert len(list(columns)) >= 1


def test_get_columns_from_column():
    columns = get_columns(User.__table__.c.id)
    assert len(columns) == 1


# ---- table_name --------------------------------------------------------------


def test_table_name_from_class():
    assert table_name(User) == 'user'


def test_table_name_from_mapper():
    mapper = sa.inspect(User)
    result = table_name(mapper)
    assert result in ('user', None)  # mapper has class_ attr


def test_table_name_from_instance():
    user = User()
    assert table_name(user) == 'user'


def test_table_name_from_object_with_table_but_no_tablename():
    class FakeTable:
        name = 'fake_table'

    class ObjWithTable:
        __table__ = FakeTable()

    assert table_name(ObjWithTable) == 'fake_table'


def test_table_name_returns_none_when_no_tablename_or_table():
    class PlainObj:
        pass

    result = table_name(PlainObj)
    assert result is None


# ---- getattrs ----------------------------------------------------------------


def test_getattrs_basic():
    user = User(name='Alice', age=30)
    result = list(getattrs(user, ['name', 'age']))
    assert result == ['Alice', 30]


def test_getattrs_single():
    user = User(name='Bob')
    result = list(getattrs(user, ['name']))
    assert result == ['Bob']


# ---- quote -------------------------------------------------------------------


def test_quote_reserved_word(engine):
    result = quote(engine.dialect, 'order')
    assert '"order"' in result or 'order' in result


def test_quote_normal_word(engine):
    result = quote(engine.dialect, 'user')
    assert 'user' in result


def test_quote_with_dialect(engine):
    dialect = engine.dialect
    result = quote(dialect, 'select')
    assert result is not None


# ---- _get_query_compile_state ------------------------------------------------


def test_get_query_compile_state(session):
    query = session.query(User)
    state = _get_query_compile_state(query)
    assert state is not None


# ---- get_polymorphic_mappers -------------------------------------------------


def test_get_polymorphic_mappers_from_mapper():
    mapper = sa.inspect(Entity)
    result = list(get_polymorphic_mappers(mapper))
    assert len(result) >= 1


def test_get_polymorphic_mappers_from_aliased_insp():
    aliased = sa.orm.aliased(User)
    insp = sa.inspect(aliased)
    result = get_polymorphic_mappers(insp)
    assert result is not None


# ---- get_descriptor ----------------------------------------------------------


def test_get_descriptor_column():
    desc = get_descriptor(User, 'name')
    assert desc is not None


def test_get_descriptor_relationship():
    desc = get_descriptor(User, 'articles')
    assert desc is not None


def test_get_descriptor_hybrid():
    desc = get_descriptor(User, 'name_upper')
    assert desc is not None


def test_get_descriptor_aliased():
    aliased = sa.orm.aliased(User)
    desc = get_descriptor(aliased, 'id')
    assert desc is not None


# ---- get_all_descriptors -----------------------------------------------------


def test_get_all_descriptors_class():
    descriptors = get_all_descriptors(User)
    assert 'id' in descriptors
    assert 'name' in descriptors


def test_get_all_descriptors_mapper():
    mapper = sa.inspect(User)
    descriptors = get_all_descriptors(mapper)
    assert 'id' in descriptors


def test_get_all_descriptors_table():
    descriptors = get_all_descriptors(User.__table__)
    keys = [c.key for c in descriptors]
    assert 'id' in keys


# ---- get_hybrid_properties ---------------------------------------------------


def test_get_hybrid_properties():
    props = get_hybrid_properties(User)
    assert 'name_upper' in props


def test_get_hybrid_properties_aliased():
    aliased = sa.orm.aliased(User)
    props = get_hybrid_properties(aliased)
    assert 'name_upper' in props


# ---- get_declarative_base ----------------------------------------------------


def test_get_declarative_base():
    result = get_declarative_base(User)
    assert result is Base


def test_get_declarative_base_returns_itself_if_no_metadata_parent():
    # Base itself has metadata, should return Base
    result = get_declarative_base(Base)
    assert result is Base


# ---- getdotattr --------------------------------------------------------------


def test_getdotattr_single_level():
    user = User(name='Alice')
    result = getdotattr(user, 'name')
    assert result == 'Alice'


def test_getdotattr_returns_none_for_none_intermediate():
    result = getdotattr(None, 'name')
    assert result is None


def test_getdotattr_with_condition_pass():
    user = User(name='Alice')
    result = getdotattr(user, 'name', condition=lambda v: v == 'Alice')
    assert result == 'Alice'


def test_getdotattr_with_condition_fail():
    user = User(name='Bob')
    result = getdotattr(user, 'name', condition=lambda v: v == 'Alice')
    assert result is None


def test_getdotattr_instrumented_attribute():
    # When last is InstrumentedAttribute, it resolves via mapper class
    result = getdotattr(User.articles, 'id')
    assert result is Article.id


def test_getdotattr_with_sequence():
    users = [User(name='Alice'), User(name='Bob')]
    result = getdotattr(users, 'name')
    assert 'Alice' in result
    assert 'Bob' in result


def test_getdotattr_sequence_with_condition():
    users = [User(name='Alice'), User(name='Bob')]
    result = getdotattr(users, 'name', condition=lambda v: v == 'Alice')
    assert result == ['Alice']


# ---- is_deleted --------------------------------------------------------------


def test_is_deleted_false(session):
    user = User(name='Test')
    session.add(user)
    session.flush()
    assert not is_deleted(user)


def test_is_deleted_true(session):
    user = User(name='DeleteMe')
    session.add(user)
    session.flush()
    session.delete(user)
    assert is_deleted(user)
    session.rollback()


# ---- has_changes -------------------------------------------------------------


def test_has_changes_no_changes(session):
    user = User(name='Initial')
    session.add(user)
    session.flush()
    session.expire(user)
    # re-access to load
    _ = user.name
    result = has_changes(user, 'name')
    assert not result


def test_has_changes_with_change(session):
    user = User(name='Before')
    session.add(user)
    session.flush()
    user.name = 'After'
    assert has_changes(user, 'name')
    session.rollback()


def test_has_changes_any(session):
    user = User(name='Name')
    session.add(user)
    session.flush()
    user.name = 'Changed'
    assert has_changes(user)
    session.rollback()


def test_has_changes_multiple_attrs(session):
    user = User(name='Name', age=10)
    session.add(user)
    session.flush()
    user.name = 'Changed'
    assert has_changes(user, ['name', 'age'])
    session.rollback()


def test_has_changes_with_exclude(session):
    user = User(name='Name', age=10)
    session.add(user)
    session.flush()
    user.name = 'Changed'
    # exclude name - no other attrs changed
    result = has_changes(user, exclude=['name', 'age', 'id', 'articles'])
    assert not result
    session.rollback()


# ---- is_loaded ---------------------------------------------------------------


def test_is_loaded_regular_column(session):
    user = User(name='Loaded')
    session.add(user)
    session.flush()
    # Regular columns are loaded
    assert is_loaded(user, 'name')


def test_is_loaded_relationship_not_loaded(session):
    user = User(name='NoArticles')
    session.add(user)
    session.flush()
    # Relationship not accessed yet
    assert not is_loaded(user, 'articles')
    session.rollback()


# ---- identity ----------------------------------------------------------------


def test_identity_instance_with_id(session):
    user = User(name='IdentityTest')
    session.add(user)
    session.flush()
    result = identity(user)
    assert isinstance(result, tuple)
    assert result[0] == user.id
    session.rollback()


def test_identity_class():
    result = identity(User)
    # Returns tuple of InstrumentedAttributes
    assert isinstance(result, tuple)
    assert len(result) == 1


# ---- naturally_equivalent ----------------------------------------------------


def test_naturally_equivalent_true():
    u1 = User(name='Alice', age=25)
    u2 = User(name='Alice', age=25)
    assert naturally_equivalent(u1, u2)


def test_naturally_equivalent_false():
    u1 = User(name='Alice', age=25)
    u2 = User(name='Bob', age=25)
    assert not naturally_equivalent(u1, u2)


# ---- _get_class_registry -----------------------------------------------------


def test_get_class_registry():
    registry = _get_class_registry(Base)
    assert registry is not None
    # Should contain User
    values = list(registry.values())
    assert User in values or any(v is User for v in values)
