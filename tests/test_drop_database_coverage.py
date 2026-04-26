"""Tests for drop_database targeting uncovered lines 617, 619, 621, 623, 630, 638-640."""
import pytest
from unittest.mock import patch, MagicMock
import sqlalchemy_utils.functions.database as db_module
from sqlalchemy_utils.functions.database import drop_database


def _make_mock_engine():
    mock_conn = MagicMock()
    mock_engine = MagicMock()
    mock_engine.begin.return_value.__enter__.return_value = mock_conn
    mock_engine.begin.return_value.__exit__.return_value = False
    return mock_engine, mock_conn


class TestDropDatabasePostgresql:
    def test_postgresql_url_set_to_postgres(self):
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            drop_database('postgresql+psycopg2://user:pass@localhost/mydb')

        assert captured['url'].database == 'postgres'

    def test_postgresql_psycopg2_uses_autocommit(self):
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            drop_database('postgresql+psycopg2://user:pass@localhost/mydb')

        assert captured['kwargs'].get('isolation_level') == 'AUTOCOMMIT'

    def test_postgresql_pg8000_uses_autocommit(self):
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            drop_database('postgresql+pg8000://user:pass@localhost/mydb')

        assert captured['kwargs'].get('isolation_level') == 'AUTOCOMMIT'

    def test_postgresql_executes_drop_database(self):
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            drop_database('postgresql+psycopg2://user:pass@localhost/mydb')

        mock_conn.execute.assert_called_once()
        call_args = mock_conn.execute.call_args[0][0]
        assert 'DROP DATABASE' in str(call_args)


class TestDropDatabaseMssql:
    def test_mssql_url_set_to_master(self):
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            drop_database('mssql+pyodbc://user:pass@localhost/mydb')

        assert captured['url'].database == 'master'

    def test_mssql_pyodbc_uses_autocommit(self):
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            drop_database('mssql+pyodbc://user:pass@localhost/mydb')

        assert captured['kwargs'].get('isolation_level') == 'AUTOCOMMIT'

    def test_mssql_executes_drop_database(self):
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            drop_database('mssql+pyodbc://user:pass@localhost/mydb')

        mock_conn.execute.assert_called_once()
        call_args = mock_conn.execute.call_args[0][0]
        assert 'DROP DATABASE' in str(call_args)


class TestDropDatabaseOtherDialect:
    def test_mysql_url_set_to_none(self):
        """Line 623: non-sqlite/pg/mssql/cockroachdb sets database to None."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            drop_database('mysql+pymysql://user:pass@localhost/mydb')

        assert captured['url'].database is None

    def test_mysql_executes_drop_database(self):
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            drop_database('mysql+pymysql://user:pass@localhost/mydb')

        mock_conn.execute.assert_called_once()
        call_args = mock_conn.execute.call_args[0][0]
        assert 'DROP DATABASE' in str(call_args)

    @pytest.mark.skip(reason="cockroachdb dialect not registered in standard SQLAlchemy")
    def test_cockroachdb_url_set_to_defaultdb(self):
        """Line 621: cockroachdb url database set to 'defaultdb'."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            drop_database('cockroachdb+psycopg2://user:pass@localhost/mydb')

        assert captured['url'].database == 'defaultdb'
