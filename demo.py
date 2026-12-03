import argparse
import json
import uuid
from engine import Engine


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--db', default='demo.db')
    p.add_argument('--mode', choices=['normal','timeout','error','duplicate'], default='timeout')
    a = p.parse_args()
    e = Engine(a.db)
    key = str(uuid.uuid4())
    print('Reserved:', e.reserve(key))
    print('Provision:', e.provision(key, 'normal' if a.mode == 'duplicate' else a.mode))
    if a.mode == 'timeout':
        print('Reconciliation:', e.provision(key))
    if a.mode == 'duplicate':
        print('Duplicate:', e.reserve(key), e.provision(key))
    print(json.dumps(e.snapshot(), indent=2))


if __name__ == '__main__':
    main()
