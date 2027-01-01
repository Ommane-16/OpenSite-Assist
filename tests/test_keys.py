from app.auth.keys import KEY_PATTERN, generate_key, hash_key


def test_keys_are_unique_well_formed_and_hashed() -> None:
    keys = [generate_key() for _ in range(1000)]

    assert len({k.key for k in keys}) == len({k.prefix for k in keys}) == 1000
    for new in keys:
        match = KEY_PATTERN.fullmatch(new.key)
        assert match and match[1] == new.prefix
        assert new.digest == hash_key(new.key) and len(new.digest) == 32


def test_repr_hides_the_key() -> None:
    new = generate_key()

    assert new.key not in repr(new) and repr(new.digest) not in repr(new)
