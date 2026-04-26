import sys
import types
import unittest.mock

import pytest

from sqlalchemy_utils.exceptions import ImproperlyConfigured
from sqlalchemy_utils.types.timezone import TimezoneType


class TestTimezoneTypeInit:
    def test_dateutil_backend_default(self):
        pytest.importorskip('dateutil')
        tz_type = TimezoneType()
        assert tz_type.backend == 'dateutil'

    def test_dateutil_backend_explicit(self):
        pytest.importorskip('dateutil')
        tz_type = TimezoneType(backend='dateutil')
        assert tz_type.backend == 'dateutil'
        assert tz_type.python_type is not None

    def test_pytz_backend(self):
        pytest.importorskip('pytz')
        tz_type = TimezoneType(backend='pytz')
        assert tz_type.backend == 'pytz'
        assert tz_type.python_type is not None

    def test_zoneinfo_backend(self):
        import zoneinfo
        tz_type = TimezoneType(backend='zoneinfo')
        assert tz_type.backend == 'zoneinfo'
        assert tz_type.python_type is zoneinfo.ZoneInfo

    def test_invalid_backend_raises(self):
        with pytest.raises(ImproperlyConfigured):
            TimezoneType(backend='invalid')

    def test_dateutil_sets_python_type(self):
        pytest.importorskip('dateutil')
        from dateutil.tz import tzfile
        tz_type = TimezoneType(backend='dateutil')
        assert tz_type.python_type is tzfile

    def test_pytz_sets_python_type(self):
        pytest.importorskip('pytz')
        from pytz.tzinfo import BaseTzInfo
        tz_type = TimezoneType(backend='pytz')
        assert tz_type.python_type is BaseTzInfo

    def test_zoneinfo_sets_to_and_from(self):
        import zoneinfo
        tz_type = TimezoneType(backend='zoneinfo')
        assert tz_type._to is zoneinfo.ZoneInfo
        assert tz_type._from is str


class TestTimezoneTypeCoerce:
    def test_coerce_none_returns_none(self):
        tz_type = TimezoneType(backend='zoneinfo')
        assert tz_type._coerce(None) is None

    def test_coerce_string_returns_timezone(self):
        import zoneinfo
        tz_type = TimezoneType(backend='zoneinfo')
        result = tz_type._coerce('UTC')
        assert isinstance(result, zoneinfo.ZoneInfo)

    def test_coerce_already_correct_type_returns_same(self):
        import zoneinfo
        tz_type = TimezoneType(backend='zoneinfo')
        tz = zoneinfo.ZoneInfo('UTC')
        result = tz_type._coerce(tz)
        assert result is tz

    def test_coerce_pytz_string(self):
        pytest.importorskip('pytz')
        import pytz
        tz_type = TimezoneType(backend='pytz')
        result = tz_type._coerce('UTC')
        assert result is not None

    def test_coerce_dateutil_string(self):
        pytest.importorskip('dateutil')
        tz_type = TimezoneType(backend='dateutil')
        result = tz_type._coerce('US/Eastern')
        assert result is not None

    def test_coerce_invalid_dateutil_raises(self):
        pytest.importorskip('dateutil')
        tz_type = TimezoneType(backend='dateutil')
        with pytest.raises(ValueError, match="unknown time zone"):
            tz_type._coerce('Invalid/Zone')


class TestTimezoneTypeProcessBindParam:
    def test_process_bind_param_none(self):
        tz_type = TimezoneType(backend='zoneinfo')
        assert tz_type.process_bind_param(None, None) is None

    def test_process_bind_param_string(self):
        import zoneinfo
        tz_type = TimezoneType(backend='zoneinfo')
        tz = zoneinfo.ZoneInfo('UTC')
        result = tz_type.process_bind_param(tz, None)
        assert result == 'UTC'

    def test_process_bind_param_pytz(self):
        pytest.importorskip('pytz')
        import pytz
        tz_type = TimezoneType(backend='pytz')
        tz = pytz.timezone('UTC')
        result = tz_type.process_bind_param(tz, None)
        assert isinstance(result, str)


class TestTimezoneTypeProcessResultValue:
    def test_process_result_value_none(self):
        tz_type = TimezoneType(backend='zoneinfo')
        assert tz_type.process_result_value(None, None) is None

    def test_process_result_value_string(self):
        import zoneinfo
        tz_type = TimezoneType(backend='zoneinfo')
        result = tz_type.process_result_value('UTC', None)
        assert isinstance(result, zoneinfo.ZoneInfo)

    def test_process_result_value_pytz(self):
        pytest.importorskip('pytz')
        from pytz.tzinfo import BaseTzInfo
        tz_type = TimezoneType(backend='pytz')
        result = tz_type.process_result_value('UTC', None)
        assert isinstance(result, BaseTzInfo)

    def test_process_result_value_dateutil(self):
        pytest.importorskip('dateutil')
        from dateutil.tz import tzfile
        tz_type = TimezoneType(backend='dateutil')
        result = tz_type.process_result_value('US/Eastern', None)
        assert isinstance(result, tzfile)


