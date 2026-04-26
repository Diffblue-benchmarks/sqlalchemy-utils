import datetime
import warnings

import pytest
import sqlalchemy as sa

from sqlalchemy_utils.types.encrypted.encrypted_type import (
    AesEngine,
    AesGcmEngine,
    DatetimeHandler,
    EncryptedType,
    EncryptionDecryptionBaseEngine,
    FernetEngine,
    InvalidCiphertextError,
    StringEncryptedType,
)

cryptography = None
try:
    import cryptography
except ImportError:
    pass

SECRET_KEY = 'mysecretkey12345'


# ---------------------------------------------------------------------------
# EncryptionDecryptionBaseEngine
# ---------------------------------------------------------------------------

@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_base_engine_update_key_with_string():
    engine = AesEngine()
    engine._set_padding_mechanism('naive')
    engine._update_key(SECRET_KEY)
    assert engine.secret_key is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_base_engine_update_key_with_bytes():
    engine = AesEngine()
    engine._set_padding_mechanism('naive')
    engine._update_key(SECRET_KEY.encode())
    assert engine.secret_key is not None


def test_base_engine_encrypt_raises():
    engine = EncryptionDecryptionBaseEngine()
    with pytest.raises(NotImplementedError):
        engine.encrypt('value')


def test_base_engine_decrypt_raises():
    engine = EncryptionDecryptionBaseEngine()
    with pytest.raises(NotImplementedError):
        engine.decrypt('value')


# ---------------------------------------------------------------------------
# AesEngine
# ---------------------------------------------------------------------------

@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aes_engine_initialize_engine():
    engine = AesEngine()
    engine._set_padding_mechanism('naive')
    engine._update_key(SECRET_KEY)
    assert engine.secret_key is not None
    assert engine.iv is not None
    assert engine.cipher is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aes_engine_set_padding_mechanism_default():
    engine = AesEngine()
    engine._set_padding_mechanism('naive')
    engine._update_key(SECRET_KEY)
    engine._set_padding_mechanism()
    assert engine.padding_engine is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aes_engine_set_padding_mechanism_pkcs5():
    engine = AesEngine()
    engine._set_padding_mechanism('naive')
    engine._update_key(SECRET_KEY)
    engine._set_padding_mechanism('pkcs5')
    assert engine.padding_engine is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aes_engine_set_padding_mechanism_invalid():
    from sqlalchemy_utils.exceptions import ImproperlyConfigured
    engine = AesEngine()
    engine._set_padding_mechanism('naive')
    engine._update_key(SECRET_KEY)
    with pytest.raises(ImproperlyConfigured):
        engine._set_padding_mechanism('invalid_padding')


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aes_engine_encrypt_decrypt_string():
    engine = AesEngine()
    engine._set_padding_mechanism('naive')
    engine._update_key(SECRET_KEY)
    encrypted = engine.encrypt('hello')
    decrypted = engine.decrypt(encrypted)
    assert decrypted == 'hello'


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aes_engine_encrypt_non_string():
    engine = AesEngine()
    engine._set_padding_mechanism('naive')
    engine._update_key(SECRET_KEY)
    encrypted = engine.encrypt(42)
    decrypted = engine.decrypt(encrypted)
    assert '42' in decrypted


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aes_engine_decrypt_string_value():
    engine = AesEngine()
    engine._set_padding_mechanism('pkcs5')
    engine._update_key(SECRET_KEY)
    encrypted = engine.encrypt('test_value')
    decrypted = engine.decrypt(encrypted)
    assert decrypted == 'test_value'


# ---------------------------------------------------------------------------
# AesGcmEngine
# ---------------------------------------------------------------------------

