import pytest
from unittest.mock import MagicMock, patch, PropertyMock
import sqlalchemy as sa
from sqlalchemy.types import Integer, String

from sqlalchemy_utils.exceptions import ImproperlyConfigured
from sqlalchemy_utils.types import pg_composite
from sqlalchemy_utils.types.pg_composite import (
    CompositeElement,
    CompositeType,
    _compile_pgelem,
    get_driver_connection,
    attach_composite_listeners,
    remove_composite_listeners,
    before_create,
    after_drop,
    register_composites,
    _visit_create_composite_type,
    _visit_drop_composite_type,
    CreateCompositeType,
    DropCompositeType,
    registered_composites,
)


class MockCompositeCaster:
    """A real class (not MagicMock) so it can be subclassed in CompositeType.__init__."""
    pass


def make_composite_type(name, columns):
    """Helper to create a CompositeType with mocked psycopg2."""
    mock_psycopg2 = MagicMock()
    with patch.object(pg_composite, 'psycopg2', mock_psycopg2), \
         patch.object(pg_composite, 'CompositeCaster', MockCompositeCaster), \
         patch.object(pg_composite, 'attach_composite_listeners'):
        ct = CompositeType(name, columns)
    return ct


class TestCompositeElement:
    def test_init_sets_name(self):
        base = sa.literal(1)
        elem = CompositeElement(base, 'amount', Integer)
        assert elem.name == 'amount'

    def test_init_sets_type_instance(self):
        base = sa.literal(1)
        elem = CompositeElement(base, 'amount', Integer)
        assert isinstance(elem.type, Integer)

    def test_init_accepts_type_instance(self):
        base = sa.literal(1)
        elem = CompositeElement(base, 'currency', String())
        assert isinstance(elem.type, String)

    def test_init_stores_base_in_clauses(self):
        base = sa.literal(42)
        elem = CompositeElement(base, 'amount', Integer)
        assert elem.clauses is not None


class TestCompilePgElem:
    def test_compile_pgelem_format(self):
        mock_expr = MagicMock()
        mock_compiler = MagicMock()
        mock_compiler.process.return_value = 'tbl_col'
        mock_expr.name = 'amount'
        result = _compile_pgelem(mock_expr, mock_compiler)
        assert result == '(tbl_col).amount'

    def test_compile_pgelem_uses_expr_name(self):
        mock_expr = MagicMock()
        mock_compiler = MagicMock()
        mock_compiler.process.return_value = 'base'
        mock_expr.name = 'currency'
        result = _compile_pgelem(mock_expr, mock_compiler)
        assert result == '(base).currency'


class TestCompositeTypeInitError:
    def test_init_raises_improperly_configured_without_psycopg2(self):
        with patch.object(pg_composite, 'psycopg2', None):
            with pytest.raises(ImproperlyConfigured):
                CompositeType('test_type', [sa.Column('id', Integer)])


