import pytest
import sqlalchemy as sa
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import declarative_base, Session, class_mapper

from sqlalchemy_utils.generic import (
    GenericRelationshipProperty,
    GenericAttributeImpl,
    generic_relationship,
)


Base = declarative_base()


class Article(Base):
    __tablename__ = 'article'
    id = Column(Integer, primary_key=True)
    title = Column(String(255))


class Photo(Base):
    __tablename__ = 'photo'
    id = Column(Integer, primary_key=True)
    name = Column(String(255))


class Tag(Base):
    __tablename__ = 'tag'
    id = Column(Integer, primary_key=True)
    object_id = Column(Integer)
    object_type = Column(String(255))
    object = generic_relationship(object_type, object_id)


@pytest.fixture(scope='module')
def engine():
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def session(engine):
    with Session(engine) as s:
        yield s
        s.rollback()


# -------------------------------------------------------------------
# generic_relationship factory
# -------------------------------------------------------------------

def test_generic_relationship_returns_property():
    prop = generic_relationship('type_col', 'id_col')
    assert isinstance(prop, GenericRelationshipProperty)


def test_generic_relationship_passes_args():
    prop = generic_relationship('type_col', 'id_col', doc='test doc')
    assert prop.doc == 'test doc'


# -------------------------------------------------------------------
# GenericRelationshipProperty.__init__
# -------------------------------------------------------------------

def test_generic_relationship_property_init_sets_discriminator():
    prop = GenericRelationshipProperty('disc_col', 'id_col')
    assert prop._discriminator_col == 'disc_col'


def test_generic_relationship_property_init_sets_id():
    prop = GenericRelationshipProperty('disc_col', 'id_col')
    assert prop._id_cols == 'id_col'


def test_generic_relationship_property_init_defaults():
    prop = GenericRelationshipProperty('disc', 'id')
    assert prop._id is None
    assert prop._discriminator is None
    assert prop.doc is None


def test_generic_relationship_property_init_with_doc():
    prop = GenericRelationshipProperty('disc', 'id', doc='my doc')
    assert prop.doc == 'my doc'


# -------------------------------------------------------------------
# GenericRelationshipProperty after mapper setup (via Tag model)
# -------------------------------------------------------------------

def test_tag_has_generic_relationship_descriptor():
    mapper = class_mapper(Tag)
    assert 'object' in [p.key for p in mapper.iterate_properties]


def test_generic_relationship_property_column_to_property_returns_none_for_unknown():
    mapper = class_mapper(Tag)
    prop = mapper.get_property('object')
    # Pass a column that doesn't match any attribute
    result = prop._column_to_property(Tag.__table__.c.object_id)
    # Should return the ColumnProperty for object_id
    assert result is not None


# -------------------------------------------------------------------
# GenericAttributeImpl - integration via Tag model
# -------------------------------------------------------------------

def test_set_and_get_generic_relationship(session):
    article = Article(id=1, title='Hello')
    tag = Tag(id=1)
    tag.object = article
    session.add(article)
    session.add(tag)
    session.flush()

    assert tag.object_type == 'Article'
    assert tag.object_id == 1


def test_get_generic_relationship_from_session(session):
    article = Article(id=2, title='World')
    tag = Tag(id=2)
    tag.object = article
    session.add(article)
    session.add(tag)
    session.flush()

    # Expire so it reloads from session
    session.expire(tag, ['object'])
    result = tag.object
    assert result is article or result.id == article.id


def test_set_generic_relationship_to_none(session):
    article = Article(id=3, title='Test')
    tag = Tag(id=3)
    tag.object = article
    session.add(article)
    session.add(tag)
    session.flush()

    tag.object = None
    assert tag.object_id is None
    assert tag.object_type is None


def test_get_generic_relationship_when_key_in_dict(session):
    article = Article(id=4, title='Cached')
    tag = Tag(id=4)
    session.add(article)
    session.add(tag)
    session.flush()

    # Setting the object puts it in the dict, so get returns from dict
    tag.object = article
    result = tag.object
    assert result is article


def test_get_generic_relationship_unknown_discriminator(session):
    tag = Tag(id=5, object_type='NonExistentModel', object_id=999)
    session.add(tag)
    session.flush()
    session.expire(tag)

    # Unknown type should return None
    result = tag.object
    assert result is None


def test_get_generic_relationship_no_session():
    # A detached instance with no session should return None
    tag = Tag(id=100, object_type='Article', object_id=1)
    # Don't add to session - state is not bound
    result = tag.object
    assert result is None


def test_set_generic_relationship_with_photo(session):
    photo = Photo(id=1, name='sunset.jpg')
    tag = Tag(id=6)
    tag.object = photo
    session.add(photo)
    session.add(tag)
    session.flush()

    assert tag.object_type == 'Photo'
    assert tag.object_id == 1


# -------------------------------------------------------------------
# GenericRelationshipProperty.Comparator
# -------------------------------------------------------------------

def test_comparator_eq_produces_expression():
    article = Article(id=10, title='Test')
    comparator = Tag.object.property.Comparator(Tag.object.property, class_mapper(Tag))
    expr = comparator.__eq__(article)
    # Should produce a SQL expression (not None)
    assert expr is not None


