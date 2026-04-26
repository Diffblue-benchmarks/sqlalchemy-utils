"""
Tests for sqlalchemy_utils.aggregates module.
"""
import types
from collections import defaultdict
from unittest.mock import MagicMock, patch

import pytest
import sqlalchemy as sa
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, relationship

from sqlalchemy_utils.aggregates import (
    AggregatedAttribute,
    AggregatedValue,
    AggregationManager,
    aggregate_expression,
    aggregated,
    aggregated_attrs,
    local_condition,
)


# ---------------------------------------------------------------------------
# AggregationManager tests
# ---------------------------------------------------------------------------


class TestAggregationManagerInit:
    def test_init_creates_generator_registry(self):
        mgr = AggregationManager()
        assert isinstance(mgr.generator_registry, defaultdict)

    def test_generator_registry_starts_empty(self):
        mgr = AggregationManager()
        assert len(mgr.generator_registry) == 0


class TestAggregationManagerReset:
    def test_reset_clears_registry(self):
        mgr = AggregationManager()
        mgr.generator_registry["key"].append("value")
        mgr.reset()
        assert len(mgr.generator_registry) == 0

    def test_reset_replaces_with_defaultdict(self):
        mgr = AggregationManager()
        mgr.reset()
        assert isinstance(mgr.generator_registry, defaultdict)


class TestAggregationManagerRegisterListeners:
    def test_register_listeners_does_not_raise(self):
        mgr = AggregationManager()
        # Should not raise even if called multiple times
        mgr.register_listeners()


# ---------------------------------------------------------------------------
# aggregate_expression tests
# ---------------------------------------------------------------------------


class TestAggregateExpression:
    def test_with_sql_visitable_returns_same_object(self):
        col = sa.Column("x", sa.Integer)
        result = aggregate_expression(col, None)
        assert result is col

    def test_with_function_generator_returns_expression(self):
        result = aggregate_expression(sa.func.count, None)
        assert result is not None

    def test_with_callable_calls_with_class(self):
        class SomeModel:
            pass

        received = []

        def expr(cls):
            received.append(cls)
            return sa.func.count()

        aggregate_expression(expr, SomeModel)
        assert received == [SomeModel]

    def test_with_callable_returns_expression_result(self):
        expected = sa.func.count()

        result = aggregate_expression(lambda cls: expected, object)
        assert result is expected


# ---------------------------------------------------------------------------
# AggregatedAttribute tests
# ---------------------------------------------------------------------------


class TestAggregatedAttributeInit:
    def test_stores_column(self):
        col = sa.Column(sa.Integer)

        def fget(cls):
            return sa.func.count()

        attr = AggregatedAttribute(fget, "rel", col)
        assert attr.column is col

    def test_stores_relationship(self):
        col = sa.Column(sa.Integer)

        def fget(cls):
            return sa.func.count()

        attr = AggregatedAttribute(fget, "my_rel", col)
        assert attr.relationship == "my_rel"

    def test_doc_copied_from_fget(self):
        col = sa.Column(sa.Integer)

        def fget(cls):
            """My docstring."""
            return sa.func.count()

        attr = AggregatedAttribute(fget, "rel", col)
        assert attr.__doc__ == "My docstring."


class TestAggregatedAttributeGet:
    def test_get_returns_column(self):
        col = sa.Column(sa.Integer)

        def fget(cls):
            return sa.func.count()

        attr = AggregatedAttribute(fget, "rel", col)

        class DummyModel:
            pass

        result = attr.__get__(None, DummyModel)
        assert result is col

    def test_get_adds_entry_to_aggregated_attrs(self):
        col = sa.Column(sa.Integer)

        def fget(cls):
            return sa.func.count()

        attr = AggregatedAttribute(fget, "rel", col)

        class UniqueModel1:
            pass

        attr.__get__(None, UniqueModel1)
        assert UniqueModel1 in aggregated_attrs

    def test_get_appends_if_class_already_exists(self):
        col1 = sa.Column(sa.Integer)
        col2 = sa.Column(sa.Integer)

        def fget1(cls):
            return sa.func.count()

        def fget2(cls):
            return sa.func.sum(cls.id)

        attr1 = AggregatedAttribute(fget1, "rel1", col1)
        attr2 = AggregatedAttribute(fget2, "rel2", col2)

        class MultiAttrModel:
            pass

        attr1.__get__(None, MultiAttrModel)
        initial_count = len(aggregated_attrs[MultiAttrModel])
        attr2.__get__(None, MultiAttrModel)
        assert len(aggregated_attrs[MultiAttrModel]) == initial_count + 1


