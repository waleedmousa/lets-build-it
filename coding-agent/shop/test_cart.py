from cart import total

def test_no_discount():
    assert total([10, 20], 0) == 30

def test_ten_percent():
    assert total([100, 100], 10) == 180

if __name__ == "__main__":
    test_no_discount(); test_ten_percent(); print("ALL TESTS PASS")
