import unittest

class Scaffold(unittest.TestCase):
    def test_package_imports(self):
        import waypoint  # noqa: F401

if __name__ == "__main__":
    unittest.main()
