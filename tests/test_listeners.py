import pytest
import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, Session

from sqlalchemy_utils.listeners import (
    auto_delete_orphans,
    coercion_listener,
    force_auto_coercion,
    force_instant_defaults,
    instant_defaults_listener,
)
from sqlalchemy_utils.exceptions import ImproperlyConfigured


class Base(DeclarativeBase):
    pass


tagging = sa.Table(
    'tagging',
    Base.metadata,
    sa.Column('tag_id', sa.Integer, sa.ForeignKey('tag.id', ondelete='CASCADE'), primary_key=True),
    sa.Column('entry_id', sa.Integer, sa.ForeignKey('entry.id', ondelete='CASCADE'), primary_key=True),
)


class Tag(Base):
    __tablename__ = 'tag'
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(100), unique=True, nullable=False)

    def __init__(self, name=None):
        self.name = name


class Entry(Base):
    __tablename__ = 'entry'
    id = sa.Column(sa.Integer, primary_key=True)
    tags = sa.orm.relationship('Tag', secondary=tagging, backref='entries')


@pytest.fixture(scope='module')
def engine():
    e = sa.create_engine('sqlite://')
    Base.metadata.create_all(e)
    return e


@pytest.fixture
def session(engine):
    s = Session(engine)
    yield s
    s.rollback()
    s.close()


# ---- coercion_listener ----

def test_coercion_listener_skips_properties_without_coercion_listener(engine):
    mapper = sa.inspect(Tag)
    # Should not raise; columns without coercion_listener are skipped
    coercion_listener(mapper, Tag)


# ---- instant_defaults_listener ----

def test_instant_defaults_listener_applies_scalar_default():
    Base2 = DeclarativeBase.__class_getitem__('Base2') if False else None

    class Base3(DeclarativeBase):
        pass

    class Document(Base3):
        __tablename__ = 'document_instant'
        id = sa.Column(sa.Integer, primary_key=True)
        status = sa.Column(sa.String(50), default='draft')

    engine2 = sa.create_engine('sqlite://')
    Base3.metadata.create_all(engine2)

    with Session(engine2) as s:
        force_instant_defaults()
        doc = Document()
        assert doc.status == 'draft'


def test_instant_defaults_listener_applies_callable_default():
    class Base4(DeclarativeBase):
        pass

    import datetime

    class Note(Base4):
        __tablename__ = 'note_instant'
        id = sa.Column(sa.Integer, primary_key=True)
        created = sa.Column(sa.DateTime, default=datetime.datetime.now)

    engine3 = sa.create_engine('sqlite://')
    Base4.metadata.create_all(engine3)

    force_instant_defaults()
    note = Note()
    assert note.created is not None
    import datetime as dt
    assert isinstance(note.created, dt.datetime)


def test_instant_defaults_listener_preserves_kwargs():
    class Base5(DeclarativeBase):
        pass

    class Widget(Base5):
        __tablename__ = 'widget_instant'
        id = sa.Column(sa.Integer, primary_key=True)
        color = sa.Column(sa.String(50), default='red')

    engine4 = sa.create_engine('sqlite://')
    Base5.metadata.create_all(engine4)

    force_instant_defaults()
    w = Widget(color='blue')
    # Explicit kwarg should not be overridden by the default
    assert w.color == 'blue'


# ---- force_auto_coercion ----

def test_force_auto_coercion_with_default_mapper():
    # Should not raise and should register mapper_configured event
    force_auto_coercion()


def test_force_auto_coercion_with_explicit_mapper():
    mapper = sa.inspect(Tag)
    # Should register event on the specific mapper without error
    force_auto_coercion(mapper=sa.orm.Mapper)


# ---- force_instant_defaults ----

def test_force_instant_defaults_with_default_mapper():
    force_instant_defaults()


def test_force_instant_defaults_with_explicit_mapper():
    force_instant_defaults(mapper=sa.orm.Mapper)


# ---- auto_delete_orphans ----

def test_auto_delete_orphans_raises_without_backref():
    class Base6(DeclarativeBase):
        pass

    class Foo(Base6):
        __tablename__ = 'foo'
        id = sa.Column(sa.Integer, primary_key=True)

    class Bar(Base6):
        __tablename__ = 'bar'
        id = sa.Column(sa.Integer, primary_key=True)
        foo_id = sa.Column(sa.Integer, sa.ForeignKey('foo.id'))
        # No backref on the relationship
        foos = sa.orm.relationship('Foo')

    with pytest.raises(ImproperlyConfigured):
        auto_delete_orphans(Bar.foos)


def test_auto_delete_orphans_sets_up_listener(session):
    auto_delete_orphans(Entry.tags)

    e1 = Entry()
    e2 = Entry()
    t1 = Tag('orphan_test_1')
    t2 = Tag('orphan_test_2')
    t3 = Tag('orphan_test_3')

    e1.tags.extend([t1, t2])
    e2.tags.extend([t2, t3])
    session.add_all([e1, e2])
    session.commit()

    assert session.query(Tag).count() >= 3

    e1.tags.remove(t2)
    session.commit()

    # t2 still has e2 as parent, so it should not be deleted
    assert session.query(Tag).filter_by(name='orphan_test_2').count() == 1

    e2.tags.remove(t2)
    session.commit()

    # t2 is now an orphan (no parents), so it should be deleted
    assert session.query(Tag).filter_by(name='orphan_test_2').count() == 0


def test_auto_delete_orphans_on_parent_deletion(session):
    auto_delete_orphans(Entry.tags)

    e = Entry()
    t = Tag('orphan_delete_test')
    e.tags.append(t)
    session.add(e)
    session.commit()

    session.delete(e)
    session.commit()

    assert session.query(Tag).filter_by(name='orphan_delete_test').count() == 0


def test_auto_delete_orphans_with_tuple_backref():
    class Base7(DeclarativeBase):
        pass

    secondary = sa.Table(
        'ba_bc',
        Base7.metadata,
        sa.Column('ba_id', sa.Integer, sa.ForeignKey('ba.id'), primary_key=True),
        sa.Column('bc_id', sa.Integer, sa.ForeignKey('bc.id'), primary_key=True),
    )

    class Ba(Base7):
        __tablename__ = 'ba'
        id = sa.Column(sa.Integer, primary_key=True)
        bcs = sa.orm.relationship(
            'Bc',
            secondary=secondary,
            backref=sa.orm.backref('bas', lazy='dynamic')
        )

    class Bc(Base7):
        __tablename__ = 'bc'
        id = sa.Column(sa.Integer, primary_key=True)

    engine5 = sa.create_engine('sqlite://')
    Base7.metadata.create_all(engine5)

    # Should not raise - backref here is a tuple
    auto_delete_orphans(Ba.bcs)