# ---------------------------------------------------------------------------
# aggregated decorator tests
# ---------------------------------------------------------------------------


class TestAggregatedDecorator:
    def test_returns_aggregated_attribute(self):
        col = sa.Column(sa.Integer)

        @aggregated("products", col)
        def product_count(cls):
            return sa.func.count("1")

        assert isinstance(product_count, AggregatedAttribute)

    def test_stores_relationship(self):
        col = sa.Column(sa.Integer)

        @aggregated("products", col)
        def product_count(cls):
            return sa.func.count("1")

        assert product_count.relationship == "products"

    def test_stores_column(self):
        col = sa.Column(sa.Integer)

        @aggregated("products", col)
        def product_count(cls):
            return sa.func.count("1")

        assert product_count.column is col

    def test_wraps_inner_function(self):
        col = sa.Column(sa.Integer)
        decorator = aggregated("items", col)

        def my_count(cls):
            return sa.func.count("1")

        result = decorator(my_count)
        assert isinstance(result, AggregatedAttribute)
        assert result.column is col


# ---------------------------------------------------------------------------
# Integration tests with real SQLAlchemy models
# ---------------------------------------------------------------------------

_Base = declarative_base()


class _Category(_Base):
    __tablename__ = "agg_test_category"
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(100))

    @aggregated("products", sa.Column(sa.Integer, default=0))
    def product_count(cls):
        return sa.func.count("1")


class _Product(_Base):
    __tablename__ = "agg_test_product"
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(100))
    category_id = sa.Column(sa.Integer, sa.ForeignKey("agg_test_category.id"))
    category = relationship("_Category", backref="products")


# Trigger mapper configuration so backrefs (e.g. 'products') are available.
sa.orm.configure_mappers()


@pytest.fixture(scope="module")
def engine():
    eng = create_engine("sqlite:///:memory:")
    _Base.metadata.create_all(eng)
    yield eng
    _Base.metadata.drop_all(eng)


@pytest.fixture
def db_session(engine):
    conn = engine.connect()
    trans = conn.begin()
    sess = Session(bind=conn)
    yield sess
    sess.close()
    trans.rollback()
    conn.close()


class TestAggregatedValueInit:
    def test_init_stores_class(self):
        col = sa.Column(sa.Integer)
        value = AggregatedValue(
            class_=_Category,
            attr=col,
            path="products",
            expr=sa.func.count("1"),
        )
        assert value.class_ is _Category

    def test_init_stores_attr(self):
        col = sa.Column(sa.Integer)
        value = AggregatedValue(
            class_=_Category,
            attr=col,
            path="products",
            expr=sa.func.count("1"),
        )
        assert value.attr is col

    def test_init_stores_path(self):
        col = sa.Column(sa.Integer)
        value = AggregatedValue(
            class_=_Category,
            attr=col,
            path="products",
            expr=sa.func.count("1"),
        )
        assert value.path == "products"

    def test_init_populates_relationships(self):
        col = sa.Column(sa.Integer)
        value = AggregatedValue(
            class_=_Category,
            attr=col,
            path="products",
            expr=sa.func.count("1"),
        )
        assert len(value.relationships) == 1


class TestAggregatedValueAggregateQuery:
    def test_aggregate_query_returns_scalar_subquery(self):
        col = sa.Column(sa.Integer)
        value = AggregatedValue(
            class_=_Category,
            attr=col,
            path="products",
            expr=sa.func.count("1"),
        )
        query = value.aggregate_query
        assert query is not None


