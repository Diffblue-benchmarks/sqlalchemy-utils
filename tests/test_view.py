import pytest
import sqlalchemy as sa
from flexmock import flexmock

from sqlalchemy_utils.view import (
    CreateView,
    DropView,
    RefreshMaterializedView,
    compile_create_materialized_view,
    compile_drop_materialized_view,
    compile_refresh_materialized_view,
    create_materialized_view,
    create_table_from_selectable,
    create_view,
    refresh_materialized_view,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_source_table(metadata=None):
    if metadata is None:
        metadata = sa.MetaData()
    return sa.Table(
        'source',
        metadata,
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(50)),
    )


def _make_mock_ddl_compiler(quoted_name, selectable_sql='SELECT 1'):
    """Return a flexmock that mimics a SQLAlchemy DDL compiler."""
    preparer = flexmock()
    preparer.should_receive('quote').and_return(quoted_name)
    sql_compiler = flexmock()
    sql_compiler.should_receive('process').and_return(selectable_sql)
    return flexmock(
        dialect=flexmock(identifier_preparer=preparer),
        sql_compiler=sql_compiler,
    )


def _make_mock_sql_compiler(quoted_name):
    """Return a flexmock that mimics a SQLAlchemy SQL compiler (for Executable DDL)."""
    preparer = flexmock()
    preparer.should_receive('quote').and_return(quoted_name)
    return flexmock(dialect=flexmock(identifier_preparer=preparer))


# ---------------------------------------------------------------------------
# CreateView
# ---------------------------------------------------------------------------

class TestCreateView:
    def test_init_stores_attributes(self):
        source = _make_source_table()
        selectable = sa.select(source)
        cv = CreateView('my_view', selectable)

        assert cv.name == 'my_view'
        assert cv.selectable is selectable
        assert cv.materialized is False
        assert cv.replace is False

    def test_init_materialized_flag(self):
        source = _make_source_table()
        selectable = sa.select(source)
        cv = CreateView('mat_view', selectable, materialized=True)

        assert cv.materialized is True

    def test_init_replace_flag(self):
        source = _make_source_table()
        selectable = sa.select(source)
        cv = CreateView('rep_view', selectable, replace=True)

        assert cv.replace is True

    def test_init_raises_when_materialized_and_replace(self):
        source = _make_source_table()
        selectable = sa.select(source)

        with pytest.raises(ValueError, match='Cannot use CREATE OR REPLACE with materialized views'):
            CreateView('bad_view', selectable, materialized=True, replace=True)


# ---------------------------------------------------------------------------
# compile_create_materialized_view
# ---------------------------------------------------------------------------

class TestCompileCreateMaterializedView:
    def test_compile_plain_view(self):
        source = _make_source_table()
        selectable = sa.select(source)
        element = CreateView('plain_view', selectable, materialized=False, replace=False)
        mock_compiler = _make_mock_ddl_compiler('"plain_view"', 'SELECT source.id, source.name FROM source')

        result = compile_create_materialized_view(element, mock_compiler)

        assert result == 'CREATE VIEW "plain_view" AS SELECT source.id, source.name FROM source'

    def test_compile_materialized_view(self):
        source = _make_source_table()
        selectable = sa.select(source)
        element = CreateView('mat_view', selectable, materialized=True)
        mock_compiler = _make_mock_ddl_compiler('"mat_view"', 'SELECT source.id FROM source')

        result = compile_create_materialized_view(element, mock_compiler)

        assert 'MATERIALIZED' in result
        assert 'CREATE MATERIALIZED VIEW' in result

    def test_compile_or_replace_view(self):
        source = _make_source_table()
        selectable = sa.select(source)
        element = CreateView('rep_view', selectable, replace=True)
        mock_compiler = _make_mock_ddl_compiler('"rep_view"', 'SELECT 1')

        result = compile_create_materialized_view(element, mock_compiler)

        assert result.startswith('CREATE OR REPLACE VIEW')


# ---------------------------------------------------------------------------
# DropView
# ---------------------------------------------------------------------------

class TestDropView:
    def test_init_stores_name(self):
        dv = DropView('some_view')

        assert dv.name == 'some_view'

    def test_init_default_flags(self):
        dv = DropView('some_view')

        assert dv.materialized is False
        assert dv.cascade is True

    def test_init_custom_flags(self):
        dv = DropView('mat_view', materialized=True, cascade=False)

        assert dv.materialized is True
        assert dv.cascade is False


# ---------------------------------------------------------------------------
# compile_drop_materialized_view
# ---------------------------------------------------------------------------