class TestCompositeTypeWithMockedPsycopg2:
    @pytest.fixture(autouse=True)
    def setup(self):
        saved = dict(registered_composites)
        registered_composites.clear()
        columns = [sa.Column('currency', String()), sa.Column('amount', Integer())]
        self.columns = columns
        self.ct = make_composite_type('money_type', columns)
        registered_composites['money_type'] = self.ct
        yield
        registered_composites.clear()
        registered_composites.update(saved)

    def test_get_col_spec_returns_name(self):
        assert self.ct.get_col_spec() == 'money_type'

    def test_type_cls_is_namedtuple(self):
        instance = self.ct.type_cls(currency='USD', amount=15)
        assert instance.currency == 'USD'
        assert instance.amount == 15

    def test_registered_in_composites(self):
        assert 'money_type' in registered_composites

    def test_reuses_existing_type_cls_on_second_init(self):
        existing_type_cls = self.ct.type_cls
        ct2 = make_composite_type('money_type', self.columns)
        assert ct2.type_cls is existing_type_cls

    def test_caster_make_returns_namedtuple(self):
        caster_instance = self.ct.caster()
        result = caster_instance.make(['USD', 15])
        assert result.currency == 'USD'
        assert result.amount == 15

    def test_bind_processor_returns_callable(self):
        dialect = MagicMock()
        processor = self.ct.bind_processor(dialect)
        assert callable(processor)

    def test_bind_processor_returns_none_for_none_input(self):
        dialect = MagicMock()
        processor = self.ct.bind_processor(dialect)
        assert processor(None) is None

    def test_bind_processor_with_list_value(self):
        dialect = MagicMock()
        processor = self.ct.bind_processor(dialect)
        result = processor(['USD', 15])
        assert result.currency == 'USD'
        assert result.amount == 15

    def test_bind_processor_with_dict_value(self):
        dialect = MagicMock()
        processor = self.ct.bind_processor(dialect)
        result = processor({'currency': 'USD', 'amount': 15})
        assert result.currency == 'USD'
        assert result.amount == 15

    def test_result_processor_returns_callable(self):
        dialect = MagicMock()
        processor = self.ct.result_processor(dialect, None)
        assert callable(processor)

    def test_result_processor_returns_none_for_none_input(self):
        dialect = MagicMock()
        processor = self.ct.result_processor(dialect, None)
        assert processor(None) is None

    def test_result_processor_processes_namedtuple_value(self):
        dialect = MagicMock()
        processor = self.ct.result_processor(dialect, None)
        real_value = self.ct.type_cls(currency='USD', amount=15)
        result = processor(real_value)
        assert result.currency == 'USD'
        assert result.amount == 15

    def test_comparator_factory_getattr_returns_composite_element(self):
        comparator = CompositeType.comparator_factory.__new__(
            CompositeType.comparator_factory
        )
        comparator.type = MagicMock()
        comparator.type.typemap = {'amount': Integer()}
        comparator.expr = sa.literal(1)
        result = comparator.__getattr__('amount')
        assert isinstance(result, CompositeElement)
        assert result.name == 'amount'

    def test_comparator_factory_getattr_raises_key_error_for_missing(self):
        comparator = CompositeType.comparator_factory.__new__(
            CompositeType.comparator_factory
        )
        comparator.type = MagicMock()
        comparator.type.typemap = {}
        comparator.expr = sa.literal(1)
        # Set name via object.__setattr__ to bypass __getattr__ lookup
        object.__setattr__(comparator, 'name', 'money_type')
        with pytest.raises(KeyError):
            comparator.__getattr__('nonexistent_field')


class TestGetDriverConnection:
    def test_get_driver_connection_sqlalchemy2_path(self):
        driver_conn = MagicMock()
        connection = MagicMock()
        connection.connection.driver_connection = driver_conn
        result = get_driver_connection(connection)
        assert result is driver_conn

    def test_get_driver_connection_sqlalchemy1_fallback(self):
        inner_inner_conn = MagicMock()

        class FakeInnerConn:
            connection = inner_inner_conn

        class FakeConnection:
            connection = FakeInnerConn()

        result = get_driver_connection(FakeConnection())
        assert result is inner_inner_conn


class TestAttachRemoveCompositeListeners:
    def test_attach_adds_listeners(self):
        remove_composite_listeners()
        attach_composite_listeners()
        assert sa.event.contains(sa.MetaData, 'before_create', before_create)
        assert sa.event.contains(sa.MetaData, 'after_drop', after_drop)
        remove_composite_listeners()

    def test_attach_is_idempotent(self):
        remove_composite_listeners()
        attach_composite_listeners()
        attach_composite_listeners()
        assert sa.event.contains(sa.MetaData, 'before_create', before_create)
        remove_composite_listeners()

    def test_remove_removes_listeners(self):
        attach_composite_listeners()
        remove_composite_listeners()
        assert not sa.event.contains(sa.MetaData, 'before_create', before_create)
        assert not sa.event.contains(sa.MetaData, 'after_drop', after_drop)

    def test_remove_is_idempotent(self):
        remove_composite_listeners()
        remove_composite_listeners()


class TestBeforeCreate:
    def test_before_create_calls_create_on_each_composite(self):
        mock_composite = MagicMock()
        mock_connection = MagicMock()
        saved = dict(registered_composites)
        registered_composites.clear()
        registered_composites['test'] = mock_composite

        with patch.object(pg_composite, 'get_driver_connection', return_value=MagicMock()), \
             patch.object(pg_composite, 'register_psycopg2_composite'):
            before_create(None, mock_connection)

        mock_composite.create.assert_called_once_with(mock_connection, checkfirst=True)
        registered_composites.clear()
        registered_composites.update(saved)

    def test_before_create_with_empty_composites(self):
        saved = dict(registered_composites)
        registered_composites.clear()
        before_create(None, MagicMock())
        registered_composites.update(saved)


