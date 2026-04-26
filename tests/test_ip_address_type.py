import pytest
from ipaddress import IPv4Address, IPv6Address, ip_address

from sqlalchemy_utils.types.ip_address import IPAddressType


@pytest.fixture
def ip_type():
    return IPAddressType()


def test_init_default_max_length(ip_type):
    assert ip_type.impl.length == 50


def test_init_custom_max_length():
    ip_type = IPAddressType(max_length=100)
    assert ip_type.impl.length == 100


def test_process_bind_param_with_ipv4(ip_type):
    value = ip_address('192.168.1.1')
    result = ip_type.process_bind_param(value, dialect=None)
    assert result == '192.168.1.1'


def test_process_bind_param_with_none(ip_type):
    result = ip_type.process_bind_param(None, dialect=None)
    assert result is None


def test_process_result_value_with_ipv4_string(ip_type):
    result = ip_type.process_result_value('10.0.0.1', dialect=None)
    assert result == IPv4Address('10.0.0.1')


def test_process_result_value_with_none(ip_type):
    result = ip_type.process_result_value(None, dialect=None)
    assert result is None


def test_coerce_with_ipv4_string(ip_type):
    result = ip_type._coerce('10.0.0.1')
    assert result == IPv4Address('10.0.0.1')


def test_coerce_with_none(ip_type):
    result = ip_type._coerce(None)
    assert result is None


def test_python_type(ip_type):
    assert ip_type.python_type == str