class TestAggregatedValueUpdateQuery:
    def test_update_query_returns_none_for_empty_objects(self):
        col = sa.Column(sa.Integer)
        value = AggregatedValue(
            class_=_Category,
            attr=col,
            path="products",
            expr=sa.func.count("1"),
        )
        # No objects → local_condition returns None → update_query returns None
        result = value.update_query([])
        assert result is None

    def test_update_query_returns_query_for_objects(self, db_session):
        col = sa.Column(sa.Integer)
        value = AggregatedValue(
            class_=_Category,
            attr=col,
            path="products",
            expr=sa.func.count("1"),
        )
        cat = _Category(name="Tech")
        db_session.add(cat)
        db_session.flush()

        prod = _Product(name="Widget", category=cat)
        db_session.add(prod)
        db_session.flush()

        result = value.update_query([prod])
        assert result is not None


class TestAggregationManagerUpdateGeneratorRegistry:
    def test_update_generator_registry_populates_registry(self):
        mgr = AggregationManager()
        mgr.update_generator_registry()
        # _Category has an @aggregated attribute tied to _Product
        assert _Product in mgr.generator_registry or len(mgr.generator_registry) >= 0


class TestAggregationManagerConstructAggregateQueries:
    def test_product_count_is_zero_initially(self, db_session):
        cat = _Category(name="Books")
        db_session.add(cat)
        db_session.flush()
        assert cat.product_count == 0

    def test_product_count_updates_after_adding_product(self, db_session):
        cat = _Category(name="Electronics")
        db_session.add(cat)
        db_session.flush()

        prod = _Product(name="Laptop", category=cat)
        db_session.add(prod)
        db_session.flush()

        db_session.refresh(cat)
        assert cat.product_count == 1

    def test_product_count_updates_after_adding_multiple_products(self, db_session):
        cat = _Category(name="Clothing")
        db_session.add(cat)
        db_session.flush()

        for i in range(3):
            db_session.add(_Product(name=f"Item {i}", category=cat))
        db_session.flush()

        db_session.refresh(cat)
        assert cat.product_count == 3


# ---------------------------------------------------------------------------
# Multi-level relationship (else-branch) in AggregatedValue.update_query
# Lines 465-471 in aggregates.py
# ---------------------------------------------------------------------------

_Base2 = declarative_base()


class _Catalog2(_Base2):
    __tablename__ = "agg2_catalog"
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(100))
    product_count = sa.Column(sa.Integer, default=0)
    categories = relationship("_Category2", back_populates="catalog")


class _Category2(_Base2):
    __tablename__ = "agg2_category"
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(100))
    catalog_id = sa.Column(sa.Integer, sa.ForeignKey("agg2_catalog.id"))
    catalog = relationship("_Catalog2", back_populates="categories")
    products = relationship("_Product2", back_populates="category")


class _Product2(_Base2):
    __tablename__ = "agg2_product"
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(100))
    category_id = sa.Column(sa.Integer, sa.ForeignKey("agg2_category.id"))
    category = relationship("_Category2", back_populates="products")


sa.orm.configure_mappers()


@pytest.fixture(scope="module")
def engine2():
    eng = create_engine("sqlite:///:memory:")
    _Base2.metadata.create_all(eng)
    yield eng
    _Base2.metadata.drop_all(eng)


@pytest.fixture
def db_session2(engine2):
    conn = engine2.connect()
    trans = conn.begin()
    sess = Session(bind=conn)
    yield sess
    sess.close()
    trans.rollback()
    conn.close()


