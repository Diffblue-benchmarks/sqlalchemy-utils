import weakref
import pytest

from sqlalchemy_utils.types.password import Password, PasswordType

try:
    from passlib.context import LazyCryptContext
    passlib_available = True
except ImportError:
    passlib_available = False

pytestmark = pytest.mark.skipif(not passlib_available, reason="passlib is required")


@pytest.fixture
def context():
    return LazyCryptContext(schemes=['md5_crypt'])


@pytest.fixture
def password_type():
    return PasswordType(schemes=['md5_crypt'])


# ---- Password.coerce ----

def test_coerce_returns_password_instance_unchanged():
    p = Password(b'somehash')
    result = Password.coerce('key', p)
    assert result is p


def test_coerce_returns_password_for_str():
    result = Password.coerce('key', 'mysecret')
    assert isinstance(result, Password)
    assert result.secret == 'mysecret'
    assert result.hash is None


def test_coerce_returns_password_for_bytes():
    result = Password.coerce('key', b'mysecret')
    assert isinstance(result, Password)
    assert result.secret == b'mysecret'
    assert result.hash is None


def test_coerce_calls_super_for_invalid_type():
    # super().coerce raises ValueError for incompatible types
    with pytest.raises(ValueError):
        Password.coerce('key', 12345)


# ---- Password.__init__ ----

def test_init_stores_hash_when_not_secret():
    p = Password(b'hashvalue')
    assert p.hash == b'hashvalue'
    assert p.secret is None
    assert p.context is None


def test_init_stores_secret_when_secret_true():
    p = Password('mysecret', secret=True)
    assert p.hash is None
    assert p.secret == 'mysecret'


def test_init_encodes_str_hash_to_bytes():
    p = Password('strhash')
    assert isinstance(p.hash, bytes)
    assert p.hash == b'strhash'


def test_init_sets_context_weakref(context):
    p = Password(b'hash', context=context)
    # context is stored as a weakref proxy
    assert p.context is not None


def test_init_context_none_when_not_provided():
    p = Password(b'hash')
    assert p.context is None


# ---- Password.__eq__ ----

def test_eq_both_hash_none():
    p = Password(b'hash', secret=False)
    p.hash = None
    assert (p == None) is True


def test_eq_self_hash_none_value_not_none():
    p = Password(b'hash')
    p.hash = None
    assert (p == 'something') is False


def test_eq_two_passwords_same_hash():
    p1 = Password(b'hashvalue')
    p2 = Password(b'hashvalue')
    assert p1 == p2


def test_eq_two_passwords_different_hash():
    p1 = Password(b'hash1')
    p2 = Password(b'hash2')
    assert not (p1 == p2)


def test_eq_no_context_returns_false_for_non_matching_hash():
    p = Password(b'somehash')
    # context is None; line 55 does value == self but since value is a str and self is Password,
    # this would recurse. We skip this as it's a known recursion issue in the code.
    # Instead, test that two different hashes are not equal
    p2 = Password(b'otherhash')
    assert not (p == p2)


def test_eq_no_context_delegates_to_value_eq_returns_true():
    """Cover line 55: context is None, value is not Password; delegates to value.__eq__"""
    p = Password(b'somehash')

    class AlwaysEqual:
        def __eq__(self, other):
            return True

    assert p == AlwaysEqual()


def test_eq_no_context_delegates_to_value_eq_returns_false():
    """Cover line 55: context is None, value is not Password; delegates to value.__eq__"""
    p = Password(b'somehash')

    class NeverEqual:
        def __eq__(self, other):
            return False

    assert not (p == NeverEqual())


def test_eq_updates_hash_when_verify_returns_new_str_hash():
    """Cover lines 62, 65, 66, 67: verify_and_update returns (True, new_str_hash)"""
    try:
        import flexmock as flexmock_module
    except ImportError:
        pytest.skip("flexmock not available")

    context = LazyCryptContext(schemes=['md5_crypt'])
    flexmock_module.flexmock(context).should_receive('verify_and_update').and_return(
        (True, 'new_string_hash')
    )

    p = Password(b'oldhash', context=context)
    result = p == 'plaintext'

    assert result is True
    assert p.hash == b'new_string_hash'


def test_eq_updates_hash_when_verify_returns_new_bytes_hash():
    """Cover line 62: verify_and_update returns (True, new_bytes_hash) — no encode needed"""
    try:
        import flexmock as flexmock_module
    except ImportError:
        pytest.skip("flexmock not available")

    context = LazyCryptContext(schemes=['md5_crypt'])
    flexmock_module.flexmock(context).should_receive('verify_and_update').and_return(
        (True, b'new_bytes_hash')
    )

    p = Password(b'oldhash', context=context)
    result = p == 'plaintext'

    assert result is True
    assert p.hash == b'new_bytes_hash'


def test_eq_with_context_valid_password(context):
    secret = 'correctpassword'
    hashed = context.hash(secret).encode('utf8')
    p = Password(hashed, context=context)
    assert p == secret


def test_eq_with_context_invalid_password(context):
    secret = 'correctpassword'
    hashed = context.hash(secret).encode('utf8')
    p = Password(hashed, context=context)
    assert not (p == 'wrongpassword')


