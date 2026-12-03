import tempfile
import unittest
import concurrent.futures
from pathlib import Path
from engine import Engine


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.e = Engine(Path(self.tmp.name)/'test.db')

    def test_timeout(self):
        self.e.reserve('a')
        self.assertEqual(self.e.provision('a','timeout'),'unknown')
        self.assertEqual(self.e.provision('a'),'active')
        self.assertEqual(self.e.snapshot()['vm_count'],1)
        self.assertEqual(self.e.snapshot()['available_cents'],8800)

    def test_error(self):
        self.e.reserve('a')
        self.assertEqual(self.e.provision('a','error'),'failed')
        self.e.provision('a','error')
        self.assertEqual(self.e.snapshot()['available_cents'],10000)
        self.assertEqual(self.e.snapshot()['vm_count'],0)

    def test_duplicate(self):
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda _:self.e.reserve('a'),range(8)))
        self.assertEqual(self.e.snapshot()['available_cents'],8800)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda _:self.e.provision('a'),range(8)))
        self.assertEqual(self.e.snapshot()['vm_count'],1)

    def test_parallel_ips(self):
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            orders = list(pool.map(lambda n:self.e.reserve(str(n),500),range(12)))
        self.assertEqual(len({o['ip'] for o in orders}),12)


if __name__ == '__main__':
    unittest.main()