@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aesgcm_engine_initialize_engine():
    engine = AesGcmEngine()
    engine._update_key(SECRET_KEY)
    assert engine.secret_key is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aesgcm_engine_encrypt_decrypt():
    engine = AesGcmEngine()
    engine._update_key(SECRET_KEY)
    encrypted = engine.encrypt('hello gcm')
    decrypted = engine.decrypt(encrypted)
    assert decrypted == 'hello gcm'


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aesgcm_engine_encrypt_non_string():
    engine = AesGcmEngine()
    engine._update_key(SECRET_KEY)
    encrypted = engine.encrypt(99)
    decrypted = engine.decrypt(encrypted)
    assert '99' in decrypted


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aesgcm_engine_decrypt_short_value_raises():
    engine = AesGcmEngine()
    engine._update_key(SECRET_KEY)
    import base64
    short_value = base64.b64encode(b'short').decode('utf-8')
    with pytest.raises(InvalidCiphertextError):
        engine.decrypt(short_value)


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_aesgcm_engine_decrypt_invalid_tag_raises():
    engine = AesGcmEngine()
    engine._update_key(SECRET_KEY)
    import base64
    # create a ciphertext that has the right length but wrong data
    bad_data = b'x' * (AesGcmEngine.IV_BYTES_NEEDED + AesGcmEngine.TAG_SIZE_BYTES + 4)
    bad_encrypted = base64.b64encode(bad_data).decode('utf-8')
    with pytest.raises(InvalidCiphertextError):
        engine.decrypt(bad_encrypted)


# ---------------------------------------------------------------------------
# FernetEngine
# ---------------------------------------------------------------------------

@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_fernet_engine_initialize_engine():
    engine = FernetEngine()
    engine._update_key(SECRET_KEY)
    assert engine.secret_key is not None
    assert engine.fernet is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_fernet_engine_encrypt_decrypt():
    engine = FernetEngine()
    engine._update_key(SECRET_KEY)
    encrypted = engine.encrypt('fernet test')
    decrypted = engine.decrypt(encrypted)
    assert decrypted == 'fernet test'


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_fernet_engine_encrypt_non_string():
    engine = FernetEngine()
    engine._update_key(SECRET_KEY)
    encrypted = engine.encrypt(True)
    decrypted = engine.decrypt(encrypted)
    assert 'True' in decrypted


# ---------------------------------------------------------------------------
# StringEncryptedType
# ---------------------------------------------------------------------------

@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_init_defaults():
    t = StringEncryptedType(key=SECRET_KEY)
    assert t._key == SECRET_KEY
    assert isinstance(t.engine, AesEngine)


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_init_no_type():
    t = StringEncryptedType(key=SECRET_KEY)
    assert isinstance(t.underlying_type, sa.String)


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_init_with_fernet():
    t = StringEncryptedType(sa.String, SECRET_KEY, FernetEngine)
    assert isinstance(t.engine, FernetEngine)


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_init_with_type_class():
    t = StringEncryptedType(sa.Unicode, SECRET_KEY, AesEngine, 'pkcs5')
    assert t.underlying_type is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_key_property():
    t = StringEncryptedType(key=SECRET_KEY)
    assert t.key == SECRET_KEY
    t.key = 'newkey'
    assert t.key == 'newkey'
    assert t._key == 'newkey'


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_update_key_callable():
    def get_key():
        return SECRET_KEY

    t = StringEncryptedType(key=get_key)
    t._update_key()
    assert t.engine.secret_key is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_update_key_plain():
    t = StringEncryptedType(key=SECRET_KEY)
    t._update_key()
    assert t.engine.secret_key is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_process_bind_param_none():
    t = StringEncryptedType(key=SECRET_KEY)
    result = t.process_bind_param(None, None)
    assert result is None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_process_bind_param_string():
    t = StringEncryptedType(sa.String, SECRET_KEY, FernetEngine)
    result = t.process_bind_param('hello', None)
    assert result is not None
    assert result != 'hello'


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_process_bind_param_boolean():
    t = StringEncryptedType(sa.Boolean, SECRET_KEY, FernetEngine)
    result_true = t.process_bind_param(True, None)
    result_false = t.process_bind_param(False, None)
    assert result_true is not None
    assert result_false is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_process_bind_param_date():
    t = StringEncryptedType(sa.Date, SECRET_KEY, FernetEngine)
    val = datetime.date(2023, 1, 15)
    result = t.process_bind_param(val, None)
    assert result is not None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_process_result_value_none():
    t = StringEncryptedType(key=SECRET_KEY)
    result = t.process_result_value(None, None)
    assert result is None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_process_result_value_string():
    t = StringEncryptedType(sa.String, SECRET_KEY, FernetEngine)
    encrypted = t.process_bind_param('round_trip', None)
    result = t.process_result_value(encrypted, None)
    assert result == 'round_trip'


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_process_result_value_boolean_true():
    t = StringEncryptedType(sa.Boolean, SECRET_KEY, FernetEngine)
    encrypted = t.process_bind_param(True, None)
    result = t.process_result_value(encrypted, None)
    assert result is True


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_process_result_value_boolean_false():
    t = StringEncryptedType(sa.Boolean, SECRET_KEY, FernetEngine)
    encrypted = t.process_bind_param(False, None)
    result = t.process_result_value(encrypted, None)
    assert result is False


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_process_result_value_integer():
    t = StringEncryptedType(sa.Integer, SECRET_KEY, FernetEngine)
    encrypted = t.process_bind_param(42, None)
    result = t.process_result_value(encrypted, None)
    assert result == 42


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_coerce_non_scalar_coercible():
    t = StringEncryptedType(sa.String, SECRET_KEY, FernetEngine)
    result = t._coerce('some value')
    assert result == 'some value'


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_string_encrypted_type_coerce_scalar_coercible():
    from sqlalchemy_utils.types.uuid import UUIDType
    t = StringEncryptedType(UUIDType, SECRET_KEY, FernetEngine)
    import uuid
    val = uuid.uuid4()
    result = t._coerce(val)
    assert result == val