class TestAfterDrop:
    def test_after_drop_calls_drop_on_each_composite(self):
        mock_composite = MagicMock()
        mock_connection = MagicMock()
        saved = dict(registered_composites)
        registered_composites.clear()
        registered_composites['test'] = mock_composite

        after_drop(None, mock_connection)

        mock_composite.drop.assert_called_once_with(mock_connection, checkfirst=True)
        registered_composites.clear()
        registered_composites.update(saved)

    def test_after_drop_with_empty_composites(self):
        saved = dict(registered_composites)
        registered_composites.clear()
        after_drop(None, MagicMock())
        registered_composites.update(saved)


class TestRegisterComposites:
    def test_register_composites_calls_register_psycopg2_composite(self):
        mock_composite = MagicMock()
        mock_connection = MagicMock()
        mock_driver_conn = MagicMock()
        saved = dict(registered_composites)
        registered_composites.clear()
        registered_composites['test'] = mock_composite

        with patch.object(pg_composite, 'get_driver_connection', return_value=mock_driver_conn), \
             patch.object(pg_composite, 'register_psycopg2_composite') as mock_reg:
            register_composites(mock_connection)
            mock_reg.assert_called_once_with(mock_driver_conn, mock_composite)

        registered_composites.clear()
        registered_composites.update(saved)

    def test_register_composites_with_empty_composites(self):
        saved = dict(registered_composites)
        registered_composites.clear()
        with patch.object(pg_composite, 'get_driver_connection', return_value=MagicMock()), \
             patch.object(pg_composite, 'register_psycopg2_composite') as mock_reg:
            register_composites(MagicMock())
            mock_reg.assert_not_called()
        registered_composites.update(saved)


class TestVisitCreateCompositeType:
    def test_visit_create_composite_type_sql(self):
        mock_type = MagicMock()
        mock_type.name = 'money_type'
        col1 = MagicMock()
        col1.name = 'currency'
        col1.type = String()
        col2 = MagicMock()
        col2.name = 'amount'
        col2.type = Integer()
        mock_type.columns = [col1, col2]

        mock_create = MagicMock()
        mock_create.element = mock_type

        mock_preparer = MagicMock()
        mock_preparer.format_type.return_value = 'money_type'

        mock_type_compiler = MagicMock()
        mock_type_compiler.process.side_effect = (
            lambda t: 'VARCHAR' if isinstance(t, String) else 'INTEGER'
        )

        mock_compiler = MagicMock()
        mock_compiler.preparer = mock_preparer
        mock_compiler.dialect.type_compiler = mock_type_compiler

        result = _visit_create_composite_type(mock_create, mock_compiler)

        assert result.startswith('CREATE TYPE money_type AS (')
        assert 'currency' in result
        assert 'amount' in result

    def test_visit_create_composite_type_format(self):
        mock_type = MagicMock()
        col = MagicMock()
        col.name = 'id'
        col.type = Integer()
        mock_type.columns = [col]

        mock_create = MagicMock()
        mock_create.element = mock_type

        mock_preparer = MagicMock()
        mock_preparer.format_type.return_value = 'my_type'

        mock_type_compiler = MagicMock()
        mock_type_compiler.process.return_value = 'INTEGER'

        mock_compiler = MagicMock()
        mock_compiler.preparer = mock_preparer
        mock_compiler.dialect.type_compiler = mock_type_compiler

        result = _visit_create_composite_type(mock_create, mock_compiler)

        assert result == 'CREATE TYPE my_type AS (id INTEGER)'


class TestVisitDropCompositeType:
    def test_visit_drop_composite_type_sql(self):
        mock_type = MagicMock()
        mock_drop = MagicMock()
        mock_drop.element = mock_type

        mock_preparer = MagicMock()
        mock_preparer.format_type.return_value = 'money_type'

        mock_compiler = MagicMock()
        mock_compiler.preparer = mock_preparer

        result = _visit_drop_composite_type(mock_drop, mock_compiler)

        assert result == 'DROP TYPE money_type'

    def test_visit_drop_composite_type_uses_preparer(self):
        mock_type = MagicMock()
        mock_drop = MagicMock()
        mock_drop.element = mock_type

        mock_preparer = MagicMock()
        mock_preparer.format_type.return_value = '"quoted_type"'

        mock_compiler = MagicMock()
        mock_compiler.preparer = mock_preparer

        result = _visit_drop_composite_type(mock_drop, mock_compiler)

        assert result == 'DROP TYPE "quoted_type"'
        mock_preparer.format_type.assert_called_once_with(mock_type)
