"""Tests for create_database targeting uncovered lines 548, 550, 552, 554,
561, 566, 567, 569-573, 576-580, 589-591."""
import pytest
from unittest.mock import patch, MagicMock, call
import sqlalchemy_utils.functions.database as db_module
from sqlalchemy_utils.functions.database import create_database


def _make_mock_engine():
    mock_conn = MagicMock()
    mock_engine = MagicMock()
    mock_engine.begin.return_value.__enter__.return_value = mock_conn
    mock_engine.begin.return_value.__exit__.return_value = False
    return mock_engine, mock_conn


class TestCreateDatabasePostgresql:
    def test_postgresql_url_set_to_postgres(self):
        """Line 548: postgresql dialect sets url database to 'postgres'."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('postgresql+psycopg2://user:pass@localhost/mydb')

        assert captured['url'].database == 'postgres'

    def test_postgresql_psycopg2_uses_autocommit(self):
        """Line 561: postgresql+psycopg2 uses isolation_level='AUTOCOMMIT'."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('postgresql+psycopg2://user:pass@localhost/mydb')

        assert captured['kwargs'].get('isolation_level') == 'AUTOCOMMIT'

    def test_postgresql_pg8000_uses_autocommit(self):
        """Line 561: postgresql+pg8000 uses isolation_level='AUTOCOMMIT'."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('postgresql+pg8000://user:pass@localhost/mydb')

        assert captured['kwargs'].get('isolation_level') == 'AUTOCOMMIT'

    def test_postgresql_psycopg_uses_autocommit(self):
        """Line 561: postgresql+psycopg uses isolation_level='AUTOCOMMIT'."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('postgresql+psycopg://user:pass@localhost/mydb')

        assert captured['kwargs'].get('isolation_level') == 'AUTOCOMMIT'

    def test_postgresql_template_defaults_to_template1(self):
        """Lines 566-567: when no template provided, defaults to 'template1'."""
        mock_engine, mock_conn = _make_mock_engine()
        mock_quote = MagicMock(side_effect=['mydb', 'template1'])

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', mock_quote):
            create_database('postgresql+psycopg2://user:pass@localhost/mydb')

        # Second call to quote is for the template
        calls = mock_quote.call_args_list
        assert len(calls) >= 2
        assert calls[1][0][1] == 'template1'

    def test_postgresql_custom_template_used_directly(self):
        """Line 566: when template provided, 'if not template' is False so custom value is kept."""
        mock_engine, mock_conn = _make_mock_engine()
        mock_quote = MagicMock(side_effect=['mydb', 'mytemplate'])

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', mock_quote):
            create_database('postgresql+psycopg2://user:pass@localhost/mydb', template='mytemplate')

        calls = mock_quote.call_args_list
        assert len(calls) >= 2
        assert calls[1][0][1] == 'mytemplate'

    def test_postgresql_executes_create_database(self):
        """Lines 569-573: postgresql executes CREATE DATABASE statement."""
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('postgresql+psycopg2://user:pass@localhost/mydb')

        mock_conn.execute.assert_called_once()
        sql_text = str(mock_conn.execute.call_args[0][0])
        assert 'CREATE DATABASE' in sql_text

    def test_postgresql_executes_with_encoding(self):
        """Lines 570-571: postgresql includes encoding in CREATE DATABASE."""
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('postgresql+psycopg2://user:pass@localhost/mydb', encoding='latin1')

        sql_text = str(mock_conn.execute.call_args[0][0])
        assert 'latin1' in sql_text

    def test_postgresql_disposes_engine(self):
        """Line 593: engine.dispose() is called after create."""
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('postgresql+psycopg2://user:pass@localhost/mydb')

        mock_engine.dispose.assert_called_once()


class TestCreateDatabaseMssql:
    def test_mssql_url_set_to_master(self):
        """Line 550: mssql dialect sets url database to 'master'."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('mssql+pymssql://user:pass@localhost/mydb')

        assert captured['url'].database == 'master'

    def test_mssql_pymssql_uses_autocommit(self):
        """Line 561: mssql+pymssql uses isolation_level='AUTOCOMMIT'."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('mssql+pymssql://user:pass@localhost/mydb')

        assert captured['kwargs'].get('isolation_level') == 'AUTOCOMMIT'

    def test_mssql_pyodbc_uses_autocommit(self):
        """Line 561: mssql+pyodbc uses isolation_level='AUTOCOMMIT'."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('mssql+pyodbc://user:pass@localhost/mydb')

        assert captured['kwargs'].get('isolation_level') == 'AUTOCOMMIT'

    def test_mssql_executes_create_database_else_branch(self):
        """Lines 589-591: mssql uses the else branch to execute CREATE DATABASE."""
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('mssql+pymssql://user:pass@localhost/mydb')

        mock_conn.execute.assert_called_once()
        sql_text = str(mock_conn.execute.call_args[0][0])
        assert 'CREATE DATABASE' in sql_text

    def test_mssql_disposes_engine(self):
        """Line 593: engine.dispose() is called after mssql create."""
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('mssql+pymssql://user:pass@localhost/mydb')

        mock_engine.dispose.assert_called_once()


class TestCreateDatabaseMysql:
    def test_mysql_url_set_to_none(self):
        """Line 554: mysql (non-pg/mssql/cockroachdb/sqlite) sets url database to None."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('mysql+pymysql://user:pass@localhost/mydb')

        assert captured['url'].database is None

    def test_mysql_does_not_use_autocommit(self):
        """Line 563: mysql does not use isolation_level='AUTOCOMMIT'."""
        mock_engine, mock_conn = _make_mock_engine()
        captured = {}

        def fake_create_engine(url, **kwargs):
            captured['url'] = url
            captured['kwargs'] = kwargs
            return mock_engine

        with patch.object(db_module.sa, 'create_engine', side_effect=fake_create_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('mysql+pymysql://user:pass@localhost/mydb')

        assert captured['kwargs'].get('isolation_level') is None

    def test_mysql_executes_create_database_with_charset(self):
        """Lines 576-580: mysql executes CREATE DATABASE CHARACTER SET statement."""
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('mysql+pymysql://user:pass@localhost/mydb')

        mock_conn.execute.assert_called_once()
        sql_text = str(mock_conn.execute.call_args[0][0])
        assert 'CREATE DATABASE' in sql_text
        assert 'CHARACTER SET' in sql_text

    def test_mysql_executes_with_custom_encoding(self):
        """Lines 577-578: mysql uses the given encoding in CHARACTER SET clause."""
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('mysql+pymysql://user:pass@localhost/mydb', encoding='utf8mb4')

        sql_text = str(mock_conn.execute.call_args[0][0])
        assert 'utf8mb4' in sql_text

    def test_mysql_disposes_engine(self):
        """Line 593: engine.dispose() is called after mysql create."""
        mock_engine, mock_conn = _make_mock_engine()

        with patch.object(db_module.sa, 'create_engine', return_value=mock_engine), \
             patch.object(db_module, 'quote', return_value='mydb'):
            create_database('mysql+pymysql://user:pass@localhost/mydb')

        mock_engine.dispose.assert_called_once()
