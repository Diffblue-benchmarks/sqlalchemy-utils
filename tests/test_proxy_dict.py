import pytest
from unittest.mock import MagicMock, patch

from sqlalchemy_utils.proxy_dict import ProxyDict, proxy_dict, expire_proxy_dicts


@pytest.fixture
def mapping_attr():
    attr = MagicMock()
    attr.class_ = MagicMock()
    attr.key = 'name'
    return attr


@pytest.fixture
def parent():
    return MagicMock()


@pytest.fixture
def pd(parent, mapping_attr):
    return ProxyDict(parent, 'items', mapping_attr)


def test_init_sets_parent(parent, mapping_attr):
    p = ProxyDict(parent, 'items', mapping_attr)
    assert p.parent is parent


def test_init_sets_collection_name(parent, mapping_attr):
    p = ProxyDict(parent, 'items', mapping_attr)
    assert p.collection_name == 'items'


def test_init_sets_child_class(parent, mapping_attr):
    p = ProxyDict(parent, 'items', mapping_attr)
    assert p.child_class is mapping_attr.class_


def test_init_sets_key_name(parent, mapping_attr):
    p = ProxyDict(parent, 'items', mapping_attr)
    assert p.key_name == 'name'


def test_init_empty_cache(parent, mapping_attr):
    p = ProxyDict(parent, 'items', mapping_attr)
    assert p.cache == {}


def test_collection_returns_parent_attribute(pd, parent):
    result = pd.collection
    assert result == getattr(parent, 'items')


def test_keys_returns_first_elements(pd):
    pd.collection.values.return_value = [('key1',), ('key2',), ('key3',)]
    keys = pd.keys()
    assert keys == ['key1', 'key2', 'key3']


def test_keys_empty_collection(pd):
    pd.collection.values.return_value = []
    assert pd.keys() == []


def test_contains_key_in_cache_not_none(pd):
    pd.cache['key1'] = MagicMock()
    assert 'key1' in pd


def test_contains_key_in_cache_none(pd):
    pd.cache['key1'] = None
    assert 'key1' not in pd


def test_contains_key_not_in_cache_fetch_returns_value(pd):
    with patch.object(pd, 'fetch', return_value=MagicMock()):
        assert 'key1' in pd


def test_contains_key_not_in_cache_fetch_returns_none(pd):
    with patch.object(pd, 'fetch', return_value=None):
        assert 'key1' not in pd


def test_has_key_true_when_exists(pd):
    pd.cache['key1'] = MagicMock()
    assert pd.has_key('key1')


def test_has_key_false_when_missing(pd):
    with patch.object(pd, 'fetch', return_value=None):
        assert not pd.has_key('missing')


def test_fetch_with_session_and_identity(pd):
    obj = MagicMock()
    pd.collection.filter_by.return_value.first.return_value = obj

    with patch('sqlalchemy_utils.proxy_dict.sa.orm.object_session', return_value=MagicMock()):
        with patch('sqlalchemy_utils.proxy_dict.sa.orm.util.has_identity', return_value=True):
            result = pd.fetch('key1')

    assert result is obj
    assert pd.cache['key1'] is obj


def test_fetch_no_session_returns_none(pd):
    with patch('sqlalchemy_utils.proxy_dict.sa.orm.object_session', return_value=None):
        result = pd.fetch('key1')

    assert result is None


def test_fetch_no_identity_returns_none(pd):
    with patch('sqlalchemy_utils.proxy_dict.sa.orm.object_session', return_value=MagicMock()):
        with patch('sqlalchemy_utils.proxy_dict.sa.orm.util.has_identity', return_value=False):
            result = pd.fetch('key1')

    assert result is None


def test_create_new_instance_returns_child_instance(pd):
    instance = MagicMock()
    pd.child_class.return_value = instance

    result = pd.create_new_instance('key1')

    assert result is instance


def test_create_new_instance_appends_to_collection(pd):
    instance = MagicMock()
    pd.child_class.return_value = instance

    pd.create_new_instance('key1')

    pd.collection.append.assert_called_once_with(instance)


def test_create_new_instance_updates_cache(pd):
    instance = MagicMock()
    pd.child_class.return_value = instance

    pd.create_new_instance('key1')

    assert pd.cache['key1'] is instance


def test_getitem_returns_cached_value(pd):
    cached = MagicMock()
    pd.cache['key1'] = cached

    result = pd['key1']

    assert result is cached


def test_getitem_cached_none_creates_new(pd):
    new_instance = MagicMock()
    pd.cache['key1'] = None
    with patch.object(pd, 'create_new_instance', return_value=new_instance):
        result = pd['key1']

    assert result is new_instance


def test_getitem_not_in_cache_fetch_returns_value(pd):
    fetched = MagicMock()
    with patch.object(pd, 'fetch', return_value=fetched):
        result = pd['key1']

    assert result is fetched


def test_getitem_not_in_cache_fetch_none_creates_new(pd):
    new_instance = MagicMock()
    with patch.object(pd, 'fetch', return_value=None):
        with patch.object(pd, 'create_new_instance', return_value=new_instance):
            result = pd['key1']

    assert result is new_instance


def test_setitem_removes_existing_and_appends(pd):
    existing = MagicMock()
    new_value = MagicMock()
    pd.cache['key1'] = existing

    pd['key1'] = new_value

    pd.collection.remove.assert_called_once_with(existing)
    pd.collection.append.assert_called_once_with(new_value)


def test_setitem_updates_cache(pd):
    existing = MagicMock()
    new_value = MagicMock()
    pd.cache['key1'] = existing

    pd['key1'] = new_value

    assert pd.cache['key1'] is new_value


def test_setitem_appends_when_key_not_previously_present(pd):
    new_value = MagicMock()
    with patch.object(pd, 'fetch', return_value=None):
        pd['key1'] = new_value

    pd.collection.append.assert_called_with(new_value)
    assert pd.cache['key1'] is new_value


class SimpleObj:
    pass


def test_proxy_dict_creates_proxy_dict_instance(mapping_attr):
    obj = SimpleObj()
    result = proxy_dict(obj, 'items', mapping_attr)
    assert isinstance(result, ProxyDict)


def test_proxy_dict_returns_same_instance_on_second_call(mapping_attr):
    obj = SimpleObj()
    result1 = proxy_dict(obj, 'items', mapping_attr)
    result2 = proxy_dict(obj, 'items', mapping_attr)
    assert result1 is result2


def test_proxy_dict_different_collection_names_different_instances(mapping_attr):
    obj = SimpleObj()
    result1 = proxy_dict(obj, 'items', mapping_attr)
    result2 = proxy_dict(obj, 'tags', mapping_attr)
    assert result1 is not result2


def test_proxy_dict_initializes_proxy_dicts_attribute(mapping_attr):
    obj = SimpleObj()
    proxy_dict(obj, 'items', mapping_attr)
    assert hasattr(obj, '_proxy_dicts')


def test_expire_proxy_dicts_clears_proxy_dicts():
    target = SimpleObj()
    target._proxy_dicts = {'a': MagicMock()}

    expire_proxy_dicts(target, MagicMock())

    assert target._proxy_dicts == {}


def test_expire_proxy_dicts_no_attribute_does_not_raise():
    target = SimpleObj()  # no _proxy_dicts attribute

    expire_proxy_dicts(target, MagicMock())  # should not raise
