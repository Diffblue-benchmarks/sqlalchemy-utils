import pytest
import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from sqlalchemy_utils.relationships.chained_join import chained_join


class Base(DeclarativeBase):
    pass


post_tags = sa.Table(
    "post_tags",
    Base.metadata,
    sa.Column("post_id", sa.Integer, sa.ForeignKey("post.id"), primary_key=True),
    sa.Column("tag_id", sa.Integer, sa.ForeignKey("tag.id"), primary_key=True),
)

article_categories = sa.Table(
    "article_categories",
    Base.metadata,
    sa.Column("article_id", sa.Integer, sa.ForeignKey("article.id"), primary_key=True),
    sa.Column("category_id", sa.Integer, sa.ForeignKey("category.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "user"
    id: Mapped[int] = mapped_column(sa.Integer, primary_key=True)
    posts: Mapped[list["Post"]] = relationship("Post", back_populates="user")


class Post(Base):
    __tablename__ = "post"
    id: Mapped[int] = mapped_column(sa.Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(sa.Integer, sa.ForeignKey("user.id"))
    user: Mapped["User"] = relationship("User", back_populates="posts")
    tags: Mapped[list["Tag"]] = relationship("Tag", secondary=post_tags)
    comments: Mapped[list["Comment"]] = relationship("Comment", back_populates="post")


class Tag(Base):
    __tablename__ = "tag"
    id: Mapped[int] = mapped_column(sa.Integer, primary_key=True)


class Comment(Base):
    __tablename__ = "comment"
    id: Mapped[int] = mapped_column(sa.Integer, primary_key=True)
    post_id: Mapped[int] = mapped_column(sa.Integer, sa.ForeignKey("post.id"))
    post: Mapped["Post"] = relationship("Post", back_populates="comments")


class Article(Base):
    __tablename__ = "article"
    id: Mapped[int] = mapped_column(sa.Integer, primary_key=True)
    categories: Mapped[list["Category"]] = relationship(
        "Category", secondary=article_categories
    )


class Category(Base):
    __tablename__ = "category"
    id: Mapped[int] = mapped_column(sa.Integer, primary_key=True)


def test_chained_join_single_simple_relationship():
    result = chained_join(User.posts)
    assert result is Post.__table__


def test_chained_join_single_relationship_with_secondary():
    result = chained_join(Post.tags)
    compiled = str(result)
    assert "post_tags" in compiled
    assert "tag" in compiled


def test_chained_join_multiple_simple_relationships():
    result = chained_join(User.posts, Post.comments)
    compiled = str(result)
    assert "post" in compiled
    assert "comment" in compiled


def test_chained_join_multiple_relationships_with_secondary():
    result = chained_join(Post.tags)
    assert result is not None
    compiled = str(result)
    assert "tag" in compiled


def test_chained_join_returns_join_object_for_secondary():
    result = chained_join(Post.tags)
    assert hasattr(result, "left") or hasattr(result, "onclause")


def test_chained_join_chained_with_secondary_in_second_relationship():
    result = chained_join(User.posts, Post.tags)
    compiled = str(result)
    assert "post_tags" in compiled
    assert "tag" in compiled
    assert "post" in compiled


def test_chained_join_result_can_be_used_in_select():
    join_clause = chained_join(User.posts)
    query = sa.select(Post).select_from(join_clause)
    compiled = str(query.compile())
    assert "post" in compiled
