import pytest
import sqlalchemy as sa
from sqlalchemy.orm import declarative_base, Session

from sqlalchemy_utils.relationships import (
    path_to_relationships,
    adapt_expr,
    inverse_join,
    relationship_to_correlation,
    chained_inverse_join,
    select_correlated_expression,
)

Base = declarative_base()

# Association table for many-to-many
post_tag = sa.Table(
    'post_tag',
    Base.metadata,
    sa.Column('post_id', sa.Integer, sa.ForeignKey('post.id')),
    sa.Column('tag_id', sa.Integer, sa.ForeignKey('tag.id')),
)


class User(Base):
    __tablename__ = 'user'
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(255))
    posts = sa.orm.relationship('Post', back_populates='author')


class Tag(Base):
    __tablename__ = 'tag'
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(100))
    posts = sa.orm.relationship('Post', secondary=post_tag, back_populates='tags')


class Post(Base):
    __tablename__ = 'post'
    id = sa.Column(sa.Integer, primary_key=True)
    title = sa.Column(sa.String(255))
    author_id = sa.Column(sa.Integer, sa.ForeignKey('user.id'))
    author = sa.orm.relationship('User', back_populates='posts')
    tags = sa.orm.relationship('Tag', secondary=post_tag, back_populates='posts')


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
def sample_data(session):
    user1 = User(name='Alice')
    user2 = User(name='Bob')
    tag1 = Tag(name='python')
    tag2 = Tag(name='sqlalchemy')
    post1 = Post(title='Post 1', author=user1, tags=[tag1, tag2])
    post2 = Post(title='Post 2', author=user2, tags=[tag1])
    session.add_all([user1, user2, tag1, tag2, post1, post2])
    session.commit()
    return user1, user2, tag1, tag2, post1, post2


# ----- path_to_relationships -----

def test_path_to_relationships_single_step():
    rels = path_to_relationships('posts', User)
    assert len(rels) == 1
    assert rels[0].key == 'posts'


def test_path_to_relationships_two_steps():
    rels = path_to_relationships('posts.tags', User)
    assert len(rels) == 2
    assert rels[0].key == 'posts'
    assert rels[1].key == 'tags'


def test_path_to_relationships_returns_list():
    result = path_to_relationships('posts', User)
    assert isinstance(result, list)


# ----- adapt_expr -----

def test_adapt_expr_returns_expression():
    alias = sa.orm.aliased(Post)
    expr = Post.id
    result = adapt_expr(expr, sa.inspect(alias).selectable)
    assert result is not None


def test_adapt_expr_with_no_selectables():
    expr = Post.id
    result = adapt_expr(expr)
    assert result is not None


def test_adapt_expr_with_multiple_selectables():
    alias1 = sa.orm.aliased(Post)
    alias2 = sa.orm.aliased(User)
    expr = Post.author_id
    result = adapt_expr(
        expr,
        sa.inspect(alias1).selectable,
        sa.inspect(alias2).selectable,
    )
    assert result is not None


# ----- inverse_join (without secondary) -----

def test_inverse_join_without_secondary():
    left_alias = sa.orm.aliased(User)
    right_alias = sa.orm.aliased(Post)
    selectable = sa.inspect(right_alias).selectable
    rel = User.posts
    result = inverse_join(selectable, left_alias, right_alias, rel)
    assert result is not None


# ----- inverse_join (with secondary) -----

def test_inverse_join_with_secondary():
    left_alias = sa.orm.aliased(Post)
    right_alias = sa.orm.aliased(Tag)
    selectable = sa.inspect(right_alias).selectable
    rel = Post.tags
    result = inverse_join(selectable, left_alias, right_alias, rel)
    assert result is not None


# ----- relationship_to_correlation -----

def test_relationship_to_correlation_without_secondary():
    alias = sa.orm.aliased(Post)
    rel = User.posts
    result = relationship_to_correlation(rel, alias)
    assert result is not None


def test_relationship_to_correlation_with_secondary():
    # When secondary exists, alias should be a table alias (sa.alias), not ORM aliased
    secondary_alias = sa.alias(post_tag)
    rel = Post.tags
    result = relationship_to_correlation(rel, secondary_alias)
    assert result is not None


# ----- chained_inverse_join -----

def test_chained_inverse_join_single_relationship():
    rels = list(reversed(path_to_relationships('posts', User)))
    selectable, aliases = chained_inverse_join(rels, Post)
    assert selectable is not None
    assert len(aliases) >= 1


def test_chained_inverse_join_two_relationships():
    rels = list(reversed(path_to_relationships('posts.tags', User)))
    selectable, aliases = chained_inverse_join(rels, Tag)
    assert selectable is not None
    assert len(aliases) >= 2


def test_chained_inverse_join_with_secondary_appends_alias():
    # When last relationship has a secondary, aliases list should include secondary alias
    # Use a single-hop path from Post to Tag (secondary=post_tag)
    rels = list(reversed(path_to_relationships('tags', Post)))
    selectable, aliases = chained_inverse_join(rels, Tag)
    # tags relationship has secondary (post_tag), so secondary alias should be added
    assert len(aliases) >= 2


# ----- select_correlated_expression -----

def test_select_correlated_expression_basic(session, sample_data):
    expr = sa.func.count(Post.id)
    query = select_correlated_expression(User, expr, 'posts', Post)
    assert query is not None
    # Execute and verify
    result = session.execute(
        sa.select(User.id, query.label('post_count'))
    ).all()
    assert len(result) > 0


def test_select_correlated_expression_returns_select():
    expr = sa.func.count(Post.id)
    query = select_correlated_expression(User, expr, 'posts', Post)
    assert hasattr(query, 'where')


def test_select_correlated_expression_with_order_by(session, sample_data):
    expr = sa.func.count(Post.id)
    query = select_correlated_expression(
        User, expr, 'posts', Post, order_by=[Post.id]
    )
    assert query is not None
    result = session.execute(
        sa.select(User.id, query.label('post_count'))
    ).all()
    assert len(result) > 0


def test_select_correlated_expression_with_from_obj(session, sample_data):
    user_alias = sa.orm.aliased(User)
    expr = sa.func.count(Post.id)
    query = select_correlated_expression(
        User, expr, 'posts', Post, from_obj=sa.inspect(user_alias).selectable
    )
    assert query is not None


def test_select_correlated_expression_correlate_false(session, sample_data):
    expr = sa.func.count(Post.id)
    query = select_correlated_expression(
        User, expr, 'posts', Post, correlate=False
    )
    assert query is not None


def test_select_correlated_expression_many_to_many(session, sample_data):
    expr = sa.func.count(Tag.id)
    query = select_correlated_expression(User, expr, 'posts.tags', Tag)
    assert query is not None
    result = session.execute(
        sa.select(User.id, query.label('tag_count'))
    ).all()
    assert len(result) > 0
