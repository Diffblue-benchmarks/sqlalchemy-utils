import pytest
from sqlalchemy_utils.primitives.ltree import Ltree


class TestLtreeInit:
    def test_init_with_string(self):
        ltree = Ltree('1.2.3')
        assert ltree.path == '1.2.3'

    def test_init_with_ltree(self):
        original = Ltree('1.2.3')
        copy = Ltree(original)
        assert copy.path == '1.2.3'

    def test_init_with_invalid_type_raises_type_error(self):
        with pytest.raises(TypeError):
            Ltree(123)

    def test_init_with_none_raises_type_error(self):
        with pytest.raises(TypeError):
            Ltree(None)

    def test_init_with_invalid_path_raises_value_error(self):
        with pytest.raises((ValueError, AttributeError)):
            Ltree('..')


class TestLtreeValidate:
    def test_validate_valid_path(self):
        Ltree.validate('1.2.3')

    def test_validate_invalid_path_raises_value_error(self):
        with pytest.raises(ValueError):
            Ltree.validate('..')

    def test_validate_empty_raises_value_error(self):
        with pytest.raises(ValueError):
            Ltree.validate('')


class TestLtreeLen:
    def test_len_single(self):
        assert len(Ltree('1')) == 1

    def test_len_multiple(self):
        assert len(Ltree('1.2')) == 2

    def test_len_long(self):
        assert len(Ltree('some.one.some.where')) == 4


class TestLtreeIndex:
    def test_index_simple(self):
        assert Ltree('1.2.3').index('2.3') == 1

    def test_index_offset(self):
        assert Ltree('1.2.3.4.5').index('3.4') == 2

    def test_index_not_found_raises(self):
        with pytest.raises(ValueError):
            Ltree('1.2.3').index('4.5')

    def test_index_start(self):
        assert Ltree('1.2.3').index('1') == 0


class TestLtreeDescendantOf:
    def test_descendant_of_true(self):
        assert Ltree('1.2.3.4.5').descendant_of('1.2.3')

    def test_descendant_of_equal(self):
        assert Ltree('1.2.3').descendant_of('1.2.3')

    def test_descendant_of_false(self):
        assert not Ltree('1.2.3').descendant_of('1.2.3.4')


class TestLtreeAncestorOf:
    def test_ancestor_of_true(self):
        assert Ltree('1.2.3').ancestor_of('1.2.3.4.5')

    def test_ancestor_of_equal(self):
        assert Ltree('1.2.3').ancestor_of('1.2.3')

    def test_ancestor_of_false(self):
        assert not Ltree('1.2.3.4.5').ancestor_of('1.2.3')


class TestLtreeGetItem:
    def test_getitem_int(self):
        assert Ltree('1.2.3')[0] == Ltree('1')

    def test_getitem_slice(self):
        assert Ltree('1.2.3')[0:2] == Ltree('1.2')

    def test_getitem_slice_open(self):
        assert Ltree('1.2.3')[1:] == Ltree('2.3')

    def test_getitem_invalid_raises_type_error(self):
        with pytest.raises(TypeError):
            Ltree('1.2.3')['bad']


class TestLtreeLca:
    def test_lca_basic(self):
        assert Ltree('1.2.3.4.5').lca('1.2.3', '1.2.3.4', '1.2.3') == '1.2'

    def test_lca_shorter(self):
        assert Ltree('1.2.3.4.5').lca('1.2', '1.2.3') == '1'

    def test_lca_no_common(self):
        result = Ltree('1.2.3').lca('2.3.4')
        assert result is None


class TestLtreeAdd:
    def test_add(self):
        assert Ltree('1.2') + Ltree('3.4') == Ltree('1.2.3.4')

    def test_radd(self):
        assert Ltree('1.2') + '3' == Ltree('1.2.3')


class TestLtreeEq:
    def test_eq_ltree(self):
        assert Ltree('1.2') == Ltree('1.2')

    def test_eq_string(self):
        assert Ltree('1.2') == '1.2'

    def test_eq_not_equal(self):
        assert not (Ltree('1.2') == Ltree('1.3'))

    def test_eq_other_type_returns_not_implemented(self):
        assert Ltree('1.2').__eq__(42) == NotImplemented

    def test_ne(self):
        assert Ltree('1.2') != Ltree('1.3')

    def test_ne_equal(self):
        assert not (Ltree('1.2') != Ltree('1.2'))


class TestLtreeHash:
    def test_hash(self):
        assert hash(Ltree('Finland')) == hash('Finland')

    def test_hash_in_set(self):
        s = {Ltree('1.2'), Ltree('1.2')}
        assert len(s) == 1


class TestLtreeRepr:
    def test_repr(self):
        assert repr(Ltree('1.2')) == "Ltree('1.2')"


class TestLtreeUnicode:
    def test_unicode(self):
        assert Ltree('1.2').__unicode__() == '1.2'


class TestLtreeContains:
    def test_contains_true(self):
        assert 'Finland' in Ltree('Countries.Finland')

    def test_contains_false(self):
        assert 'Germany' not in Ltree('Countries.Finland')


class TestLtreeComparisons:
    def test_gt_true(self):
        assert Ltree('b') > Ltree('a')

    def test_gt_false(self):
        assert not (Ltree('a') > Ltree('b'))

    def test_lt_true(self):
        assert Ltree('a') < Ltree('b')

    def test_lt_false(self):
        assert not (Ltree('b') < Ltree('a'))

    def test_ge_equal(self):
        assert Ltree('a') >= Ltree('a')

    def test_ge_greater(self):
        assert Ltree('b') >= Ltree('a')

    def test_le_equal(self):
        assert Ltree('a') <= Ltree('a')

    def test_le_less(self):
        assert Ltree('a') <= Ltree('b')