class TestTimezoneTypeInitImportErrors:
    """Tests targeting the ImportError branches and mocked-success branches."""

    def _make_dateutil_modules(self):
        mock_tzfile = type('tzfile', (), {'_filename': 'UTC'})
        mock_zonefile_instance = unittest.mock.MagicMock()

        mock_tz_mod = types.ModuleType('dateutil.tz')
        mock_tz_mod.tzfile = mock_tzfile

        mock_zoneinfo_mod = types.ModuleType('dateutil.zoneinfo')
        mock_zoneinfo_mod.get_zonefile_instance = lambda: mock_zonefile_instance

        mock_dateutil_mod = types.ModuleType('dateutil')

        return mock_dateutil_mod, mock_tz_mod, mock_zoneinfo_mod, mock_tzfile

    def _make_pytz_modules(self):
        mock_BaseTzInfo = type('BaseTzInfo', (), {})
        mock_timezone_fn = unittest.mock.MagicMock()

        mock_pytz_mod = types.ModuleType('pytz')
        mock_pytz_mod.timezone = mock_timezone_fn

        mock_pytz_tzinfo_mod = types.ModuleType('pytz.tzinfo')
        mock_pytz_tzinfo_mod.BaseTzInfo = mock_BaseTzInfo

        return mock_pytz_mod, mock_pytz_tzinfo_mod, mock_BaseTzInfo, mock_timezone_fn

    def test_dateutil_backend_success_sets_python_type(self, monkeypatch):
        mock_dateutil_mod, mock_tz_mod, mock_zoneinfo_mod, mock_tzfile = self._make_dateutil_modules()
        monkeypatch.setitem(sys.modules, 'dateutil', mock_dateutil_mod)
        monkeypatch.setitem(sys.modules, 'dateutil.tz', mock_tz_mod)
        monkeypatch.setitem(sys.modules, 'dateutil.zoneinfo', mock_zoneinfo_mod)

        tz_type = TimezoneType(backend='dateutil')

        assert tz_type.python_type is mock_tzfile

    def test_dateutil_backend_success_sets_to(self, monkeypatch):
        mock_dateutil_mod, mock_tz_mod, mock_zoneinfo_mod, mock_tzfile = self._make_dateutil_modules()
        monkeypatch.setitem(sys.modules, 'dateutil', mock_dateutil_mod)
        monkeypatch.setitem(sys.modules, 'dateutil.tz', mock_tz_mod)
        monkeypatch.setitem(sys.modules, 'dateutil.zoneinfo', mock_zoneinfo_mod)

        tz_type = TimezoneType(backend='dateutil')

        assert callable(tz_type._to)

    def test_dateutil_backend_success_sets_from(self, monkeypatch):
        mock_dateutil_mod, mock_tz_mod, mock_zoneinfo_mod, mock_tzfile = self._make_dateutil_modules()
        monkeypatch.setitem(sys.modules, 'dateutil', mock_dateutil_mod)
        monkeypatch.setitem(sys.modules, 'dateutil.tz', mock_tz_mod)
        monkeypatch.setitem(sys.modules, 'dateutil.zoneinfo', mock_zoneinfo_mod)

        tz_type = TimezoneType(backend='dateutil')

        obj = mock_tzfile()
        obj._filename = '/usr/share/zoneinfo/UTC'
        assert tz_type._from(obj) == '/usr/share/zoneinfo/UTC'

    def test_dateutil_import_error_raises_improperly_configured(self, monkeypatch):
        monkeypatch.setitem(sys.modules, 'dateutil', None)
        monkeypatch.setitem(sys.modules, 'dateutil.tz', None)
        monkeypatch.setitem(sys.modules, 'dateutil.zoneinfo', None)

        with pytest.raises(ImproperlyConfigured, match='python-dateutil'):
            TimezoneType(backend='dateutil')

    def test_pytz_backend_success_sets_python_type(self, monkeypatch):
        mock_pytz_mod, mock_pytz_tzinfo_mod, mock_BaseTzInfo, mock_timezone_fn = self._make_pytz_modules()
        monkeypatch.setitem(sys.modules, 'pytz', mock_pytz_mod)
        monkeypatch.setitem(sys.modules, 'pytz.tzinfo', mock_pytz_tzinfo_mod)

        tz_type = TimezoneType(backend='pytz')

        assert tz_type.python_type is mock_BaseTzInfo

    def test_pytz_backend_success_sets_to(self, monkeypatch):
        mock_pytz_mod, mock_pytz_tzinfo_mod, mock_BaseTzInfo, mock_timezone_fn = self._make_pytz_modules()
        monkeypatch.setitem(sys.modules, 'pytz', mock_pytz_mod)
        monkeypatch.setitem(sys.modules, 'pytz.tzinfo', mock_pytz_tzinfo_mod)

        tz_type = TimezoneType(backend='pytz')

        assert tz_type._to is mock_timezone_fn

    def test_pytz_backend_success_sets_from(self, monkeypatch):
        mock_pytz_mod, mock_pytz_tzinfo_mod, mock_BaseTzInfo, mock_timezone_fn = self._make_pytz_modules()
        monkeypatch.setitem(sys.modules, 'pytz', mock_pytz_mod)
        monkeypatch.setitem(sys.modules, 'pytz.tzinfo', mock_pytz_tzinfo_mod)

        tz_type = TimezoneType(backend='pytz')

        assert tz_type._from is str

    def test_pytz_import_error_raises_improperly_configured(self, monkeypatch):
        monkeypatch.setitem(sys.modules, 'pytz', None)
        monkeypatch.setitem(sys.modules, 'pytz.tzinfo', None)

        with pytest.raises(ImproperlyConfigured, match='pytz'):
            TimezoneType(backend='pytz')
