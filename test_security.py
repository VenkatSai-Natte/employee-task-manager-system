from security import hash_password, verify_password


def test_hash_password():
    password = "MyPassword123"

    hashed_password = hash_password(password)

    assert hashed_password != password
    assert verify_password(password, hashed_password)


def test_verify_incorrect_password():
    password = "MyPassword123"
    wrong_password = "WrongPassword123"

    hashed_password = hash_password(password)

    assert not verify_password(wrong_password, hashed_password)


def test_hashing_same_password_produces_different_hashes():
    password = "MyPassword123"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash)
    assert verify_password(password, second_hash)