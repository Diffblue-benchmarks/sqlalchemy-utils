import pytest
import sqlalchemy as sa
from sqlalchemy.orm import declarative_base, Session

from sqlalchemy_utils.observer import PropertyObserver, observes


# ─── fixtures ────────────────────────────────────────────────────────────────

Base = declarative_base()


class Category(Base):
    __tablename__ = 'observer_test_category'
    id = sa.Column(sa.Integer, primary_key=True)
    catalog_id = sa.Column(sa.Integer, sa.ForeignKey('observer_test_catalog.id'))
    products = sa.orm.relationship('Product', backref='category')


class Product(Base):
    __tablename__ = 'observer_test_product'
    id = sa.Column(sa.Integer, primary_key=True)
    price = sa.Column(sa.Numeric)
    category_id = sa.Column(sa.Integer, sa.ForeignKey('observer_test_category.id'))


class Catalog(Base):
    __tablename__ = 'observer_test_catalog'
    id = sa.Column(sa.Integer, primary_key=True)
    category_count = sa.Column(sa.Integer, default=0)
    product_count = sa.Column(sa.Integer, default=0)

    categories = sa.orm.relationship('Category', backref='catalog')

    @observes('categories')
    def category_observer(self, categories):
        self.category_count = len(categories)

    @observes('categories.products')
    def product_observer(self, products):
        self.product_count = len(products)


class Order(Base):
    __tablename__ = 'observer_test_order'
    id = sa.Column(sa.Integer, primary_key=True)
    unit_price = sa.Column(sa.Integer)
    amount = sa.Column(sa.Integer)
    total_price = sa.Column(sa.Integer)

    @observes('amount', 'unit_price')
    def total_price_observer(self, amount, unit_price):
        self.total_price = (amount or 0) * (unit_price or 0)


@pytest.fixture(scope='module')
def engine():
    eng = sa.create_engine('sqlite://')
    Base.metadata.create_all(eng)
    return eng


@pytest.fixture
def session(engine):
    with Session(engine) as s:
        yield s


# ─── PropertyObserver unit tests ─────────────────────────────────────────────

def test_property_observer_init():
    obs = PropertyObserver()
    assert obs.callback_map is not None
    assert obs.generator_registry is not None
    assert len(obs.listener_args) == 3


def test_property_observer_repr():
    obs = PropertyObserver()
    assert repr(obs) == '<PropertyObserver>'


def test_register_and_remove_listeners():
    obs = PropertyObserver()
    obs.register_listeners()
    # calling register_listeners twice should not raise (contains check)
    obs.register_listeners()
    obs.remove_listeners()


def test_update_generator_registry():
    obs = PropertyObserver()

    class FakeClass:
        def my_method(self):
            pass

        my_method.__observes__ = ('some_attr',)

    obs.update_generator_registry(None, FakeClass)
    assert FakeClass in obs.generator_registry
    assert obs.generator_registry[FakeClass] == [FakeClass.my_method]


def test_update_generator_registry_ignores_non_observers():
    obs = PropertyObserver()

    class FakeClass:
        def plain_method(self):
            pass

    obs.update_generator_registry(None, FakeClass)
    assert FakeClass not in obs.generator_registry


# ─── observes decorator tests ─────────────────────────────────────────────────

def test_observes_sets_observes_attribute():
    @observes('some_path')
    def my_func(self):
        pass

    assert hasattr(my_func, '__observes__')
    assert my_func.__observes__ == ('some_path',)


def test_observes_wrapper_calls_original():
    called_with = []

    @observes('some_path')
    def my_func(self, *args, **kwargs):
        called_with.append((args, kwargs))
        return 42

    result = my_func(object(), 1, 2, key='val')
    assert result == 42
    assert called_with == [((1, 2), {'key': 'val'})]


def test_observes_multiple_paths():
    @observes('path_a', 'path_b')
    def my_func(self, a, b):
        pass

    assert my_func.__observes__ == ('path_a', 'path_b')


# ─── integration tests ────────────────────────────────────────────────────────

def test_category_observer_on_add(session):
    catalog = Catalog()
    catalog.categories = [Category(), Category()]
    session.add(catalog)
    session.commit()
    assert catalog.category_count == 2


def test_category_observer_on_delete(session):
    catalog = Catalog()
    cat1 = Category()
    cat2 = Category()
    catalog.categories = [cat1, cat2]
    session.add(catalog)
    session.commit()

    catalog.categories.remove(cat1)
    session.commit()
    assert catalog.category_count == 1


def test_product_observer_nested(session):
    catalog = Catalog()
    category = Category(products=[Product(), Product()])
    catalog.categories = [category]
    session.add(catalog)
    session.commit()
    assert catalog.product_count == 2


def test_product_observer_updates_on_nested_change(session):
    catalog = Catalog()
    category = Category(products=[Product()])
    catalog.categories = [category]
    session.add(catalog)
    session.commit()

    category.products.append(Product())
    session.commit()
    assert catalog.product_count == 2


def test_multi_column_observer(session):
    order = Order(unit_price=10, amount=5)
    session.add(order)
    session.commit()
    assert order.total_price == 50


def test_multi_column_observer_update(session):
    order = Order(unit_price=10, amount=5)
    session.add(order)
    session.commit()

    order.amount = 3
    session.commit()
    assert order.total_price == 30


def test_observer_with_custom_observer_instance():
    custom_obs = PropertyObserver()

    @observes('field', observer=custom_obs)
    def my_func(self, field):
        pass

    assert my_func.__observes__ == ('field',)
