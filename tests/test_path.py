import pytest
import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, relationship

from sqlalchemy_utils.path import Path, AttrPath, get_attr


# --- SQLAlchemy models for AttrPath tests ---

class Base(DeclarativeBase):
    pass


class Article(Base):
    __tablename__ = 'article'
    id = sa.Column(sa.Integer, primary_key=True)
    author_id = sa.Column(sa.Integer, sa.ForeignKey('author.id'))
    author = relationship('Author', back_populates='articles')


class Author(Base):
    __tablename__ = 'author'
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(100))
    articles = relationship('Article', back_populates='author')


# --- Path tests ---

def test_path_init_with_string():
    p = Path('a.b.c')
    assert p.path == 'a.b.c'
    assert p.separator == '.'


def test_path_init_with_path_object():
    p1 = Path('a.b.c')
    p2 = Path(p1)
    assert p2.path == 'a.b.c'


def test_path_init_custom_separator():
    p = Path('a/b/c', separator='/')
    assert p.path == 'a/b/c'
    assert p.separator == '/'


def test_path_parts():
    p = Path('a.b.c')
    assert p.parts == ['a', 'b', 'c']


def test_path_iter():
    p = Path('a.b.c')
    assert list(p) == ['a', 'b', 'c']


def test_path_len():
    p = Path('a.b.c')
    assert len(p) == 3


def test_path_repr():
    p = Path('a.b.c')
    assert repr(p) == "Path('a.b.c')"


def test_path_index():
    p = Path('a.b.c')
    assert p.index('b') == 1


def test_path_getitem_single():
    p = Path('a.b.c')
    assert p[0] == 'a'


def test_path_getitem_slice():
    p = Path('a.b.c')
    result = p[0:2]
    assert isinstance(result, Path)
    assert result.path == 'a.b'


def test_path_eq():
    p1 = Path('a.b.c')
    p2 = Path('a.b.c')
    assert p1 == p2


def test_path_ne():
    p1 = Path('a.b.c')
    p2 = Path('x.y.z')
    assert p1 != p2


def test_path_unicode():
    p = Path('a.b.c')
    assert str(p) == 'a.b.c'


# --- get_attr tests ---

def test_get_attr_with_class():
    result = get_attr(Author, 'name')
    assert result is Author.name


def test_get_attr_with_instrumented_attribute():
    result = get_attr(Article.author, 'articles')
    assert result is Author.articles


# --- AttrPath tests ---

def test_attrpath_init():
    ap = AttrPath(Article, 'author')
    assert ap.class_ is Article
    assert str(ap.path) == 'author'
    assert len(ap.parts) == 1


def test_attrpath_iter():
    ap = AttrPath(Article, 'author')
    parts = list(ap)
    assert parts == [Article.author]


def test_attrpath_len():
    ap = AttrPath(Article, 'author')
    assert len(ap) == 1


def test_attrpath_repr():
    ap = AttrPath(Article, 'author')
    assert repr(ap) == "AttrPath(Article, 'author')"


def test_attrpath_eq():
    ap1 = AttrPath(Article, 'author')
    ap2 = AttrPath(Article, 'author')
    assert ap1 == ap2


def test_attrpath_ne():
    ap1 = AttrPath(Article, 'author')
    ap2 = AttrPath(Author, 'articles')
    assert ap1 != ap2


def test_attrpath_unicode():
    ap = AttrPath(Article, 'author')
    assert str(ap) == 'author'


def test_attrpath_index():
    ap = AttrPath(Article, 'author')
    assert ap.index(Article.author) == 0


def test_attrpath_index_not_found():
    ap = AttrPath(Article, 'author')
    assert ap.index(Author.articles) is None


def test_attrpath_getitem_single():
    ap = AttrPath(Article, 'author')
    result = ap[0]
    assert result is Article.author


def test_attrpath_getitem_slice_from_start():
    ap = AttrPath(Article, 'author')
    result = ap[0:1]
    assert isinstance(result, AttrPath)
    assert result.class_ is Article


def test_attrpath_invert():
    ap = AttrPath(Article, 'author')
    inverted = ~ap
    assert isinstance(inverted, AttrPath)
    assert inverted.class_ is Author
    assert str(inverted.path) == 'articles'


def test_attrpath_direction():
    ap = AttrPath(Article, 'author')
    direction = ap.direction
    assert direction is not None


def test_attrpath_uselist_false():
    ap = AttrPath(Article, 'author')
    assert ap.uselist is False


def test_attrpath_uselist_true():
    ap = AttrPath(Author, 'articles')
    assert ap.uselist is True


def test_attrpath_invert_raises_without_backref():
    class Base2(DeclarativeBase):
        pass

    class Foo(Base2):
        __tablename__ = 'foo_no_backref'
        id = sa.Column(sa.Integer, primary_key=True)
        bars = relationship('Bar2')

    class Bar2(Base2):
        __tablename__ = 'bar_no_backref'
        id = sa.Column(sa.Integer, primary_key=True)
        foo_id = sa.Column(sa.Integer, sa.ForeignKey('foo_no_backref.id'))

    ap = AttrPath(Foo, 'bars')
    with pytest.raises(Exception, match='has no backref'):
        ~ap