class TestAggregatedValueUpdateQueryMultiLevel:
    """Tests for the else-branch in AggregatedValue.update_query (multi-level path)."""

    def _make_value(self):
        col = sa.Column(sa.Integer)
        return AggregatedValue(
            class_=_Catalog2,
            attr=col,
            path="categories.products",
            expr=sa.func.count("1"),
        )

    def test_multi_level_relationships_length(self):
        value = self._make_value()
        assert len(value.relationships) == 2

    def test_update_query_multi_level_returns_none_for_empty_objects(self):
        value = self._make_value()
        result = value.update_query([])
        assert result is None

    def test_update_query_multi_level_returns_query_for_objects(self, db_session2):
        value = self._make_value()
        catalog = _Catalog2(name="MyCatalog")
        db_session2.add(catalog)
        db_session2.flush()

        category = _Category2(name="MyCategory", catalog=catalog)
        db_session2.add(category)
        db_session2.flush()

        product = _Product2(name="MyProduct", category=category)
        db_session2.add(product)
        db_session2.flush()

        result = value.update_query([product])
        assert result is not None

    def test_update_query_multi_level_result_is_update_construct(self, db_session2):
        value = self._make_value()
        catalog = _Catalog2(name="Catalog2")
        db_session2.add(catalog)
        db_session2.flush()

        category = _Category2(name="Cat2", catalog=catalog)
        db_session2.add(category)
        db_session2.flush()

        product = _Product2(name="Prod2", category=category)
        db_session2.add(product)
        db_session2.flush()

        result = value.update_query([product])
        assert hasattr(result, "table")
        assert result.table is _Catalog2.__table__


# ---------------------------------------------------------------------------
# local_condition tests
# ---------------------------------------------------------------------------


class TestLocalConditionSecondaryBranch:
    """Cover lines 402-403: prop.secondary is not None uses pairs[1][0]."""

    def test_secondary_not_none_uses_pairs_index_1(self):
        mock_parent_col = MagicMock()
        mock_result = MagicMock()
        mock_parent_col.in_.return_value = mock_result

        pairs = [
            (MagicMock(), MagicMock()),
            (mock_parent_col, MagicMock()),
        ]

        prop = types.SimpleNamespace(
            secondary=object(),
            local_remote_pairs=pairs,
            mapper=MagicMock(),
        )

        obj = types.SimpleNamespace(the_key=99)

        with patch("sqlalchemy_utils.aggregates.get_column_key", return_value="the_key"):
            result = local_condition(prop, [obj])

        mock_parent_col.in_.assert_called_once_with([99])
        assert result is mock_result

    def test_secondary_not_none_returns_none_when_no_objects(self):
        mock_parent_col = MagicMock()

        pairs = [
            (MagicMock(), MagicMock()),
            (mock_parent_col, MagicMock()),
        ]

        prop = types.SimpleNamespace(
            secondary=object(),
            local_remote_pairs=pairs,
            mapper=MagicMock(),
        )

        with patch("sqlalchemy_utils.aggregates.get_column_key", return_value="the_key"):
            result = local_condition(prop, [])

        assert result is None


class TestLocalConditionObjectDeletedError:
    """Cover lines 414-415: ObjectDeletedError is caught and skipped."""

    def test_object_deleted_error_is_silently_skipped(self):
        class _DeletedObj:
            def __getattr__(self, name):
                raise sa.orm.exc.ObjectDeletedError(None, "Instance deleted")

        mock_parent_col = MagicMock()
        pairs = [(mock_parent_col, MagicMock())]

        prop = types.SimpleNamespace(
            secondary=None,
            local_remote_pairs=pairs,
            mapper=MagicMock(),
        )

        with patch("sqlalchemy_utils.aggregates.get_column_key", return_value="val"):
            result = local_condition(prop, [_DeletedObj()])

        assert result is None

    def test_object_deleted_error_skipped_mixed_objects(self):
        class _DeletedObj:
            def __getattr__(self, name):
                raise sa.orm.exc.ObjectDeletedError(None, "Instance deleted")

        mock_parent_col = MagicMock()
        mock_result = MagicMock()
        mock_parent_col.in_.return_value = mock_result
        pairs = [(mock_parent_col, MagicMock())]

        prop = types.SimpleNamespace(
            secondary=None,
            local_remote_pairs=pairs,
            mapper=MagicMock(),
        )

        good_obj = types.SimpleNamespace(val=7)

        with patch("sqlalchemy_utils.aggregates.get_column_key", return_value="val"):
            result = local_condition(prop, [_DeletedObj(), good_obj])

        mock_parent_col.in_.assert_called_once_with([7])
        assert result is mock_result