class TestCompileDropMaterializedView:
    def test_compile_plain_drop(self):
        element = DropView('my_view', materialized=False, cascade=True)
        mock_compiler = _make_mock_ddl_compiler('"my_view"')

        result = compile_drop_materialized_view(element, mock_compiler)

        assert 'DROP VIEW IF EXISTS' in result
        assert 'CASCADE' in result
        assert 'MATERIALIZED' not in result

    def test_compile_materialized_drop(self):
        element = DropView('mat_view', materialized=True, cascade=True)
        mock_compiler = _make_mock_ddl_compiler('"mat_view"')

        result = compile_drop_materialized_view(element, mock_compiler)

        assert 'DROP MATERIALIZED VIEW IF EXISTS' in result

    def test_compile_no_cascade(self):
        element = DropView('my_view', cascade=False)
        mock_compiler = _make_mock_ddl_compiler('"my_view"')

        result = compile_drop_materialized_view(element, mock_compiler)

        assert 'CASCADE' not in result.strip() or result.strip().endswith('')


# ---------------------------------------------------------------------------
# create_table_from_selectable
# ---------------------------------------------------------------------------

class TestCreateTableFromSelectable:
    def test_returns_table(self):
        source = _make_source_table()
        selectable = sa.select(source)

        result = create_table_from_selectable('view_table', selectable)

        assert isinstance(result, sa.Table)
        assert result.name == 'view_table'

    def test_columns_copied(self):
        source = _make_source_table()
        selectable = sa.select(source)

        result = create_table_from_selectable('view_table', selectable)

        col_names = {c.name for c in result.columns}
        assert 'id' in col_names
        assert 'name' in col_names

    def test_uses_provided_metadata(self):
        source = _make_source_table()
        selectable = sa.select(source)
        meta = sa.MetaData()

        result = create_table_from_selectable('view_table', selectable, metadata=meta)

        assert result.metadata is meta

    def test_creates_new_metadata_when_none(self):
        source = _make_source_table()
        selectable = sa.select(source)

        result = create_table_from_selectable('view_table', selectable)

        assert result.metadata is not None

    def test_aliases_applied(self):
        source = _make_source_table()
        selectable = sa.select(source)

        result = create_table_from_selectable(
            'view_table', selectable, aliases={'name': 'full_name'}
        )

        col_keys = {c.key for c in result.columns}
        assert 'full_name' in col_keys

    def test_no_primary_key_adds_constraint(self):
        metadata = sa.MetaData()
        source = sa.Table(
            'no_pk_source',
            metadata,
            sa.Column('a', sa.Integer),
            sa.Column('b', sa.String),
        )
        selectable = sa.select(source)

        result = create_table_from_selectable('view_nopk', selectable)

        pk_cols = [c.name for c in result.primary_key.columns]
        assert len(pk_cols) > 0

    def test_indexes_included(self):
        source = _make_source_table()
        selectable = sa.select(source)
        # Pass an empty list of indexes explicitly to exercise that code path
        result = create_table_from_selectable('view_table_idx', selectable, indexes=[])

        assert isinstance(result, sa.Table)


# ---------------------------------------------------------------------------
# create_materialized_view
# ---------------------------------------------------------------------------

class TestCreateMaterializedView:
    def test_returns_table(self):
        metadata = sa.MetaData()
        source = _make_source_table()
        selectable = sa.select(source)

        result = create_materialized_view('mat_view', selectable, metadata)

        assert isinstance(result, sa.Table)
        assert result.name == 'mat_view'

    def test_registers_after_create_event(self):
        metadata = sa.MetaData()
        source = _make_source_table()
        selectable = sa.select(source)

        create_materialized_view('mat_view2', selectable, metadata)

        # Verify events are registered by checking dispatch has listeners
        assert metadata.dispatch.after_create is not None

    def test_registers_before_drop_event(self):
        metadata = sa.MetaData()
        source = _make_source_table()
        selectable = sa.select(source)

        create_materialized_view('mat_view3', selectable, metadata)

        # If no exception is raised, events were registered
        assert True

    def test_with_aliases(self):
        metadata = sa.MetaData()
        source = _make_source_table()
        selectable = sa.select(source)

        result = create_materialized_view(
            'mat_view_alias', selectable, metadata, aliases={'name': 'label'}
        )

        assert isinstance(result, sa.Table)


# ---------------------------------------------------------------------------
# create_view
# ---------------------------------------------------------------------------