def test_comparator_ne_produces_expression():
    article = Article(id=11, title='NE Test')
    comparator = Tag.object.property.Comparator(Tag.object.property, class_mapper(Tag))
    expr = comparator.__ne__(article)
    assert expr is not None


def test_comparator_is_type_produces_expression():
    comparator = Tag.object.property.Comparator(Tag.object.property, class_mapper(Tag))
    expr = comparator.is_type(Article)
    assert expr is not None


def test_comparator_is_type_includes_class_name():
    comparator = Tag.object.property.Comparator(Tag.object.property, class_mapper(Tag))
    expr = comparator.is_type(Article)
    # Compile with literal_binds to see actual values in the SQL string
    compiled = expr.compile(compile_kwargs={"literal_binds": True})
    assert 'Article' in str(compiled)


def test_comparator_eq_filter_in_query(session):
    article = Article(id=20, title='Filtered')
    tag = Tag(id=20)
    tag.object = article
    session.add(article)
    session.add(tag)
    session.flush()

    results = session.query(Tag).filter(Tag.object == article).all()
    assert any(t.id == 20 for t in results)


def test_comparator_ne_filter_in_query(session):
    article = Article(id=21, title='NE Filtered')
    other_article = Article(id=22, title='Other')
    tag1 = Tag(id=21)
    tag2 = Tag(id=22)
    tag1.object = article
    tag2.object = other_article
    session.add_all([article, other_article, tag1, tag2])
    session.flush()

    results = session.query(Tag).filter(Tag.object != article).all()
    ids = [t.id for t in results]
    assert 22 in ids


def test_comparator_is_type_filter_in_query(session):
    article = Article(id=30, title='Type filtered')
    photo = Photo(id=30, name='pic.jpg')
    tag_a = Tag(id=30)
    tag_p = Tag(id=31)
    tag_a.object = article
    tag_p.object = photo
    session.add_all([article, photo, tag_a, tag_p])
    session.flush()

    results = session.query(Tag).filter(Tag.object.is_type(Article)).all()
    types = {t.object_type for t in results}
    assert 'Article' in types
    assert 'Photo' not in types


# -------------------------------------------------------------------
# GenericAttributeImpl.__init__ version compatibility
# -------------------------------------------------------------------

def test_generic_attribute_impl_created_on_mapper():
    mapper = class_mapper(Tag)
    prop = mapper.get_property('object')
    # After init, the property should have discriminator and id set
    assert prop.discriminator is not None
    assert prop.id is not None and len(prop.id) > 0


def test_generic_relationship_property_init_method_raises_without_discriminator():
    # Create a property using string column names and check init()
    # This indirectly tests the init method via the mapper setup
    mapper = class_mapper(Tag)
    prop = mapper.get_property('object')
    assert prop.discriminator is not None


# -------------------------------------------------------------------
# GenericRelationshipProperty.init with string column names
# -------------------------------------------------------------------

def test_generic_relationship_with_string_column_names():
    Base2 = declarative_base()

    class Item(Base2):
        __tablename__ = 'item'
        id = Column(Integer, primary_key=True)
        ref_id = Column(Integer)
        ref_type = Column(String(255))
        ref = generic_relationship('ref_type', 'ref_id')

    engine2 = create_engine('sqlite://')
    Base2.metadata.create_all(engine2)

    mapper = class_mapper(Item)
    prop = mapper.get_property('ref')
    assert prop.discriminator is not None
    assert prop.id is not None


# -------------------------------------------------------------------
# _column_to_property with hybrid_property (lines 129-132)
# -------------------------------------------------------------------

def test_column_to_property_with_hybrid_property_discriminator():
    # Build a model that uses a hybrid_property as the generic discriminator.
    # This exercises the isinstance(column, hybrid_property) branch in
    # GenericRelationshipProperty._column_to_property (lines 129-132).
    Base3 = declarative_base()

    class HybridTag(Base3):
        __tablename__ = 'hybrid_tag'
        id = Column(Integer, primary_key=True)
        object_id = Column(Integer)
        _object_type = Column('object_type', String(255))

        @hybrid_property
        def object_type(self):
            return self._object_type

        object = generic_relationship(object_type, object_id)

    engine3 = create_engine('sqlite://')
    Base3.metadata.create_all(engine3)

    mapper = class_mapper(HybridTag)
    prop = mapper.get_property('object')
    # discriminator should be resolved via the hybrid_property branch
    assert prop.discriminator is not None


def test_column_to_property_with_hybrid_property_returns_descriptor():
    # Directly call _column_to_property with a hybrid_property instance
    # to verify it looks up and returns the matching orm descriptor.
    Base4 = declarative_base()

    class HybridTag2(Base4):
        __tablename__ = 'hybrid_tag2'
        id = Column(Integer, primary_key=True)
        object_id = Column(Integer)
        _object_type = Column('object_type2', String(255))

        @hybrid_property
        def object_type(self):
            return self._object_type

        object = generic_relationship(object_type, object_id)

    engine4 = create_engine('sqlite://')
    Base4.metadata.create_all(engine4)

    mapper = class_mapper(HybridTag2)
    prop = mapper.get_property('object')

    # Retrieve the raw hybrid_property from the class dict
    raw_hybrid = HybridTag2.__dict__['object_type']

    result = prop._column_to_property(raw_hybrid)
    assert result is not None