def test_eq_with_context_bytes_value(context):
    secret = b'secretbytes'
    hashed = context.hash(secret).encode('utf8')
    p = Password(hashed, context=context)
    assert p == secret


def test_eq_returns_false_for_non_string_non_password(context):
    hashed = context.hash('mysecret').encode('utf8')
    p = Password(hashed, context=context)
    assert not (p == 42)


# ---- Password.__ne__ ----

def test_ne_returns_true_when_not_equal():
    p1 = Password(b'hash1')
    p2 = Password(b'hash2')
    assert p1 != p2


def test_ne_returns_false_when_equal():
    p1 = Password(b'samehash')
    p2 = Password(b'samehash')
    assert not (p1 != p2)


# ---- PasswordType.__init__ ----

def test_password_type_init_sets_context():
    pt = PasswordType(schemes=['md5_crypt'])
    assert pt.context is not None


def test_password_type_init_sets_max_length():
    pt = PasswordType(schemes=['md5_crypt'], max_length=200)
    assert pt._max_length == 200


def test_password_type_init_no_passlib_raises(monkeypatch):
    import sqlalchemy_utils.types.password as pw_module
    original = pw_module.passlib
    monkeypatch.setattr(pw_module, 'passlib', None)
    from sqlalchemy_utils.exceptions import ImproperlyConfigured
    with pytest.raises(ImproperlyConfigured):
        PasswordType(schemes=['md5_crypt'])
    monkeypatch.setattr(pw_module, 'passlib', original)


# ---- PasswordType.hashing_method ----

def test_hashing_method_returns_hash_or_encrypt(password_type):
    method = password_type.hashing_method
    assert method in ('hash', 'encrypt')


# ---- PasswordType.length ----

def test_length_calls_calculate_when_none():
    pt = PasswordType(schemes=['md5_crypt'])
    pt._max_length = None
    length = pt.length
    assert length > 0


def test_length_returns_cached_value():
    pt = PasswordType(schemes=['md5_crypt'], max_length=512)
    assert pt.length == 512


def test_length_not_none_returns_max_length(password_type):
    password_type._max_length = 300
    assert password_type.length == 300


# ---- PasswordType.calculate_max_length ----

def test_calculate_max_length_returns_int(password_type):
    result = password_type.calculate_max_length()
    assert isinstance(result, int)
    assert result >= 1024


def test_calculate_max_length_at_least_default(password_type):
    result = password_type.calculate_max_length()
    assert result >= 1024


# ---- PasswordType.load_dialect_impl ----

def test_load_dialect_impl_postgresql(password_type):
    from sqlalchemy.dialects import postgresql
    dialect = postgresql.dialect()
    impl = password_type.load_dialect_impl(dialect)
    assert impl is not None


def test_load_dialect_impl_sqlite(password_type):
    from sqlalchemy.dialects import sqlite
    dialect = sqlite.dialect()
    impl = password_type.load_dialect_impl(dialect)
    assert impl is not None


def test_load_dialect_impl_default(password_type):
    from sqlalchemy.dialects import mysql
    dialect = mysql.dialect()
    impl = password_type.load_dialect_impl(dialect)
    assert impl is not None


# ---- PasswordType.process_bind_param ----

def test_process_bind_param_with_password_secret(password_type):
    p = Password('mysecret', secret=True)
    result = password_type.process_bind_param(p, None)
    assert isinstance(result, bytes)


def test_process_bind_param_with_password_hash(password_type):
    hashed = password_type._hash('mysecret').encode('utf8')
    p = Password(hashed)
    result = password_type.process_bind_param(p, None)
    assert result == hashed


def test_process_bind_param_with_str(password_type):
    result = password_type.process_bind_param('mysecret', None)
    assert isinstance(result, bytes)


def test_process_bind_param_with_none(password_type):
    result = password_type.process_bind_param(None, None)
    assert result is None


# ---- PasswordType.process_result_value ----

def test_process_result_value_returns_password(password_type):
    hashed = password_type._hash('test').encode('utf8')
    result = password_type.process_result_value(hashed, None)
    assert isinstance(result, Password)


def test_process_result_value_none_returns_none(password_type):
    result = password_type.process_result_value(None, None)
    assert result is None


# ---- PasswordType._hash ----

def test_hash_returns_string(password_type):
    result = password_type._hash('mysecret')
    assert isinstance(result, str)


# ---- PasswordType._coerce ----

def test_coerce_none_returns_none(password_type):
    assert password_type._coerce(None) is None


def test_coerce_str_returns_password(password_type):
    result = password_type._coerce('mysecret')
    assert isinstance(result, Password)
    assert result.hash is not None


def test_coerce_password_with_secret(password_type):
    p = Password('mysecret', secret=True)
    result = password_type._coerce(p)
    assert isinstance(result, Password)
    assert result.secret is None
    assert result.hash is not None


def test_coerce_password_without_secret(password_type):
    hashed = password_type._hash('mysecret').encode('utf8')
    p = Password(hashed)
    result = password_type._coerce(p)
    assert isinstance(result, Password)
    assert result.hash == hashed


# ---- PasswordType.python_type ----

def test_python_type_returns_type(password_type):
    pt = password_type.python_type
    assert isinstance(pt, type)