# ---------------------------------------------------------------------------
# EncryptedType
# ---------------------------------------------------------------------------

@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_encrypted_type_init_emits_warning():
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        t = EncryptedType(key=SECRET_KEY)
        assert len(w) == 1
        assert issubclass(w[0].category, DeprecationWarning)
        assert 'LargeBinary' in str(w[0].message)


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_encrypted_type_process_bind_param():
    with warnings.catch_warnings(record=True):
        warnings.simplefilter('always')
        t = EncryptedType(sa.String, SECRET_KEY, FernetEngine)
    result = t.process_bind_param('test', None)
    assert isinstance(result, bytes)


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_encrypted_type_process_bind_param_none():
    with warnings.catch_warnings(record=True):
        warnings.simplefilter('always')
        t = EncryptedType(sa.String, SECRET_KEY, FernetEngine)
    result = t.process_bind_param(None, None)
    assert result is None


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_encrypted_type_process_result_value_bytes():
    with warnings.catch_warnings(record=True):
        warnings.simplefilter('always')
        t = EncryptedType(sa.String, SECRET_KEY, FernetEngine)
    encrypted_bytes = t.process_bind_param('hello', None)
    result = t.process_result_value(encrypted_bytes, None)
    assert result == 'hello'


@pytest.mark.skipif(cryptography is None, reason='cryptography not installed')
def test_encrypted_type_process_result_value_non_bytes():
    with warnings.catch_warnings(record=True):
        warnings.simplefilter('always')
        t = EncryptedType(sa.String, SECRET_KEY, FernetEngine)
    result = t.process_result_value(None, None)
    assert result is None


# ---------------------------------------------------------------------------
# DatetimeHandler
# ---------------------------------------------------------------------------

def test_datetime_handler_process_datetime():
    dateutil = None
    try:
        import dateutil
    except ImportError:
        pass

    if dateutil is None:
        pytest.skip('dateutil not installed')

    result = DatetimeHandler.process_value('2023-06-15T10:30:00', datetime.datetime)
    assert isinstance(result, datetime.datetime)
    assert result.year == 2023
    assert result.month == 6
    assert result.day == 15


def test_datetime_handler_process_date():
    dateutil = None
    try:
        import dateutil
    except ImportError:
        pass

    if dateutil is None:
        pytest.skip('dateutil not installed')

    result = DatetimeHandler.process_value('2023-06-15', datetime.date)
    assert isinstance(result, datetime.date)
    assert result.year == 2023


def test_datetime_handler_process_time():
    dateutil = None
    try:
        import dateutil
    except ImportError:
        pass

    if dateutil is None:
        pytest.skip('dateutil not installed')

    result = DatetimeHandler.process_value('10:30:00', datetime.time)
    assert isinstance(result, datetime.time)
    assert result.hour == 10
    assert result.minute == 30