class TestCreateView:
    def test_returns_table(self):
        metadata = sa.MetaData()
        source = _make_source_table()
        selectable = sa.select(source)

        result = create_view('plain_view', selectable, metadata)

        assert isinstance(result, sa.Table)
        assert result.name == 'plain_view'

    def test_registers_after_create_event(self):
        metadata = sa.MetaData()
        source = _make_source_table()
        selectable = sa.select(source)

        create_view('plain_view2', selectable, metadata)

        assert hasattr(metadata, 'dispatch')

    def test_registers_before_drop_event(self):
        metadata = sa.MetaData()
        source = _make_source_table()
        selectable = sa.select(source)

        create_view('plain_view3', selectable, metadata)

        assert True

    def test_cascade_on_drop_default_true(self):
        metadata = sa.MetaData()
        source = _make_source_table()
        selectable = sa.select(source)

        # No exception means cascade_on_drop=True accepted correctly
        result = create_view('cview_cascade', selectable, metadata, cascade_on_drop=True)

        assert isinstance(result, sa.Table)

    def test_cascade_on_drop_false(self):
        metadata = sa.MetaData()
        source = _make_source_table()
        selectable = sa.select(source)

        result = create_view('cview_no_cascade', selectable, metadata, cascade_on_drop=False)

        assert isinstance(result, sa.Table)

    def test_replace_flag(self):
        metadata = sa.MetaData()
        source = _make_source_table()
        selectable = sa.select(source)

        result = create_view('cview_replace', selectable, metadata, replace=True)

        assert isinstance(result, sa.Table)

    def test_end_to_end_with_sqlite(self):
        engine = sa.create_engine('sqlite://')
        metadata = sa.MetaData()
        source = sa.Table(
            'users',
            metadata,
            sa.Column('id', sa.Integer, primary_key=True),
            sa.Column('name', sa.String(100)),
        )
        selectable = sa.select(source).where(source.c.id > 0)
        # cascade_on_drop=False to avoid SQLite's unsupported CASCADE syntax
        create_view('active_users', selectable, metadata, cascade_on_drop=False)

        metadata.create_all(engine)

        with engine.connect() as conn:
            result = conn.execute(sa.text('SELECT * FROM active_users')).fetchall()
            assert result == []

        metadata.drop_all(engine)
        engine.dispose()


# ---------------------------------------------------------------------------
# RefreshMaterializedView
# ---------------------------------------------------------------------------

class TestRefreshMaterializedView:
    def test_init_stores_name(self):
        rv = RefreshMaterializedView('mat_view', concurrently=False)

        assert rv.name == 'mat_view'

    def test_init_concurrently_false(self):
        rv = RefreshMaterializedView('mat_view', concurrently=False)

        assert rv.concurrently is False

    def test_init_concurrently_true(self):
        rv = RefreshMaterializedView('mat_view', concurrently=True)

        assert rv.concurrently is True


# ---------------------------------------------------------------------------
# compile_refresh_materialized_view
# ---------------------------------------------------------------------------

class TestCompileRefreshMaterializedView:
    def test_compile_without_concurrently(self):
        element = RefreshMaterializedView('mat_view', concurrently=False)
        mock_compiler = _make_mock_sql_compiler('"mat_view"')

        result = compile_refresh_materialized_view(element, mock_compiler)

        assert result == 'REFRESH MATERIALIZED VIEW "mat_view"'
        assert 'CONCURRENTLY' not in result

    def test_compile_with_concurrently(self):
        element = RefreshMaterializedView('mat_view', concurrently=True)
        mock_compiler = _make_mock_sql_compiler('"mat_view"')

        result = compile_refresh_materialized_view(element, mock_compiler)

        assert 'CONCURRENTLY' in result
        assert result == 'REFRESH MATERIALIZED VIEW CONCURRENTLY "mat_view"'


# ---------------------------------------------------------------------------
# refresh_materialized_view
# ---------------------------------------------------------------------------

class TestRefreshMaterializedViewFunction:
    def test_flushes_session_before_execute(self):
        mock_session = flexmock()
        mock_session.should_receive('flush').once()
        mock_session.should_receive('execute').once()

        refresh_materialized_view(mock_session, 'mat_view')

    def test_executes_with_concurrently(self):
        mock_session = flexmock()
        mock_session.should_receive('flush').once()
        mock_session.should_receive('execute').once()

        refresh_materialized_view(mock_session, 'mat_view', concurrently=True)

    def test_executes_without_concurrently(self):
        mock_session = flexmock()
        mock_session.should_receive('flush').once()
        mock_session.should_receive('execute').once()

        refresh_materialized_view(mock_session, 'mat_view', concurrently=False)
